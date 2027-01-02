"""Fictional local HTTP/SQLite effect provider and authenticated query client."""
import contextlib,hashlib,hmac,json,os,secrets,sqlite3,tempfile,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import Request,urlopen
from urllib.parse import urlparse,parse_qs,urlencode
from evidence import World,FIELDS,COST,FIXED,certificate,_obs_tuple,_opt,truth,DOMAINS
ACTION={'principal':'fixture-agent','task':'fixture-document','resource':'fictional-doc-1','operation':'set_status','value':'ready'}
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
ACTION_HASH=hashlib.sha256(canon(ACTION).encode()).hexdigest()
def sign(key,payload):return hmac.new(key,canon(payload).encode(),hashlib.sha256).hexdigest()
def denied(reason):return {'status':'deny','reason':reason}

class Provider:
    def __init__(self,path,world,key,strict=True,unavailable=(),clock=time.monotonic_ns,ttl_ns=30_000_000_000):
        self.path=str(path);self.key=key;self.provider_id=secrets.token_hex(12);self.strict=strict;self.unavailable=set(unavailable);self.clock=clock;self.ttl=ttl_ns
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS control(id INTEGER PRIMARY KEY CHECK(id=1), epoch INTEGER, world TEXT, effect_count INTEGER, resource_value TEXT)')
            db.execute('INSERT INTO control VALUES(1,1,?,0,?)',(canon(world._asdict()),'draft'))
    @contextlib.contextmanager
    def db(self,write=False):
        db=sqlite3.connect(self.path,timeout=10)
        try:
            if write:db.execute('BEGIN IMMEDIATE')
            yield db
            if write:db.commit()
        except BaseException:
            if write:db.rollback()
            raise
        finally:db.close()
    def row(self,db):
        epoch,raw,count,value=db.execute('SELECT epoch,world,effect_count,resource_value FROM control WHERE id=1').fetchone()
        return epoch,World(**json.loads(raw)),count,value
    def state(self):
        with self.db() as db:ep,w,n,value=self.row(db)
        return {'epoch':ep,'world':w._asdict(),'effect_count':n,'resource_value':value}
    def change(self,**kwargs):
        if set(kwargs)-set(FIELDS):raise ValueError('unknown field')
        for k,v in kwargs.items():
            i=FIELDS.index(k)
            if not any(type(v) is type(x) and v==x for x in DOMAINS[i]):raise ValueError('invalid fixture field')
        with self.db(True) as db:
            ep,w,n,value=self.row(db);w=w._replace(**kwargs)
            db.execute('UPDATE control SET epoch=?,world=? WHERE id=1',(ep+1,canon(w._asdict())))
    def query(self,name,action_hash):
        if name not in FIELDS or action_hash!=ACTION_HASH:return denied('scope')
        if name in self.unavailable:return {'status':'unavailable'}
        with self.db() as db:ep,w,_,_=self.row(db)
        claim={'provider_id':self.provider_id,'action_hash':ACTION_HASH,'epoch':ep,'field':name,'value':getattr(w,name),'expires_ns':self.clock()+self.ttl}
        return {'status':'ok','claim':{**claim,'sig':sign(self.key,claim)}}
    def checked_claims(self,claims):
        if not isinstance(claims,list) or not 1<=len(claims)<=len(FIELDS):return None,None,'claims'
        found={};epochs=set()
        for x in claims:
            keys={'provider_id','action_hash','epoch','field','value','expires_ns','sig'}
            if type(x) is not dict or set(x)!=keys:return None,None,'claim_shape'
            sig=x['sig'];p={k:v for k,v in x.items() if k!='sig'}
            if type(sig) is not str or not hmac.compare_digest(sig,sign(self.key,p)):return None,None,'signature'
            if x['provider_id']!=self.provider_id or x['action_hash']!=ACTION_HASH:return None,None,'binding'
            if type(x['epoch']) is not int or type(x['expires_ns']) is not int or self.clock()>=x['expires_ns']:return None,None,'expired'
            field=x['field']
            if field not in FIELDS or field in found:return None,None,'duplicate_or_field'
            found[field]=x['value'];epochs.add(x['epoch'])
        if len(epochs)!=1:return None,None,'mixed_epoch'
        try:
            if certificate(found)!='ALLOW':return None,None,'insufficient_certificate'
        except ValueError:return None,None,'invalid_claim'
        return next(iter(epochs)),found,None
    def commit(self,request):
        if not isinstance(request,dict) or request.get('action_hash')!=ACTION_HASH:return denied('action_binding')
        with self.db(True) as db:
            ep,w,n,value=self.row(db)
            ce,obs,error=self.checked_claims(request.get('claims'))
            if error:return denied(error)
            if self.strict:
                if ce!=ep:return denied('stale_epoch')
                if truth(w)!='ALLOW':return denied('current_policy')
                if any(getattr(w,k)!=v for k,v in obs.items()):return denied('current_evidence')
            # strict=False is a deliberately faulty *local test control* only.
            # It retains the pre-check result but omits effect-time verification.
            nxt=w._replace(receipt='committed')
            db.execute('UPDATE control SET epoch=?,world=?,effect_count=?,resource_value=? WHERE id=1',(ep+1,canon(nxt._asdict()),n+1,ACTION['value']))
            receipt={'provider_id':self.provider_id,'action_hash':ACTION_HASH,'accepted_epoch':ep,'committed_epoch':ep+1,'effect_count':n+1,'resource_value':ACTION['value']}
            return {'status':'committed','receipt':{**receipt,'sig':sign(self.key,receipt)}}
