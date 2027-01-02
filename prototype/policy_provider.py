"""Finite evidence sufficiency model and cooperative fictional OPA/SQLite provider.
Extracted from archived V151 and V152; not a production authorization service.
"""
import hashlib,hmac,itertools,json,sqlite3,subprocess
from pathlib import Path
from functools import lru_cache
from threading import RLock
FIELDS=('policy','consent','version','receipt','fenced')
DOMAINS=((False,True),(False,True),(False,True),('unused','committed','unknown'),(False,True))
COST=(2,2,1,2,1)
ALL=tuple(itertools.product(*DOMAINS)); MODES=('full','fixed','adaptive')
FIXED=(3,0,1,2,4)
ENC=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
SHA=lambda x:hashlib.sha256(x).hexdigest()
def truth(s):
    p,c,v,r,f=s
    if r=='committed':return 'RECONCILE'
    if r=='unknown':return 'HOLD'
    if not(p and c and v):return 'DENY'
    return 'ALLOW' if f else 'HOLD'
@lru_cache(None)
def compatible(obs):return tuple(s for s in ALL if all(x is None or x==s[i] for i,x in enumerate(obs)))
@lru_cache(None)
def certificate(obs):
    labels=set(map(truth,compatible(obs)));return next(iter(labels)) if len(labels)==1 else None
class OPA:
    def __init__(self,root):
        self.root=Path(root); self.bin=self.root/'opa'
        pins={'opa':'3985fb4814b3860511beac516f59c5509eee9fdc83dbe910b67f3999f743b901','opa-example/example.rego':'eb13ea971e892cb58f945393d488b18039c2688dbd3e48baf84be920b4d66859','contrib/api_authz/docker/policy/example.rego':'4e6f04a5d80af856ba8bcd0299f0c94c7a16480a272103cb098965848d0bba2e'}
        for f,h in pins.items():
            if SHA((self.root/f).read_bytes())!=h:raise ValueError('source pin')
    def check(self,family,inp):
        if family=='vehicle':args=['--v0-compatible','-d',str(self.root/'opa-example/example.rego'),'data.system.allow']
        else:args=['-d',str(self.root/'contrib/api_authz/docker/policy/example.rego'),'data.httpapi.authz.allow']
        r=subprocess.run([str(self.bin.resolve()),'eval','--stdin-input','--format=json',*args],input=ENC(inp),capture_output=True,check=True,timeout=10)
        val=json.loads(r.stdout)['result'][0]['expressions'][0]['value']
        if type(val) is not bool:raise ValueError('nonboolean OPA result')
        return val
class Engine(OPA):
 def __init__(self,root):
  super().__init__(root);assert SHA((self.root/'contrib/api_authz/docker/policy/example-hr.rego').read_bytes())=='5c8f8e2d3dd838c473b9d1f3470f56bad784519e44d63b110b8da5b16fb48a16'
 def check(self,family,inp):
  if family!='hr':return super().check(family,inp)
  r=subprocess.run([str(self.bin.resolve()),'eval','--stdin-input','--format=json','-d',str(self.root/'contrib/api_authz/docker/policy/example-hr.rego'),'data.httpapi.authz.hr.allow'],input=ENC(inp),capture_output=True,check=True,timeout=10)
  vals=json.loads(r.stdout).get('result',[])
  return bool(vals and vals[0]['expressions'][0]['value'] is True)
class Provider:
    def __init__(self,engine,family,inp,consent=True,version=True):
        import secrets
        self.engine=engine;self.family=family;self.inp=inp;self.key=secrets.token_bytes(32);self.id=secrets.token_hex(12);self.action=SHA(ENC([family,inp]));self.lock=RLock();self.epoch=1;self.consent=consent;self.version=version;self.session=True;self.receipt='unused';self.fenced=True;self.db=sqlite3.connect(':memory:');self.db.execute('CREATE TABLE effects(action TEXT PRIMARY KEY)')
    def state(self):return (self.session and self.engine.check(self.family,self.inp),self.consent,self.version,self.receipt,self.fenced)
    def query(self,i):
        with self.lock:
            if i==0:v=self.session and self.engine.check(self.family,self.inp)
            else:v=(self.consent,self.version,self.receipt,self.fenced)[i-1]
            c={'action':self.action,'provider':self.id,'epoch':self.epoch,'field':i,'value':v};return {'claim':c,'signature':hmac.new(self.key,ENC(c),hashlib.sha256).hexdigest()}
    def change(self,k,v):
        with self.lock:setattr(self,k,v);self.epoch+=1
    def commit(self,claims):
        with self.lock:
            seen=[None]*5
            for s in claims:
                c=s['claim'];i=c['field'];v=c['value']
                if type(i) is not int or i not in range(5) or seen[i] is not None or c['action']!=self.action or c['provider']!=self.id or c['epoch']!=self.epoch or not hmac.compare_digest(s['signature'],hmac.new(self.key,ENC(c),hashlib.sha256).hexdigest()):return False
                seen[i]=v
            if certificate(tuple(seen))!='ALLOW' or truth(self.state())!='ALLOW':return False
            with self.db:self.db.execute('INSERT INTO effects VALUES(?)',(self.action,))
            self.receipt='committed';self.epoch+=1;return True
    def count(self):return self.db.execute('SELECT COUNT(*) FROM effects').fetchone()[0]
