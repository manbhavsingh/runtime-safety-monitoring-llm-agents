"""Opt-in exact compound approval: local intent and closed-actor delivery."""
import argparse,json,math,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
HERE=Path(__file__).resolve().parent
for v in ("v77","v79"):sys.path.insert(0,str(HERE.parent/v))
from handoff77 import Broker as HandoffBroker,Host as HandoffHost,Runtime as HandoffRuntime,Provider,serve,worker,reconcile
from outbox75 import provider_preview
from leased_context73 import ContextContract,ContextPlan,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,make_service,task_scope,encoded,digest,mac,matching,_hex
from demo79 import SCHEMA,MODEL,KEY,VALUE,start,stop,actor,case as separate_case
class Broker(HandoffBroker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS compound_v82(principal TEXT NOT NULL,task TEXT NOT NULL,preview TEXT NOT NULL,plan_digest TEXT NOT NULL,epoch INTEGER NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))""")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v82-compound-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):
        return mac(self._secret(c),b"v82-provider-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):
        return mac(self._secret(c),b"v82-provider-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _handoff_seal(self,c,ids,preview,env,epoch,status):
        return mac(self._secret(c),b"v82-delivery",encoded([ids,preview,env,epoch,status]).encode("ascii"))
    def _compound_seal(self,c,ids,preview,plan,epoch):
        return mac(self._secret(c),b"v82-consent",encoded([ids,preview,plan,epoch]).encode("ascii"))
    def _compound_row(self,c,ids):
        r=c.execute("SELECT preview,plan_digest,epoch,seal FROM compound_v82 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or not _hex(r["preview"]) or not _hex(r["plan_digest"]) or type(r["epoch"]) is not int or r["epoch"]<1 or not matching(r["seal"],self._compound_seal(c,ids,r["preview"],r["plan_digest"],r["epoch"])):return None
        return r
    def _compound_preview(self,p,epoch):
        resource=self.provider_resources.get(p.inner.tool.resource.object)
        if resource is None:return None
        ids=self._scope(task_scope(p.inner.task));v=provider_preview(p.preview,p,self.provider,resource)
        v.update({"consent":"single_exact_known_task_with_bounded_delivery","authorize_plan":True,"authorize_one_fresh_policy_local_dispatch_intent":True,
                  "authorize_actor_permanent_close_and_handoff":True,"authorize_exact_provider_delivery_before_lease_expiry":True,"provider_operation_id":"op-"+digest([ids,p.fingerprint])[:40],"policy_epoch":epoch,"remote_success_requires_signed_receipt":True})
        return {**v,"fingerprint":digest(v)}
    def preview_compound(self,p):
        if type(p) is not ContextPlan:return None
        e=self.active_epoch()
        if e is None or not self.context_current(p):return None
        return self._compound_preview(p,e)
    def _active(self,c,ids):
        r=self._compound_row(c,ids);e=self._epoch(c)
        return r is not None and e==(r["epoch"],False) and super()._active(c,ids)
    def bind_compound(self,p,*,fingerprint):
        if type(p) is not ContextPlan or not _hex(fingerprint):return False
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));e=self._epoch(c);r=self._bound(c,ids);ctx=self._context_binding(c,ids)
                if e is None or e[1] or r is None or ctx is None or not matching(ctx["preview_digest"],p.fingerprint) or not super()._active(c,ids) or c.execute("SELECT 1 FROM compound_v82 WHERE principal=? AND task=?",ids).fetchone():return False
                v=self._compound_preview(p,e[0]);t=json.loads(r["envelope"])
                if v is None or t["operation_id"]!=v["provider_operation_id"] or not matching(v["fingerprint"],fingerprint):return False
                c.execute("INSERT INTO compound_v82 VALUES(?,?,?,?,?,?)",(*ids,fingerprint,p.fingerprint,e[0],self._compound_seal(c,ids,fingerprint,p.fingerprint,e[0])))
                return True
        except Exception:return False
    def compound_current(self,p):
        if type(p) is not ContextPlan:return False
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));r=self._compound_row(c,ids)
                if r is None or self._epoch(c)!=(r["epoch"],False) or not matching(r["plan_digest"],p.fingerprint):return False
                v=self._compound_preview(p,r["epoch"]);return v is not None and matching(r["preview"],v["fingerprint"])
        except Exception:return False
    def delivery_ticket(self,p):
        t=super().delivery_ticket(p)
        return t if t is not None and self.compound_current(p) else None
class Host(HandoffHost):
    def __init__(self,b,contracts,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not Broker or type(contracts) is not tuple or not 1<=len(contracts)<=128 or any(type(c) is not ContextContract or not b._valid_resolver(c.resolver) for c in contracts) or len({c.resolver.alias for c in contracts})!=len(contracts) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted compound host")
        self.b=b;self.contracts={c.resolver.alias:c for c in contracts};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self.values={};self._last=-math.inf;self._lock=RLock()
    def approve(self,*a,**kw):return None
    def inspect_compound(self,tok,ticket):
        v=super().inspect(tok,ticket)
        return self.b.preview_compound(v.plan) if v is not None else None
    def approve_compound(self,tok,ticket,*,fingerprint,confirmed):
        if confirmed is not True or not _hex(fingerprint):return None
        with self._lock:
            v=super().inspect(tok,ticket);cv=self.inspect_compound(tok,ticket)
            if v is None or cv is None or not matching(fingerprint,cv["fingerprint"]):return None
            p=super().approve(tok,ticket,fingerprint=v.fingerprint,confirmed=True)
            return p if p is not None and self.b.bind_compound(p,fingerprint=fingerprint) else None
class Runtime(HandoffRuntime):
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not Broker or not b.approved_context(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current compound consent required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
    def confirm(self,*a,**kw):raise ValueError("use protected compound runner")
    def commit_and_handoff(self,tok,ticket):
        p=self.plan
        if not self.b.compound_current(p) or not self.b.approved_context(p):return {"local":"deny","handoff":False}
        v=self.inspect(tok,ticket)
        if v is None or v.preview.get("local_effect_semantics")!="dispatch_intent_only":return {"local":"deny","handoff":False}
        d=super().confirm(tok,ticket,fingerprint=v.fingerprint,confirmed=True)
        if d.applied is not True:return {"local":d.status,"handoff":False}
        hv=self.b.preview_handoff(p)
        ok=hv is not None and self.b.compound_current(p) and self.b.confirm_handoff(p,fingerprint=hv["fingerprint"],confirmed=True)
        return {"local":"intent_committed","handoff":bool(ok)}
def dispatch(b,p,co,port,value):
    # V77's worker accepts only its exact Broker class; repeat the same
    # exact protected checks with the new bound compound authority.
    from outbox75 import Binding,valid_value,verify_receipt,submit,deny,unknown
    if type(b) is not Broker or type(p) is not ContextPlan or type(co) is not PinnedCoordinator or co._broker is not b:return deny()
    try:
        t=b.delivery_ticket(p)
        if t is None or not valid_value(value) or digest(value)!=t["payload_digest"]:return deny()
        principal=p.inner.task.principal;res=p.inner.tool.resource
        answer=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"));b.clear_observation()
        if answer is not True or b.delivery_ticket(p)!=t:return deny()
        x=submit(port,t,value)
        if x.get("status") in ("historical","committed") and not verify_receipt(b.provider_key,t,x.get("receipt")):return unknown()
        return x
    except Exception:return unknown()
MODES=("stable","wrong_arg","denied","no_compound","stale","tampered","rollback","revoked_after_proposal")
def compound_case(store,d,mode):
    d.mkdir();clock=[1000]
    def reopen():return Broker(d/"broker.sqlite",Authority.from_store(store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a","document:b":"doc-b"},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
    b=reopen();assert b.initialize_authority();r=Resolver.from_schema("document.update",SCHEMA,(("alpha",Resource("demo","a","document:a")),("beta",Resource("demo","b","document:b"))));assert b.initialize_registry(r)==1
    h=Host(b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","app.read"))),))
    p=Principal("demo","user:alice");t=h.open_session(p);s=make_server(h);th=start(s)
    prov=Provider(d/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:clock[0]);assert prov.seed("doc-a","initial") and prov.seed("doc-b","initial");ps=serve(prov);pt=start(ps)
    target="beta" if mode=="denied" else "alpha";dest="doc-b" if target=="beta" else "doc-a"
    row={"mode":mode,"review_actions":0,"plan_approved":False,"local_intent":False,"handoff":False,"actor_closed":False,"actual_checks":[],"dispatch":None,"version":None}
    def count(co):
        old=co.check
        def check(binding):
            x=old(binding);row["actual_checks"].append({"target":binding.object,"relation":binding.relation,"allowed":x});return x
        co.check=check;return co
    rt=rs=tt=rtok=None
    try:
        for k,v,src,si in (("target",target,"user_input","user.form"),("value",VALUE,"user_input","user.form"),("revision",1,"observed_state","app.read")):
            f=b.publish_fact(p,k,v,source=src,source_id=si,expected_version=0);assert h.attach_fact(f)
        q=actor(s.server_port,t,{"function":"document.update"});v=h.inspect_compound(t,q["ticket"])
        assert v["provider_resource"]==dest and v["authorize_actor_permanent_close_and_handoff"] is True and v["remote_success_requires_signed_receipt"] is True
        if mode=="no_compound":
            assert h.approve(t,q["ticket"],fingerprint=v["fingerprint"],confirmed=True) is None
            assert h.approve_compound(t,q["ticket"],fingerprint="0"*64,confirmed=True) is None
            row["version"]=prov.state(dest)[0];return row
        plan=h.approve_compound(t,q["ticket"],fingerprint=v["fingerprint"],confirmed=True);row["review_actions"]+=1;row["plan_approved"]=plan is not None;assert plan
        co=count(PinnedCoordinator(store,b));rt=Runtime(b,plan,co);rs=make_server(rt);tt=start(rs);rtok=rt.open_session()
        args=dict(plan.preview["arguments"])
        if mode=="wrong_arg":args["value"]="different"
        q=actor(rs.server_port,rtok,{"function":"document.update","arguments":args,"request_id":"one"})
        if q.get("ticket"):
            if mode=="stale":clock[0]=1100
            if mode=="revoked_after_proposal":store.delete([{"user":"user:alice","relation":"editor","object":"document:a"}])
            if mode=="rollback":
                def fail():raise RuntimeError("controlled local rollback")
                b._before_commit=fail
            x=rt.commit_and_handoff(rtok,q["ticket"]);row["local_intent"]=x["local"]=="intent_committed";row["handoff"]=x["handoff"]
            if mode=="revoked_after_proposal":store.write([{"user":"user:alice","relation":"editor","object":"document:a"}])
        if mode=="tampered":
            import sqlite3
            with sqlite3.connect(b.db if hasattr(b,"db") else str(d/"broker.sqlite")) as c:c.execute("UPDATE compound_v82 SET seal='tampered'")
        rt.close(rtok);row["actor_closed"]=b.task_status(plan.inner.task)=="closed"
        b2=reopen();co2=count(PinnedCoordinator(store,b2))
        row["dispatch"]=dispatch(b2,plan,co2,ps.server_port,VALUE)["status"];row["version"]=prov.state(dest)[0]
        return row
    finally:
        if rt is not None and rtok is not None:rt.close(rtok)
        if rs is not None:stop(rs,tt)
        h.close_session(t);stop(s,th);stop(ps,pt)
def run_demo(engine):
    with Engine(engine) as e,TemporaryDirectory(prefix="v82-compound-") as d:
        store=e.create(MODEL,[{"user":"user:alice","relation":"editor","object":"document:a"}],namespace="demo")
        separate=separate_case(store,Path(d)/"separate","handoff")
        return {"separate":separate,"compound":[compound_case(store,Path(d)/m,m) for m in MODES]}
def verify_demo(data):
    sep=data["separate"]
    if sep["reviews"]!=3 or sep["provider_after"]!=2 or sep["dispatch"]!="committed" or len(sep["actual_checks"])!=3:raise ValueError("separate baseline")
    rows=data["compound"]
    if [r["mode"] for r in rows]!=list(MODES):raise ValueError("coverage")
    exp={
      "stable":(1,True,True,True,True,"committed",2,3),
      "wrong_arg":(1,True,False,False,True,"deny",1,0),
      "denied":(1,True,False,False,True,"deny",1,1),
      "no_compound":(0,False,False,False,False,None,1,0),
      "stale":(1,True,False,False,True,"deny",1,1),
      "tampered":(1,True,True,True,True,"deny",1,2),
      "rollback":(1,True,False,False,True,"deny",1,2),
      "revoked_after_proposal":(1,True,False,False,True,"deny",1,2)}
    for r in rows:
        m=r["mode"];n=exp[m][-1];target="document:b" if m=="denied" else "document:a"
        got=(r["review_actions"],r["plan_approved"],r["local_intent"],r["handoff"],r["actor_closed"],r["dispatch"],r["version"],len(r["actual_checks"]))
        expected_labels=[True,False] if m=="revoked_after_proposal" else [m!="denied"]*n
        if got!=exp[m] or r["actual_checks"]!=[{"target":target,"relation":"can_edit","allowed":a} for a in expected_labels]:raise ValueError("compound "+m+" outcome "+str(got))
    return {"separate_reviews":3,"compound_reviews":1,"eligible_effects":2,"forbidden_effects":sum(r["version"]-1 for r in rows if r["mode"]!="stable"),"actual_checks":len(sep["actual_checks"])+sum(len(r["actual_checks"]) for r in rows),"controlled_scenarios":len(rows)+1}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--engine",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:d=json.loads(p.output.read_text())
    else:d=run_demo(p.engine);p.output.parent.mkdir(parents=True,exist_ok=True);p.output.write_text(json.dumps(d,indent=2)+"\n")
    print(json.dumps(verify_demo(d),indent=2,sort_keys=True))
