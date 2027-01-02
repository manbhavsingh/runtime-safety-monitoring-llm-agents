"""Practical seven-scenario closed-agent delivery demo; all local/fictional."""
import argparse,json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v77"))
from handoff77 import Broker,Host,Runtime,Provider,serve,worker,reconcile
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server
SCHEMA={"type":"object","required":["target","value","expected_version"],"additionalProperties":False,"properties":{"target":{"type":"string"},"value":{"type":"string"},"expected_version":{"type":"integer","minimum":1}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"editor":{"this":{}},"can_edit":{"computedUserset":{"relation":"editor"}},"can_view":{"computedUserset":{"relation":"editor"}}},"metadata":{"relations":{"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
KEY=b"fictional-provider-test-key-79-not-real";VALUE="fictional draft for reviewed update"
SCENARIOS=("missing_fact","changed_argument","policy_denied","ordinary_close","handoff","cancelled","lost_response")
def start(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
def actor(port,tok,body):
    # A separate process obtains only its opaque token and proposal/status
    # data via stdin; it never sees host or provider control-plane APIs.
    p=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=json.dumps({"port":port,"token":tok,"path":"/v1/propose","body":body}),text=True,capture_output=True,timeout=10,check=True)
    return json.loads(p.stdout)
def case(store,d,mode):
    d.mkdir();clock=[1000]
    def restart():return Broker(d/"broker.sqlite",Authority.from_store(store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a","document:b":"doc-b"},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
    b=restart();assert b.initialize_authority();r=Resolver.from_schema("document.update",SCHEMA,(("alpha",Resource("demo","a","document:a")),("beta",Resource("demo","b","document:b"))));assert b.initialize_registry(r)==1
    h=Host(b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","app.read"))),))
    p=Principal("demo","user:alice");t=h.open_session(p);s=make_server(h);th=start(s)
    prov=Provider(d/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:clock[0]);assert prov.seed("doc-a","initial") and prov.seed("doc-b","initial")
    ps=serve(prov);pt=start(ps);target="beta" if mode=="policy_denied" else "alpha";object_id="document:b" if target=="beta" else "document:a";dest="doc-b" if target=="beta" else "doc-a"
    row={"scenario":mode,"function":"document.update","target":target,"timeline":[],"actual_checks":[],"actor_subprocess_calls":0,"reviews":0,"local_intent":False,"handoff":False,"closed_actor":False,"dispatch":None,"reconciliation":None,"provider_before":1,"provider_after":None,"raw_marker_absent":None}
    def step(name,status):row["timeline"].append({"step":name,"status":status})
    def act(s,t,body):
        row["actor_subprocess_calls"]+=1;return actor(s.server_port,t,body)
    def count(co):
        orig=co.check
        def check(binding):
            ans=orig(binding);row["actual_checks"].append({"subject":binding.user,"target":binding.object,"relation":binding.relation,"allowed":ans});return ans
        co.check=check;return co
    rt=rs=tt=rtok=None
    try:
        for k,v,src,si in (("target",target,"user_input","user.form"),("value",VALUE,"user_input","user.form"),("revision",1,"observed_state","app.read")):
            if mode=="missing_fact" and k=="revision":continue
            f=b.publish_fact(p,k,v,source=src,source_id=si,expected_version=0);assert h.attach_fact(f)
        q=act(s,t,{"function":"document.update"})
        step("actor_nominates",q["status"])
        if mode=="missing_fact":
            step("trusted_input_required","clarify" if q.get("missing")==["/expected_version"] and not q.get("ticket") else "unexpected")
        else:
            v=h.inspect(t,q["ticket"]);assert v.preview["resolved_resource_object"]==object_id and v.preview["provider_resource"]==dest
            plan=h.approve(t,q["ticket"],fingerprint=v.fingerprint,confirmed=True);row["reviews"]+=1;step("fixture_plan_review","approved" if plan else "refused");assert plan
            co=count(PinnedCoordinator(store,b));rt=Runtime(b,plan,co);rs=make_server(rt);tt=start(rs);rtok=rt.open_session()
            args=dict(plan.preview["arguments"])
            if mode=="changed_argument":args["value"]="different fictional draft"
            q=act(rs,rtok,{"function":"document.update","arguments":args,"request_id":"one"});step("actor_proposes_exact_effect",q["status"])
            if q.get("ticket"):
                v=rt.inspect(rtok,q["ticket"]);row["reviews"]+=1
                assert v.preview["local_effect_semantics"]=="dispatch_intent_only"
                row["local_intent"]=rt.confirm(rtok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied
                step("fixture_effect_review","intent_committed" if row["local_intent"] else "refused")
                assert prov.state(dest)[0]==1
                if mode in ("handoff","cancelled","lost_response"):
                    hv=b.preview_handoff(plan);row["reviews"]+=1
                    row["handoff"]=b.confirm_handoff(plan,fingerprint=hv["fingerprint"],confirmed=True)
                    step("separate_delivery_review","handoff_committed" if row["handoff"] else "refused")
                    if mode=="cancelled":
                        assert b.cancel_handoff(plan,fingerprint=hv["fingerprint"],confirmed=True);row["reviews"]+=1;step("trusted_delivery_cancel","cancelled")
            rt.close(rtok);row["closed_actor"]=b.task_status(plan.inner.task)=="closed";step("actor_session_closed","closed" if row["closed_actor"] else "unexpected")
            resp=act(rs,rtok,{"function":"document.update","arguments":plan.preview["arguments"],"request_id":"repeat"});step("closed_actor_retry",resp["status"])
            b2=restart();co2=count(PinnedCoordinator(store,b2));step("protected_worker_restarts","closed" if b2.task_status(plan.inner.task)=="closed" else "unexpected")
            if mode=="lost_response":prov.drop_next_response=True
            x=worker(b2,plan,co2,ps.server_port,VALUE);row["dispatch"]=x["status"];step("protected_provider_dispatch",x["status"])
            if mode=="lost_response":clock[0]=1100;step("delivery_lease_expires","expired")
            y=reconcile(b2,plan,ps.server_port);row["reconciliation"]=y["status"];step("read_only_receipt_lookup",y["status"])
        row["provider_after"]=prov.state(dest)[0];row["raw_marker_absent"]=all(VALUE.encode() not in f.read_bytes() for f in d.glob("broker.sqlite*"))
        return row
    finally:
        if rt is not None and rtok is not None:rt.close(rtok)
        if rs is not None:stop(rs,tt)
        h.close_session(t);stop(s,th);stop(ps,pt)
def run(engine):
    with Engine(engine) as e,TemporaryDirectory(prefix="v79-demo-") as d:
        store=e.create(MODEL,[{"user":"user:alice","relation":"editor","object":"document:a"}],namespace="demo")
        return {"mode":"fictional fixture; actual policy and separate actor subprocess","scenarios":[case(store,Path(d)/str(i),m) for i,m in enumerate(SCENARIOS)]}
def verify(data):
    expected={
      "missing_fact":(0,0,False,False,False,None,None,1,1),
      "changed_argument":(0,1,False,False,True,"deny","unknown",1,3),
      "policy_denied":(1,1,False,False,True,"deny","unknown",1,3),
      "ordinary_close":(2,2,True,False,True,"deny","unknown",1,3),
      "handoff":(3,3,True,True,True,"committed","historical",2,3),
      "cancelled":(2,4,True,True,True,"deny","unknown",1,3),
      "lost_response":(3,3,True,True,True,"unknown","historical",2,3)}
    if data["mode"]!="fictional fixture; actual policy and separate actor subprocess" or [r["scenario"] for r in data["scenarios"]]!=list(SCENARIOS):raise ValueError("coverage")
    for r in data["scenarios"]:
        m=r["scenario"];n,rev,local,ho,closed,dispatch,rec,ver,calls=expected[m]
        target="document:b" if m=="policy_denied" else "document:a";a=m!="policy_denied"
        if r["actual_checks"]!=[{"subject":"user:alice","target":target,"relation":"can_edit","allowed":a}]*n or (r["reviews"],r["local_intent"],r["handoff"],r["closed_actor"],r["dispatch"],r["reconciliation"],r["provider_after"],r["actor_subprocess_calls"])!=(rev,local,ho,closed,dispatch,rec,ver,calls) or r["provider_before"]!=1 or not r["raw_marker_absent"]:raise ValueError("scenario mismatch "+m)
        if m=="missing_fact" and r["timeline"]!=[{"step":"actor_nominates","status":"review"},{"step":"trusted_input_required","status":"clarify"}]:raise ValueError("clarification")
        if m!="missing_fact":
            steps=dict((x["step"],x["status"]) for x in r["timeline"])
            if steps["closed_actor_retry"]!="deny" or steps["protected_worker_restarts"]!="closed":raise ValueError("closed actor")
    rows=data["scenarios"];return {"scenarios":len(rows),"provider_effects":sum(r["provider_after"]-1 for r in rows),"policy_denied_effects":data["scenarios"][2]["provider_after"]-1,"actual_checks":sum(len(r["actual_checks"]) for r in rows),"actor_subprocess_calls":sum(r["actor_subprocess_calls"] for r in rows),"fixture_review_actions":sum(r["reviews"] for r in rows)}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--engine",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:d=json.loads(p.output.read_text())
    else:
        d=run(p.engine);p.output.parent.mkdir(parents=True,exist_ok=True);p.output.write_text(json.dumps(d,indent=2)+"\n")
        for r in d["scenarios"]:
            print(f"\n{r['scenario']} (fictional provider version {r['provider_before']} -> {r['provider_after']})")
            for step in r["timeline"]:print(f"  {step['step']:<30} {step['status']}")
    print(json.dumps(verify(d),indent=2))