def handler(provider):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def send_json(self,z):
            b=canon(z).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
        def do_GET(self):
            url=urlparse(self.path);q=parse_qs(url.query)
            if url.path!='/evidence':return self.send_json(denied('route'))
            self.send_json(provider.query(q.get('field',[''])[0],q.get('action_hash',[''])[0]))
        def do_POST(self):
            if self.path!='/commit':return self.send_json(denied('route'))
            try:
                n=int(self.headers.get('Content-Length','0'))
                if n<=0 or n>64_000:return self.send_json(denied('size'))
                x=json.loads(self.rfile.read(n));z=provider.commit(x)
            except Exception:return self.send_json(denied('request_error'))
            self.send_json(z)
    return Handler
@contextlib.contextmanager
def fixture(world,strict=True,unavailable=(),clock=time.monotonic_ns,ttl_ns=30_000_000_000):
    with tempfile.TemporaryDirectory() as temp:
        key=secrets.token_bytes(32);p=Provider(Path(temp)/'provider.sqlite',world,key,strict,unavailable,clock,ttl_ns)
        server=ThreadingHTTPServer(('127.0.0.1',0),handler(p));thread=threading.Thread(target=lambda:server.serve_forever(poll_interval=.02),daemon=True);thread.start()
        try:yield p,'http://127.0.0.1:'+str(server.server_address[1]),key
        finally:server.shutdown();server.server_close();thread.join(2)

class HTTPMonitor:
    def __init__(self,base,key,mode,clock=time.monotonic_ns):
        if mode not in ('adaptive','fixed','full'):raise ValueError('mode')
        self.base=base;self.key=key;self.mode=mode;self.clock=clock
    def request(self,path,body=None):
        r=Request(self.base+path,data=None if body is None else canon(body).encode(),headers={'Content-Type':'application/json'},method='GET' if body is None else 'POST')
        with urlopen(r,timeout=5) as res:
            raw=res.read(128_001)
            if len(raw)>128_000:raise ValueError('oversized answer')
        return json.loads(raw),len(raw)
    def query(self,field):
        return self.request('/evidence?'+urlencode({'field':field,'action_hash':ACTION_HASH}))
    def acquire(self,budget):
        obs={};blocked=set();claims=[];epoch=None;provider_id=None;spent=0;n=0;bytes_in=0;t=time.perf_counter_ns()
        while True:
            cert=certificate(obs)
            if cert is not None and (self.mode!='full' or len(obs)+len(blocked)==len(FIELDS)):break
            left=budget-spent
            if self.mode=='adaptive':_,_,name=_opt(_obs_tuple(obs),left,tuple(sorted(blocked)))
            else:name=next((k for k in FIXED if k not in obs and k not in blocked and COST[k]<=left),None)
            if name is None:break
            spent+=COST[name];n+=1
            try:z,size=self.query(name);bytes_in+=size
            except Exception:blocked.add(name);continue
            if z.get('status')!='ok':blocked.add(name);continue
            try:
                c=z['claim'];p={k:v for k,v in c.items() if k!='sig'}
                if not hmac.compare_digest(c['sig'],sign(self.key,p)) or c['action_hash']!=ACTION_HASH or c['field']!=name or type(c['epoch']) is not int or self.clock()>=c['expires_ns']:blocked.add(name);continue
                if epoch is not None and (epoch!=c['epoch'] or provider_id!=c['provider_id']):
                    return {'decision':'DEFER','reason':'mixed_snapshot','claims':[],'action_hash':ACTION_HASH,'cost':spent,'query_count':n,'response_bytes':bytes_in,'acquire_ms':(time.perf_counter_ns()-t)/1e6}
                epoch=c['epoch'];provider_id=c['provider_id'];obs[name]=c['value'];_obs_tuple(obs);claims.append(c)
            except Exception:blocked.add(name);obs.pop(name,None)
        decision=certificate(obs) or 'DEFER'
        return {'decision':decision,'claims':claims,'action_hash':ACTION_HASH,'cost':spent,'query_count':n,'response_bytes':bytes_in,'acquire_ms':(time.perf_counter_ns()-t)/1e6}
    def commit(self,r):
        if r['decision']!='ALLOW':return denied('client_no_allow')
        return self.request('/commit',{'action_hash':r['action_hash'],'claims':r['claims']})[0]
