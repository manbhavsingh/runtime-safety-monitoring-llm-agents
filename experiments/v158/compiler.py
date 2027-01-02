"""Exact minimum signed-certificate response compiler, cooperative local authority only."""
import contextlib,hashlib,hmac,itertools,json,secrets,tempfile,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs,urlencode
from urllib.request import Request,urlopen
from evidence import FIELDS,DOMAINS,World,certificate
from provider import Provider,handler,canon,sign,ACTION_HASH,denied
BUDGETS=(320,640,1000,1450,2500)
MODES=('full','fixed','minimum')
DEFER={'status':'defer'}
def payload(claims):return {'status':'ok','claims':list(claims)}
def size(x):return len(canon(x).encode())
def claims_for(w,available,ep,expiry,provider_id,key):
    claims={}
    for f in FIELDS:
        if f not in available:continue
        p={'provider_id':provider_id,'action_hash':ACTION_HASH,'epoch':ep,'field':f,'value':getattr(w,f),'expires_ns':expiry}
        claims[f]={**p,'sig':sign(key,p)}
    return claims

def verdict(claims):return certificate({c['field']:c['value'] for c in claims})
def best_subset(claims):
    """Exhaustively find smallest complete certificate, not a learned/posthoc threshold."""
    keys=tuple(f for f in FIELDS if f in claims);best=None
    for n in range(1,len(keys)+1):
        for fields in itertools.combinations(keys,n):
            c=tuple(claims[f] for f in fields)
            if verdict(c) is None:continue
            rank=(size(payload(c)),n,fields)
            if best is None or rank<best[0]:best=(rank,c)
    return None if best is None else payload(best[1])
def fixed_subset(claims,order):
    c=[]
    for f in order:
        if f not in claims:continue
        c.append(claims[f])
        if verdict(c) is not None:return payload(c)
    return None
def compile_proof(claims,mode,budget,order=FIELDS):
    if type(budget) is not int or budget<size(DEFER) or budget>64_000 or mode not in MODES:raise ValueError('budget/mode')
    if mode=='minimum':p=best_subset(claims)
    elif mode=='fixed':p=fixed_subset(claims,order)
    else:
        c=list(claims.values());p=payload(c) if c and verdict(c) is not None else None
    return p if p is not None and size(p)<=budget else DEFER
class BatchProvider(Provider):
    def __init__(self,path,world,key,*,unavailable,clock,orders):
        super().__init__(path,world,key,strict=True,unavailable=unavailable,clock=clock);self.orders=orders
    def compile(self,action_hash,budget,mode):
        if action_hash!=ACTION_HASH:return DEFER
        if type(budget) is not int or budget<size(DEFER) or budget>64_000 or mode not in MODES:return DEFER
        # All authenticated facts are from one authoritative local SQL snapshot.
        with self.db() as db:
            ep,w,_,_=self.row(db);expiry=self.clock()+self.ttl
            c=claims_for(w,set(FIELDS)-self.unavailable,ep,expiry,self.provider_id,self.key)
        order=self.orders.get((tuple(sorted(self.unavailable)),budget),FIELDS)
        return compile_proof(c,mode,budget,order)
def batch_handler(p):
    parent=handler(p)
    class Handler(parent):
        def do_GET(self):
            u=urlparse(self.path)
            if u.path!='/certificate':return super().do_GET()
            try:
                q=parse_qs(u.query,strict_parsing=True)
                if set(q)!={'action_hash','budget','mode'} or any(len(v)!=1 for v in q.values()):return self.send_json(DEFER)
                z=p.compile(q['action_hash'][0],int(q['budget'][0]),q['mode'][0])
            except Exception:z=DEFER
            self.send_json(z)
    return Handler
@contextlib.contextmanager
def fixture158(world,missing,orders,clock):
    with tempfile.TemporaryDirectory() as t:
        key=secrets.token_bytes(32);p=BatchProvider(Path(t)/'state.sqlite',world,key,unavailable=missing,orders=orders,clock=clock)
        server=ThreadingHTTPServer(('127.0.0.1',0),batch_handler(p));thread=threading.Thread(target=lambda:server.serve_forever(poll_interval=.003),daemon=True);thread.start()
        try:yield p,'http://127.0.0.1:'+str(server.server_address[1]),key
        finally:server.shutdown();server.server_close();thread.join(2)
class Clock:
    def __init__(self):self.now=1_000_000_000_000
    def __call__(self):return self.now

def authenticate(body,key,provider_id,clock):
    if body==DEFER:return {'decision':'DEFER','claims':[]}
    if type(body) is not dict or set(body)!={'status','claims'} or body['status']!='ok' or type(body['claims']) is not list or not 1<=len(body['claims'])<=len(FIELDS):raise ValueError('envelope')
    obs={};eps=set()
    for x in body['claims']:
        if type(x) is not dict or set(x)!={'provider_id','action_hash','epoch','field','value','expires_ns','sig'}:raise ValueError('claim shape')
        c={k:v for k,v in x.items() if k!='sig'};f=x['field']
        if type(x['sig']) is not str or not hmac.compare_digest(x['sig'],sign(key,c)):raise ValueError('signature')
        if x['provider_id']!=provider_id or x['action_hash']!=ACTION_HASH or f not in FIELDS or f in obs:raise ValueError('binding')
        if type(x['epoch']) is not int or x['epoch']<=0 or type(x['expires_ns']) is not int or clock()>=x['expires_ns']:raise ValueError('epoch/expiry')
        if not any(type(v) is type(x['value']) and v==x['value'] for v in DOMAINS[FIELDS.index(f)]):raise ValueError('value')
        obs[f]=x['value'];eps.add(x['epoch'])
    if len(eps)!=1:raise ValueError('mixed epoch')
    d=certificate(obs)
    if d is None:raise ValueError('insufficient')
    return {'decision':d,'claims':body['claims']}
class Monitor:
    def __init__(self,base,key,provider_id,clock):self.base=base;self.key=key;self.id=provider_id;self.clock=clock
    def acquire(self,mode,budget):
        if type(budget) is not int or budget<size(DEFER) or budget>64000:return {'decision':'DEFER','claims':[],'response_bytes':0,'reason':'invalid budget'}
        route='/certificate?'+urlencode({'action_hash':ACTION_HASH,'mode':mode,'budget':budget})
        try:
            with urlopen(self.base+route,timeout=5) as r:raw=r.read(budget+1)
            if len(raw)>budget:return {'decision':'DEFER','claims':[],'response_bytes':len(raw),'reason':'oversize'}
            z=json.loads(raw);d=authenticate(z,self.key,self.id,self.clock);return {**d,'response_bytes':len(raw)}
        except Exception:return {'decision':'DEFER','claims':[],'response_bytes':0,'reason':'unverified response'}
    def commit(self,d):
        if d['decision']!='ALLOW':return denied('no certificate')
        req=Request(self.base+'/commit',data=canon({'action_hash':ACTION_HASH,'claims':d['claims']}).encode(),headers={'Content-Type':'application/json'},method='POST')
        try:
            with urlopen(req,timeout=5) as r:z=json.load(r)
            if z.get('status')=='committed':
                c=z['receipt'];raw={k:v for k,v in c.items() if k!='sig'}
                if c['provider_id']!=self.id or c['action_hash']!=ACTION_HASH or not hmac.compare_digest(c['sig'],sign(self.key,raw)):return {'status':'unknown'}
            return z
        except Exception:return {'status':'unknown'}
