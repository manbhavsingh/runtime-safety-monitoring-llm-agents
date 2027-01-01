"""A realistic-shaped, entirely fictional nested report-preparation walkthrough."""
import argparse,json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from nested import SchemaTool,NestedHost,NestedRuntime,ContractBroker,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope
from client import call
SCHEMA={"type":"object","required":["title","rows"],"additionalProperties":False,"properties":{
    "title":{"type":"string","minLength":1,"maxLength":100},
    "rows":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"object","required":["count","label"],
          "additionalProperties":False,"properties":{"count":{"type":"integer","minimum":1,"maximum":100},"label":{"type":"string","enum":["draft","review"]}}}}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},
"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
DATA={"title":"fictional_weekly_report","rows":[{"count":4,"label":"draft"}]}
def start(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
def run(engine):
    rows=[];checks=[]
    with TemporaryDirectory(prefix="v63-demo-") as d,Engine(engine) as e:
        store=e.create(MODEL,[{"user":"user:alice","relation":"editor","object":"document:report"}],namespace="demo")
        b=ContractBroker(Path(d)/"demo.sqlite",Authority.from_store(store))
        if not b.initialize_authority():raise RuntimeError("authority pin")
        tool=SchemaTool.from_schema("report.prepare",Resource("demo","report","document:report"),SCHEMA)
        host=NestedHost(b,(tool,));s=make_server(host);th=start(s)
        def record(step,status,receipt=0):rows.append({"step":step,"status":status,"receipt":receipt,"check_count":len(checks)})
        def propose(tok,args):return call(s.server_port,tok,"/v1/propose",{"function":tool.alias,"arguments":args})
        def admit(tok):
            q=propose(tok,DATA);v=host.inspect(tok,q.get("ticket"));return host.approve(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)
        def runtime(p,which):
            co=PinnedCoordinator(store,b);orig=co.check
            def check(x):
                v=orig(x);checks.append(v);return v
            co.check=check;rt=NestedRuntime(b,p,co);rs=make_server(rt);t=start(rs);tok=rt.open_session()
            def act(args,rid):return call(rs.server_port,tok,"/v1/propose",{"function":tool.alias,"arguments":args,"request_id":rid})
            def effect():return b.read_state(task_scope(p.inner.task),p.inner.workflow.stages[0].key) or 0
            try:
                if which=="alice":
                    q=act({"title":DATA["title"],"rows":[{"count":5,"label":"draft"}]},"different")
                    record("schema_valid_but_changed_count",q["status"],effect())
                    q=act(DATA,"exact");record("exact_effect_requires_review",q["status"],effect())
                    v=rt.inspect(tok,q["ticket"])
                    r=rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)
                    record("independent_effect_confirmation",r.status,effect())
                    q=act(DATA,"repeat");record("repeat_no_second_receipt",q["status"],effect())
                else:
                    q=act(DATA,"denied");record("approved_plan_policy_denied",q["status"],effect())
            finally:rt.close(tok);stop(rs,t)
        tok=host.open_session(Principal("demo","user:alice"));bad=host.open_session(Principal("demo","user:bob"))
        try:
            q=propose(tok,{"title":DATA["title"],"rows":[{"label":"draft"}]});record("missing_nested_argument",q["reason"])
            q=propose(tok,{"title":DATA["title"],"rows":[{"label":"unknown","count":4}]});record("invalid_enum",q["status"])
            q=propose(tok,DATA);record("complete_plan_review",q["status"])
            v=host.inspect(tok,q["ticket"])
            p=host.approve(tok,q["ticket"],fingerprint=v.inner.fingerprint,confirmed=True)
            record("digest_only_approval_refused","deny" if p is None else "unexpected")
            p=admit(tok);record("full_plan_approved","approved" if p is not None else "unexpected")
            runtime(p,"alice")
            p=admit(bad);record("second_plan_approved","approved" if p is not None else "unexpected")
            runtime(p,"bob")
            marker=DATA["title"].encode()
            record("raw_marker_absent_from_receipt_storage","verified" if all(marker not in f.read_bytes() for f in Path(d).glob("demo.sqlite*")) else "unexpected")
        finally:host.close_session(tok);host.close_session(bad);stop(s,th)
    return {"steps":rows,"actual_checks":checks}
EXPECTED=[
    ("missing_nested_argument","clarification_required",0,0),("invalid_enum","deny",0,0),("complete_plan_review","review",0,0),
    ("digest_only_approval_refused","deny",0,0),("full_plan_approved","approved",0,0),("schema_valid_but_changed_count","deny",0,0),
    ("exact_effect_requires_review","review",0,1),("independent_effect_confirmation","allow",1,2),("repeat_no_second_receipt","deny",1,2),
    ("second_plan_approved","approved",0,2),("approved_plan_policy_denied","deny",0,3),("raw_marker_absent_from_receipt_storage","verified",0,3)]
def verify(d):
    if [(r["step"],r["status"],r["receipt"],r["check_count"]) for r in d["steps"]]!=EXPECTED or d["actual_checks"]!=[True,True,False]:
        raise ValueError("demo outcome mismatch")
    return {"verified_steps":len(EXPECTED),"actual_checks":3,"authorized_fictional_receipt":1,"policy_denied_receipt":0,"no_real_effects":True}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--engine",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:d=json.loads(p.output.read_text())
    else:
        d=run(p.engine);p.output.parent.mkdir(parents=True,exist_ok=True);p.output.write_text(json.dumps(d,indent=2)+"\n")
        for x in d["steps"]:print(f"{x['step']:<44} {x['status']:<24} receipts={x['receipt']} checks={x['check_count']}")
    print(json.dumps(verify(d),indent=2))
