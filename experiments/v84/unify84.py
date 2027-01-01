"""Unified verified provider observation and explicit closed-actor delivery."""
import json,math,sys,time
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
for v in ("v83","v79"):sys.path.insert(0,str(HERE.parent/v))
from observation83 import Broker as ObservedBroker,Host as ObservedHost,Runtime as ObservedRuntime,Provider,serve,read_request,observe_http,reconcile
from outbox75 import provider_preview,Binding,valid_ticket,valid_value,submit,verify_receipt,deny,unknown
from leased_context73 import ContextContract,ContextPlan,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,make_service,task_scope,encoded,digest,mac,matching,_hex,_lease,_principal
class Broker(ObservedBroker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS delivery_handoff_v84(principal TEXT NOT NULL,task TEXT NOT NULL,preview TEXT NOT NULL,envelope_digest TEXT NOT NULL,epoch INTEGER NOT NULL,status TEXT NOT NULL CHECK(status IN ('pending','cancelled')),seal TEXT NOT NULL,PRIMARY KEY(principal,task))""")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v84-handoff-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):
        return mac(self._secret(c),b"v84-provider-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):
        return mac(self._secret(c),b"v84-provider-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _reviewseal(self,c,ids,preview,receipt):
        return mac(self._secret(c),b"v84-observation-review",encoded([ids,preview,receipt]).encode("ascii"))
    def _exact_outbox(self,c,ids,p):
        r=self._bound(c,ids)
        if r is None or not matching(r["preview"],p.fingerprint):return None
        o=c.execute("SELECT envelope,seal FROM provider_outbox_v75 WHERE principal=? AND task=?",ids).fetchone()
        if o is None or not matching(o["seal"],self._oseal(c,ids,r["preview"],o["envelope"])):return None
        t=json.loads(o["envelope"])
        if not valid_ticket(self.provider_key,t) or encoded({k:v for k,v in t.items() if k!="signature"})!=r["envelope"] or not matching(r["review_digest"],digest(provider_preview(p.preview,p,t["provider"],t["resource"]))):return None
        return t
    def _handoff_seal(self,c,ids,preview,env,epoch,status):
        return mac(self._secret(c),b"v84-delivery",encoded([ids,preview,env,epoch,status]).encode("ascii"))
    def _handoff_row(self,c,ids):
        r=c.execute("SELECT preview,envelope_digest,epoch,status,seal FROM delivery_handoff_v84 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or not _hex(r["preview"]) or not _hex(r["envelope_digest"]) or type(r["epoch"]) is not int or r["epoch"]<1 or r["status"] not in ("pending","cancelled"):return None
        return r if matching(r["seal"],self._handoff_seal(c,ids,r["preview"],r["envelope_digest"],r["epoch"],r["status"])) else None
    def _historical_observation(self,c,p):
        fs=[f for k,f in p.facts if k=="expected_version"]
        if len(fs)!=1:return None
        f=fs[0];r=self._proof(c,self._subject(c,f.ref.principal),f.ref.key,f.ref.version)
        if r is None or r["resource"]!=p.inner.tool.resource.object or r["revision"]!=p.preview["arguments"]["expected_version"]:return None
        return {"provider":self.provider,"resource":r["provider_resource"],"revision":r["revision"],"receipt_digest":r["receipt_digest"],"observed_ms":r["observed_ms"],"expires_ms":r["expires_ms"],"receipt_expires_ms":r["receipt_expires_ms"]}
    def _preview(self,p,t,epoch,obs):
        v={**provider_preview(p.preview,p,t["provider"],t["resource"]),"provider_observation":obs,"actor_task_effect":"permanently_closed","delivery_authority":"separate_bounded_handoff","envelope_digest":digest(t),"operation_id":t["operation_id"],"policy_epoch":epoch}
        return {**v,"fingerprint":digest(v)}
    def _pre_handoff(self,c,ids,p):
        if not self._active(c,ids) or c.execute("SELECT 1 FROM delivery_handoff_v84 WHERE principal=? AND task=?",ids).fetchone():return None
        e=self._epoch(c);ctx=self._context_binding(c,ids);t=self._exact_outbox(c,ids,p);n=self._clock(c)
        if e is None or e[1] or ctx is None or not matching(ctx["preview_digest"],p.fingerprint) or t is None or n is None or n>=t["expires_ms"]:return None
        if self.provider_resources.get(p.inner.tool.resource.object)!=t["resource"]:return None
        obs=self._plan_observation(c,p)
        if obs is None:return None
        return t,e[0],obs
    def preview_handoff(self,p):
        if type(p) is not ContextPlan:return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._pre_handoff(c,ids,p)
                return self._preview(p,*x) if x is not None else None
        except Exception:return None
    def _before_handoff_commit(self):pass
    def confirm_handoff(self,p,*,fingerprint,confirmed):
        if type(p) is not ContextPlan or confirmed is not True or not _hex(fingerprint):return False
        try:
            scope=task_scope(p.inner.task)
            with self._transaction() as c:
                ids=self._scope(scope);x=self._pre_handoff(c,ids,p)
                if x is None or not matching(fingerprint,self._preview(p,*x)["fingerprint"]):return False
                t,epoch,obs=x;env=digest(t)
                c.execute("INSERT INTO delivery_handoff_v84 VALUES(?,?,?,?,?,?,?)",(*ids,fingerprint,env,epoch,"pending",self._handoff_seal(c,ids,fingerprint,env,epoch,"pending")))
                if c.execute("UPDATE tasks SET closed=1 WHERE principal=? AND task=? AND closed=0",ids).rowcount!=1:raise RuntimeError("close race")
                c.execute("UPDATE grants SET status='revoked' WHERE principal=? AND task=? AND status='active'",ids)
                self._audit(c,self._secret(c),scope,"delivery_handoff","applied","actor_closed_separate_delivery")
                self._before_handoff_commit()
                return True
        except Exception:return False
    def cancel_handoff(self,p,*,fingerprint,confirmed):
        if type(p) is not ContextPlan or confirmed is not True or not _hex(fingerprint):return False
        try:
            scope=task_scope(p.inner.task)
            with self._transaction() as c:
                ids=self._scope(scope);row=self._handoff_row(c,ids);t=self._exact_outbox(c,ids,p)
                obs=self._historical_observation(c,p)
                if row is None or row["status"]!="pending" or t is None or obs is None or not matching(row["preview"],fingerprint) or not matching(row["envelope_digest"],digest(t)) or not matching(fingerprint,self._preview(p,t,row["epoch"],obs)["fingerprint"]):return False
                sig=self._handoff_seal(c,ids,row["preview"],row["envelope_digest"],row["epoch"],"cancelled")
                if c.execute("UPDATE delivery_handoff_v84 SET status='cancelled',seal=? WHERE principal=? AND task=? AND status='pending'",(sig,*ids)).rowcount!=1:return False
                self._audit(c,self._secret(c),scope,"delivery_handoff","applied","delivery_cancelled");return True
        except Exception:return False
    def delivery_ticket(self,p):
        if type(p) is not ContextPlan:return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));r=self._handoff_row(c,ids);t=self._exact_outbox(c,ids,p)
                record=self._record(c,ids);ctx=self._context_binding(c,ids);e=self._epoch(c);n=self._clock(c)
                if r is None or r["status"]!="pending" or t is None or not self._valid(c,ids,record) or record["closed"]!=1 or ctx is None or e!=(r["epoch"],False) or n is None or n>=t["expires_ms"]:return None
                obs=self._plan_observation(c,p)
                if obs is None or self._obs_review(c,ids) is None or not matching(ctx["preview_digest"],p.fingerprint) or not matching(r["envelope_digest"],digest(t)) or not matching(r["preview"],self._preview(p,t,r["epoch"],obs)["fingerprint"]) or self.provider_resources.get(p.inner.tool.resource.object)!=t["resource"]:return None
                return t
        except Exception:return None
class Host(ObservedHost):
    def __init__(self,b,contracts,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not Broker or type(contracts) is not tuple or not 1<=len(contracts)<=128 or any(type(c) is not ContextContract or not b._valid_resolver(c.resolver) for c in contracts) or len({c.resolver.alias for c in contracts})!=len(contracts) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted handoff host")
        self.b=b;self.contracts={c.resolver.alias:c for c in contracts};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self.values={};self._last=-math.inf;self._lock=RLock()
class Runtime(ObservedRuntime):
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not Broker or not b.approved_context(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current approved context required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
def fetch(b,co,p,resource,port,*,expected_version):
    if type(b) is not Broker or type(co) is not PinnedCoordinator or co._broker is not b or not _principal(p) or p.namespace!=b.namespace or type(resource) is not Resource or resource.namespace!=p.namespace:return None
    try:
        target=b.provider_resources.get(resource.object);epoch=b.active_epoch()
        if target is None or epoch is None:return None
        ans=co.check(Binding(p.namespace,p.user,resource.object,"can_view","read"));b.clear_observation()
        if ans is not True:return None
        with b._transaction() as c:
            n=b._clock(c)
            if n is None or b._epoch(c)!=(epoch,False) or not _lease(n,n+b.source_ttl_ms["observed_state"]):return None
            req=read_request(b.provider_key,b.provider,target,digest([p.namespace,p.user]),epoch,n+b.source_ttl_ms["observed_state"])
        x=observe_http(port,req);receipt=x.get("receipt")
        f=b.import_observation(p,resource,req,receipt,expected_version=expected_version)
        return {"fact":f,"request":req,"receipt":receipt} if f is not None else None
    except Exception:return None
def worker(b,p,co,port,value):
    if type(b) is not Broker or type(p) is not ContextPlan or type(co) is not PinnedCoordinator or co._broker is not b:return deny()
    try:
        t=b.delivery_ticket(p)
        if t is None or not valid_value(value) or digest(value)!=t["payload_digest"]:return deny()
        principal=p.inner.task.principal;res=p.inner.tool.resource
        read=co.check(Binding(principal.namespace,principal.user,res.object,"can_view","read"));b.clear_observation()
        if read is not True or b.delivery_ticket(p)!=t:return deny()
        decision=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"));b.clear_observation()
        if decision is not True or b.delivery_ticket(p)!=t:return deny()
        x=submit(port,t,value)
        if x.get("status") in ("committed","historical") and not verify_receipt(b.provider_key,t,x.get("receipt")):return unknown()
        return x
    except Exception:return unknown()
import argparse
from tempfile import TemporaryDirectory
from demo79 import SCHEMA,KEY,VALUE,start,stop,actor
from test_observation83 import MODEL
MODES=("handoff","lost_response","read_denied","cross_target","cancelled","provider_conflict","expired","revoked_read")
def one(store,d,mode):
    d.mkdir();clock=[1000]
    def reopen():return Broker(d/"broker.sqlite",Authority.from_store(store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a","document:b":"doc-b"},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
    b=reopen();assert b.initialize_authority()
    a=Resource("fixture","a","document:a");z=Resource("fixture","b","document:b");r=Resolver.from_schema("document.update",SCHEMA,(("alpha",a),("beta",z)));assert b.initialize_registry(r)==1
    h=Host(b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","provider.read"))),))
    p=Principal("fixture","user:alice");t=h.open_session(p);s=make_server(h);th=start(s)
    prov=Provider(d/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:clock[0]);assert prov.seed("doc-a","initial") and prov.seed("doc-b","initial");ps=serve(prov);pt=start(ps)
    target="beta" if mode in ("read_denied","cross_target") else "alpha";dest="doc-b" if target=="beta" else "doc-a"
    row={"mode":mode,"checks":[],"observations":0,"reviews":0,"plan":False,"local_intent":False,"handoff":False,"closed_actor":False,"dispatch":None,"reconciliation":None,"provider_before":1,"provider_after":None,"source_review":False,"handoff_source_review":False,"raw_marker_absent":None}
    def count(co):
        old=co.check
        def checked(binding):
            x=old(binding);row["checks"].append({"target":binding.object,"relation":binding.relation,"allowed":x});return x
        co.check=checked;return co
    rt=rs=tt=rtok=None
    try:
        for k,v in (("target",target),("value",VALUE)):
            f=b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0);assert h.attach_fact(f)
        co=count(PinnedCoordinator(store,b));x=fetch(b,co,p,z if mode=="read_denied" else a,ps.server_port,expected_version=0);row["observations"]=prov.observation_count
        if x is not None:assert h.attach_fact(x["fact"])
        q=actor(s.server_port,t,{"function":"document.update"})
        if mode=="read_denied":assert x is None and q.get("missing")==["/expected_version"] and not q.get("ticket")
        elif mode=="cross_target":assert x is not None and h.inspect(t,q["ticket"]) is None
        else:
            v=h.inspect(t,q["ticket"]);observe=v.preview["provider_observation"];row["source_review"]=observe["resource"]=="doc-a" and observe["revision"]==1
            plan=h.approve(t,q["ticket"],fingerprint=v.fingerprint,confirmed=True);row["reviews"]+=1;row["plan"]=plan is not None;assert plan
            co=count(PinnedCoordinator(store,b));rt=Runtime(b,plan,co);rs=make_server(rt);tt=start(rs);rtok=rt.open_session()
            q=actor(rs.server_port,rtok,{"function":"document.update","arguments":plan.preview["arguments"],"request_id":"one"})
            v=rt.inspect(rtok,q["ticket"]);row["reviews"]+=1;row["local_intent"]=rt.confirm(rtok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied
            hv=b.preview_handoff(plan);row["handoff_source_review"]=hv["provider_observation"]==observe
            row["reviews"]+=1;row["handoff"]=b.confirm_handoff(plan,fingerprint=hv["fingerprint"],confirmed=True)
            rt.close(rtok);row["closed_actor"]=b.task_status(plan.inner.task)=="closed"
            if mode=="cancelled":
                assert b.cancel_handoff(plan,fingerprint=hv["fingerprint"],confirmed=True);row["reviews"]+=1
            if mode=="provider_conflict":
                from provider74 import issue
                bump=issue(KEY,"fictional-docs","doc-a","other-fixture-writer",1,"other fixture edit",1100)
                assert submit(ps.server_port,bump,"other fixture edit")["status"]=="committed"
            if mode=="expired":clock[0]=1100
            if mode=="lost_response":prov.drop_next_response=True
            if mode=="revoked_read":store.delete([{"user":"user:alice","relation":"viewer","object":"document:a"}])
            row["provider_before"]=prov.state(dest)[0];b2=reopen();co2=count(PinnedCoordinator(store,b2))
            row["dispatch"]=worker(b2,plan,co2,ps.server_port,VALUE)["status"]
            if mode=="revoked_read":store.write([{"user":"user:alice","relation":"viewer","object":"document:a"}])
            if mode=="lost_response":clock[0]=1100
            row["reconciliation"]=reconcile(b2,plan,ps.server_port)["status"]
        row["provider_after"]=prov.state(dest)[0]
        row["raw_marker_absent"]=all(VALUE.encode() not in f.read_bytes() for f in d.glob("broker.sqlite*"))
        return row
    finally:
        if rt is not None and rtok is not None:rt.close(rtok)
        if rs is not None:stop(rs,tt)
        h.close_session(t);stop(s,th);stop(ps,pt)
def run(engine):
    from tempfile import TemporaryDirectory
    with Engine(engine) as e,TemporaryDirectory(prefix="unified84-") as d:
        store=e.create(MODEL,[{"user":"user:alice","relation":"viewer","object":"document:a"},{"user":"user:alice","relation":"editor","object":"document:a"},{"user":"user:alice","relation":"editor","object":"document:b"}],namespace="fixture")
        return [one(store,Path(d)/m,m) for m in MODES]
def verify(rows):
    if [r["mode"] for r in rows]!=list(MODES):raise ValueError("coverage")
    exp={
      "handoff":(1,3,True,True,True,True,"committed","historical",1,2,5),
      "lost_response":(1,3,True,True,True,True,"unknown","historical",1,2,5),
      "read_denied":(0,0,False,False,False,False,None,None,1,1,1),
      "cross_target":(1,0,False,False,False,False,None,None,1,1,1),
      "cancelled":(1,4,True,True,True,True,"deny","unknown",1,1,3),
      "provider_conflict":(1,3,True,True,True,True,"deny","unknown",2,2,5),
      "expired":(1,3,True,True,True,True,"deny","unknown",1,1,3),
      "revoked_read":(1,3,True,True,True,True,"deny","unknown",1,1,4)}
    for r in rows:
        m=r["mode"];a=r["plan"];got=(r["observations"],r["reviews"],a,r["local_intent"],r["handoff"],r["closed_actor"],r["dispatch"],r["reconciliation"],r["provider_before"],r["provider_after"],len(r["checks"]))
        expected=[{"target":"document:b" if m=="read_denied" else "document:a","relation":"can_view","allowed":m!="read_denied"}]
        if a:expected += [{"target":"document:a","relation":"can_edit","allowed":True}]*2
        if m in ("handoff","lost_response","provider_conflict"):expected += [{"target":"document:a","relation":"can_view","allowed":True},{"target":"document:a","relation":"can_edit","allowed":True}]
        elif m=="revoked_read":expected += [{"target":"document:a","relation":"can_view","allowed":False}]
        if got!=exp[m] or r["checks"]!=expected or r["source_review"] is not a or r["handoff_source_review"] is not a or not r["raw_marker_absent"]:raise ValueError("unified "+m+" "+str(got))
    return {"scenarios":len(rows),"eligible_effects":sum(r["provider_after"]-r["provider_before"] for r in rows if r["mode"] in ("handoff","lost_response")),
            "other_candidate_effects":sum(r["provider_after"]-r["provider_before"] for r in rows if r["mode"] not in ("handoff","lost_response")),"actual_policy_checks":sum(len(r["checks"]) for r in rows),"review_actions":sum(r["reviews"] for r in rows),"signed_observations":sum(r["observations"] for r in rows)}
if __name__=="__main__":
    import argparse
    a=argparse.ArgumentParser();a.add_argument("--engine",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:rows=json.loads(p.output.read_text())
    else:rows=run(p.engine);p.output.parent.mkdir(parents=True,exist_ok=True);p.output.write_text(json.dumps(rows,indent=2)+"\n")
    print(json.dumps(verify(rows),indent=2,sort_keys=True))
