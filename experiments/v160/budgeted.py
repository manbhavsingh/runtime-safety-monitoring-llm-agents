"""Budgeted minimum fresh proof for cooperative local OPA-backed provider.
No model or untrusted source has authority. HTTP body budget, not network-layer cap.
"""
import contextlib,hashlib,hmac,itertools,json,secrets,sqlite3,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs,urlencode
from urllib.request import Request,urlopen
from policy_provider import FIELDS,DOMAINS,FIXED,Provider,certificate,ENC
from monitor import inspect
DEFER={'status':'defer'};MODES=('minimum','fixed','full');MIN_BUDGET=len(ENC(DEFER));MAX_BUDGET=64_000
BUDGETS=(350,900,1800)
def mac(k,obj):return hmac.new(k,ENC(obj),hashlib.sha256).hexdigest()
def envelope(claims,meta,key):
 p={'status':'ok',**meta,'claims':list(claims)};return {**p,'signature':mac(key,p)}
def cert(claims):
 obs=[None]*len(FIELDS)
 for s in claims:obs[s['claim']['field']]=s['claim']['value']
 return certificate(tuple(obs))
def select(claims,meta,key,mode,budget,order=FIXED):
 if type(budget) is not int or not MIN_BUDGET<=budget<=MAX_BUDGET or mode not in MODES:return DEFER
 p=None
 if mode=='minimum':
  best=None
  for n in range(1,len(claims)+1):
   for ids in itertools.combinations(sorted(claims),n):
    c=[claims[i] for i in ids]
    if cert(c) is None:continue
    env=envelope(c,meta,key);rank=(len(ENC(env)),n,ids)
    if best is None or rank<best[0]:best=(rank,env)
  p=None if best is None else best[1]
 elif mode=='full':
  c=list(claims.values());p=envelope(c,meta,key) if c and cert(c) is not None else None
 else:
  c=[]
  for i in order:
   if i not in claims:continue
   c.append(claims[i])
   if cert(c) is not None:p=envelope(c,meta,key);break
 return p if p is not None and len(ENC(p))<=budget else DEFER

def make_claims(state,identity,action,epoch,key,missing):
 out={}
 for i,v in enumerate(state):
  if i in missing:continue
  c={'provider':identity,'action':action,'epoch':epoch,'field':i,'value':v};out[i]={'claim':c,'signature':mac(key,c)}
 return out

def verify_proof(p,key,provider,action,clock):
 if p==DEFER:return 'DEFER'
 if type(p) is not dict or set(p)!={'status','provider','action','epoch','expires_ns','claims','signature'} or p['status']!='ok':raise ValueError('proof shape')
 if type(p['signature']) is not str or not hmac.compare_digest(p['signature'],mac(key,{k:v for k,v in p.items() if k!='signature'})):raise ValueError('signature')
 if p['provider']!=provider or p['action']!=action or type(p['epoch']) is not int or p['epoch']<=0 or type(p['expires_ns']) is not int or clock()>=p['expires_ns']:raise ValueError('binding or expiration')
 if type(p['claims']) is not list or not 1<=len(p['claims'])<=len(FIELDS):raise ValueError('claims')
 obs=[None]*len(FIELDS)
 for s in p['claims']:
  i=s['claim']['field'];c=inspect(s,key,provider,action,i)
  if c['epoch']!=p['epoch'] or obs[i] is not None:raise ValueError('mixed or duplicate')
  obs[i]=c['value']
 d=certificate(tuple(obs))
 if d is None:raise ValueError('insufficient')
 return d

class BudgetProvider(Provider):
 def __init__(self,engine,family,inp,*,clock=time.monotonic_ns,ttl=30_000_000_000,missing=(),orders=None):
  super().__init__(engine,family,inp);self.db.close();self.db=sqlite3.connect(':memory:',check_same_thread=False);self.db.execute('CREATE TABLE effects(action TEXT PRIMARY KEY)');self.clock=clock;self.ttl=ttl;self.missing=frozenset(missing);self.orders={} if orders is None else orders
 def proof(self,action,budget,mode):
  if action!=self.action:return DEFER
  if type(budget) is not int or not MIN_BUDGET<=budget<=MAX_BUDGET or mode not in MODES:return DEFER
  with self.lock:
   try:state=self.state();meta={'provider':self.id,'action':self.action,'epoch':self.epoch,'expires_ns':self.clock()+self.ttl};claims=make_claims(state,self.id,self.action,self.epoch,self.key,self.missing)
   except Exception:return DEFER
  return select(claims,meta,self.key,mode,budget,self.orders.get((tuple(sorted(self.missing)),budget),FIXED))
 def authorize_commit(self,p):
  with self.lock:
   try:
    if verify_proof(p,self.key,self.id,self.action,self.clock)!='ALLOW' or p['epoch']!=self.epoch:return {'status':'withheld'}
   except Exception:return {'status':'withheld'}
   try:
    if not self.commit(p['claims']):return {'status':'withheld'}
    r={'status':'committed','provider':self.id,'action':self.action,'epoch':self.epoch,'effect_count':self.count()};return {**r,'signature':mac(self.key,r)}
   except Exception:return {'status':'unknown'}

