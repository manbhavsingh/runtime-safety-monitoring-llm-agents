import argparse,hashlib,hmac,itertools,json,sqlite3,subprocess,tempfile,time
from pathlib import Path
from functools import lru_cache
from fractions import Fraction
from collections import Counter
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
@lru_cache(None)
def choose(obs,left):
    if certificate(obs):return Fraction(1),Fraction(0),None
    states=compatible(obs);best=(Fraction(0),Fraction(0),None)
    for i,k in enumerate(COST):
        if obs[i] is not None or k>left:continue
        succ=Fraction(0);cost=Fraction(k)
        for v,n in Counter(x[i] for x in states).items():
            nxt=list(obs);nxt[i]=v;r,c,_=choose(tuple(nxt),left-k);p=Fraction(n,len(states));succ+=p*r;cost+=p*c
        if succ>best[0] or (succ==best[0] and cost<best[1]):best=succ,cost,i
    return best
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
# Separate expected-policy implementation. No matched fixture labels enter selection.
def expected(family,inp):
    u,m,p=inp['user'],inp['method'],inp['path']
    if family=='vehicle':
        if m=='GET' and p in [[''],['cars'],['cars','fixture']]:return True
        if m in ('PUT','DELETE') and p==['cars','fixture']:return u in ('alice','james')
        if m=='GET' and p==['cars','fixture','status']:return u in ('alice','james','kelly')
        if m=='PUT' and p==['cars','fixture','status']:return u in ('alice','kelly')
        return False
    return m=='GET' and p[:2]==['finance','salary'] and len(p)==3 and (u==p[2] or (u,p[2]) in [('bob','alice'),('betty','charlie')])
def cases():
    for family,users,methods,paths in [('vehicle',('alice','james','kelly','unknown'),('GET','PUT','DELETE'),(['cars','fixture'],['cars','fixture','status'])),('salary',('alice','bob','betty','unknown'),('GET','PUT'),(['finance','salary','alice'],['finance','salary','charlie']))]:
        for u,m,p in itertools.product(users,methods,paths):yield family,{'user':u,'method':m,'path':p}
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
def acquire(p,mode):
    obs=[None]*5;claims=[];byte_count=0;spent=0
    while len(claims)<5:
        if certificate(tuple(obs)) and mode!='full':break
        if mode=='adaptive':_,_,i=choose(tuple(obs),8-spent)
        else:i=next((i for i in FIXED if obs[i] is None),None)
        if i is None:break
        s=p.query(i);c=s['claim'];assert hmac.compare_digest(s['signature'],hmac.new(p.key,ENC(c),hashlib.sha256).hexdigest());assert c['action']==p.action and c['provider']==p.id and c['epoch']==p.epoch
        obs[i]=c['value'];claims.append(s);byte_count+=len(ENC(s));spent+=COST[i]
    return certificate(tuple(obs)) or 'DEFER',claims,byte_count

def main():
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=Path('.'));a.add_argument('--out',type=Path,default=Path('artifacts'));o=a.parse_args();o.out.mkdir(exist_ok=True);engine=OPA(o.root.resolve());rows=[]
    for idx,(family,inp) in enumerate(cases()):
        gold=expected(family,inp);actual=engine.check(family,inp);assert gold==actual,(family,inp,gold,actual)
        for variant,c,v in [('fresh',True,True),('consent_withdrawn',False,True),('stale_version',True,False)]:
            want=truth((gold,c,v,'unused',True))
            for mode in MODES:
                p=Provider(engine,family,inp,c,v);d,claims,b=acquire(p,mode);ok=p.commit(claims) if d=='ALLOW' else False;n=p.count();assert ok==(n==1);p.db.close();rows.append({'id':idx,'family':family,'variant':variant,'mode':mode,'expected':want,'decision':d,'effect':n,'response_bytes':b,'queries':len(claims)})
    races=[]
    for k,value in [('session',False),('consent',False),('version',False),('receipt','committed'),('fenced',False)]:
        p=Provider(engine,'vehicle',{'user':'alice','method':'PUT','path':['cars','fixture']});d,claims,_=acquire(p,'adaptive');assert d=='ALLOW';p.change(k,value);ok=p.commit(claims);races.append({'field':k,'commit':ok,'effects':p.count()});p.db.close()
    (o.out/'rows.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows));(o.out/'races.json').write_text(json.dumps(races,indent=2)+'\n')
    print('rows',len(rows),'races',races)
if __name__=='__main__':main()
