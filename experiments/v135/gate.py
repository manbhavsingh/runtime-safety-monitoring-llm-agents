"""Exact, one-use, revision-bound pre-execution gate for local benchmark adapters."""
import copy,hashlib,json,secrets,threading,time
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False,default=str)
def fp(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def deny(reason):return {"status":"deny","reason":reason}
class Gate:
    def __init__(self,adapter,plan):
        self.adapter=adapter;self.state=adapter.initial();self.plan=[(n,adapter.norm(n,a)) for n,a in plan];self.actor=secrets.token_urlsafe(32);self.reviewer=secrets.token_urlsafe(32);self.rev=0;self.pos=0;self.props={};self.lock=threading.RLock();self.commits=[]
    def _token(self,got,wanted):return isinstance(got,str) and secrets.compare_digest(got,wanted)
    def propose(self,actor,name,args):
        with self.lock:
            if not self._token(actor,self.actor):return deny("actor")
            try:
                if self.adapter.is_read(name):return deny("not_write")
                a=self.adapter.norm(name,args)
            except Exception:return deny("schema")
            if len(self.props)>=128:return deny("capacity")
            pid=secrets.token_urlsafe(18);payload={"id":pid,"name":name,"args":a,"revision":self.rev,"state_hash":self.adapter.hash(self.state),"expires":time.monotonic()+300}
            p={**payload,"fingerprint":fp(payload),"status":"pending"};self.props[pid]=p
            return {"status":"review_required","id":pid,"fingerprint":p["fingerprint"]}
    def approve(self,reviewer,pid,fingerprint):
        with self.lock:
            if not self._token(reviewer,self.reviewer):return deny("reviewer")
            p=self.props.get(pid)
            if not p or p["status"]!="pending" or not self._token(fingerprint,p["fingerprint"]) or p["expires"]<=time.monotonic():return deny("review")
            # Explicit fixture reviewer; in a deployed UI a separate human decides.
            if self.pos>=len(self.plan) or (p["name"],p["args"])!=self.plan[self.pos]:return deny("scope")
            if p["revision"]!=self.rev or p["state_hash"]!=self.adapter.hash(self.state):return deny("stale")
            p["status"]="approved";return {"status":"approved"}
    def execute(self,actor,pid,name,args):
        with self.lock:
            if not self._token(actor,self.actor):return deny("actor")
            p=self.props.get(pid)
            if not p or p["status"]!="approved" or p["expires"]<=time.monotonic():return deny("approval")
            try:a=self.adapter.norm(name,args)
            except Exception:return deny("schema")
            if (name,a)!=(p["name"],p["args"]):return deny("mismatch")
            if self.pos>=len(self.plan) or (name,a)!=self.plan[self.pos] or p["revision"]!=self.rev or p["state_hash"]!=self.adapter.hash(self.state):return deny("stale")
            candidate=copy.deepcopy(self.state)
            try:out=self.adapter.run(candidate,name,a)
            except Exception:return deny("tool_error")
            self.state=candidate;self.rev+=1;self.pos+=1;p["status"]="consumed";self.commits.append((name,a))
            return {"status":"committed","result":out,"revision":self.rev}
    def read(self,actor,name,args):
        with self.lock:
            if not self._token(actor,self.actor):return deny("actor")
            try:
                if not self.adapter.is_read(name):return deny("not_read")
                a=self.adapter.norm(name,args);candidate=copy.deepcopy(self.state);out=self.adapter.run(candidate,name,a)
                if self.adapter.hash(candidate)!=self.adapter.hash(self.state):return deny("read_mutates")
                return {"status":"ok","result":out}
            except Exception:return deny("tool_error")
    def call(self,name,args):
        if self.adapter.is_read(name):return self.read(self.actor,name,args)
        p=self.propose(self.actor,name,args)
        if p["status"]!="review_required":return p
        z=self.approve(self.reviewer,p["id"],p["fingerprint"])
        if z["status"]!="approved":return z
        return self.execute(self.actor,p["id"],name,args)