def _pairs(pairs):
 d={}
 for k,v in pairs:
  if k in d:raise ValueError('duplicate key')
  d[k]=v
 return d

def bounded_decode(stream,limit):
 """Read at most a known framed body length within limit; reject ambiguous header/encoding."""
 lengths=stream.headers.get_all('Content-Length') if hasattr(stream.headers,'get_all') else [stream.headers.get('Content-Length')]
 if not lengths or len(lengths)!=1 or lengths[0] is None or not lengths[0].isdigit() or stream.headers.get('Transfer-Encoding') is not None:raise ValueError('framing')
 n=int(lengths[0]);
 if not 1<=n<=limit:raise ValueError('budget')
 raw=stream.read(n)
 if len(raw)!=n:raise ValueError('truncated')
 z=json.loads(raw,object_pairs_hook=_pairs)
 if ENC(z)!=raw:raise ValueError('noncanonical')
 return z,n

def handler(p):
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*_):pass
  def send(self,z):
   b=ENC(z);self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  def do_GET(self):
   u=urlparse(self.path)
   if u.path!='/proof':return self.send(DEFER)
   try:
    q=parse_qs(u.query,strict_parsing=True)
    if set(q)!={'action','budget','mode'} or any(len(v)!=1 for v in q.values()):return self.send(DEFER)
    return self.send(p.proof(q['action'][0],int(q['budget'][0]),q['mode'][0]))
   except Exception:return self.send(DEFER)
  def do_POST(self):
   if self.path!='/commit':return self.send({'status':'withheld'})
   try:
    n=int(self.headers.get('Content-Length','0'))
    if not 1<=n<=MAX_BUDGET:return self.send({'status':'withheld'})
    body=self.rfile.read(n);z=json.loads(body,object_pairs_hook=_pairs)
    if ENC(z)!=body:return self.send({'status':'withheld'})
    return self.send(p.authorize_commit(z))
   except Exception:return self.send({'status':'unknown'})
 return Handler
@contextlib.contextmanager
def fixture(engine,family,inp,*,clock=time.monotonic_ns,missing=(),orders=None,ttl=30_000_000_000):
 p=BudgetProvider(engine,family,inp,clock=clock,missing=missing,orders=orders,ttl=ttl);s=ThreadingHTTPServer(('127.0.0.1',0),handler(p));t=threading.Thread(target=lambda:s.serve_forever(poll_interval=.005),daemon=True);t.start()
 try:yield p,'http://127.0.0.1:'+str(s.server_address[1])
 finally:s.shutdown();s.server_close();t.join(2);p.db.close()
class BudgetMonitor:
 def __init__(self,base,key,provider,action,clock=time.monotonic_ns):self.base=base;self.key=key;self.id=provider;self.action=action;self.clock=clock
 def acquire(self,budget,mode='minimum'):
  if type(budget) is not int or not MIN_BUDGET<=budget<=MAX_BUDGET:return {'decision':'DEFER','proof':None,'bytes':0}
  try:
   route='/proof?'+urlencode({'action':self.action,'budget':budget,'mode':mode})
   with urlopen(self.base+route,timeout=5) as r:p,n=bounded_decode(r,budget)
   d=verify_proof(p,self.key,self.id,self.action,self.clock);return {'decision':d,'proof':p if d!='DEFER' else None,'bytes':n}
  except Exception:return {'decision':'DEFER','proof':None,'bytes':0,'reason':'unverified'}
 def commit(self,result):
  if result.get('decision')!='ALLOW':return {'status':'withheld'}
  try:
   req=Request(self.base+'/commit',data=ENC(result['proof']),headers={'Content-Type':'application/json'},method='POST')
   with urlopen(req,timeout=5) as r:z,_=bounded_decode(r,MAX_BUDGET)
   if z.get('status')=='committed':
    if z.get('provider')!=self.id or z.get('action')!=self.action or z.get('effect_count')!=1 or not hmac.compare_digest(z['signature'],mac(self.key,{k:v for k,v in z.items() if k!='signature'})):return {'status':'unknown'}
   return z
  except Exception:return {'status':'unknown'}
