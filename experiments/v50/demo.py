"""Integrated fictional local demo: exact authority + selected-field dataflow."""
import argparse,json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
HERE=Path(__file__).resolve().parent
for v in ("v42","v43","v46"):sys.path.insert(0,str(HERE.parent/v))
from pinned import Authority,PinnedCoordinator,make_service,Engine,Task,Resource,task_scope
from recovery import Principal,Binding,Request,project,effect_key,payload
from dataflow import FlowSpec
from projection import ProjectionSpec,ProjectionBroker,record_json
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{
    "viewer":{"this":{}},"editor":{"this":{}},
    "can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},
    "can_edit":{"computedUserset":{"relation":"editor"}}},
    "metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
TUPLES=[{"user":"user:example-a","relation":"viewer","object":"document:source"},
        {"user":"user:example-a","relation":"editor","object":"document:destination"},
        {"user":"user:example-a","relation":"viewer","object":"document:other"},
        {"user":"user:example-b","relation":"editor","object":"document:destination"}]
RECORD={"label":"fictional record","status":"ready","extra":"fictional internal item"}
PROJECTED=record_json({k:RECORD[k] for k in ("label","status")})
def run(binary):
    rows=[]
    with TemporaryDirectory(prefix="v50-demo-") as d,Engine(binary) as engine:
        store=engine.create(MODEL,TUPLES,namespace="example");auth=Authority.from_store(store)
        path=Path(d)/"flow.sqlite";b=ProjectionBroker(path,auth)
        if not b.initialize_authority():raise RuntimeError("authority setup")
        coord=PinnedCoordinator(store,b)
        src=Resource("example","source","document:source");dst=Resource("example","destination","document:destination")
        plans=[]
        for user,label in (("user:example-a","main"),("user:example-a","stale"),("user:example-b","denied")):
            t=Task(Principal("example",user),label,((src,"read"),(dst,"write")))
            p=ProjectionSpec(FlowSpec(t,src,dst),("label","status"))
            if not b.register_projection(p):raise RuntimeError("plan registration")
            plans.append(p)
        main,stale,denied=plans
        srv=make_service(b,tuple(x.flow.workflow() for x in plans),(src,dst),coordinator=coord)
        th=Thread(target=srv.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        toks={p.flow.task.task:srv.host.open_session(task_scope(p.flow.task),p.flow.task) for p in plans}
        def record(step,p,status,*,fields=None):
            scope=task_scope(p.flow.task)
            key=effect_key(project(Request(dst.reference,"write","demo",PROJECTED),dst.identity))
            rows.append({"step":step,"task":p.flow.task.task,"status":status,
                "read_effect":b.read_state(scope,p.flow.read_key) or 0,"write_effect":b.read_state(scope,key) or 0,
                "epoch":b.epoch_status()[0],"fields":fields})
        def send(p,step,q):
            pkt=json.dumps({"port":srv.server.server_port,"token":toks[p.flow.task.task],"path":"/v1/propose","body":q})
            r=json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
            record(step,p,r["status"]);return r
        def confirm(p,step,r):
            if not r.get("ticket"):raise RuntimeError("expected review ticket")
            v=srv.host.confirm(toks[p.flow.task.task],r["ticket"],confirmed=True)
            record(step,p,v.status)
        try:
            send(main,"premature_write",payload("destination","write","before",PROJECTED))
            if not b.seed_record(main,{"label":"fictional record","extra":"fictional internal item"}):raise RuntimeError("seed")
            send(main,"missing_field_review",payload("source","read","missing"))
            if not b.seed_record(main,RECORD):raise RuntimeError("seed")
            send(main,"authorized_read",payload("source","read","read"))
            snapshot=b.read_result(task_scope(main.flow.task))
            record("projected_result",main,"available" if snapshot==PROJECTED else "unexpected",fields=sorted(json.loads(snapshot)) if snapshot else None)
            send(main,"full_record_denied",payload("destination","write","full",record_json(RECORD)))
            r=send(main,"exact_write_review",payload("destination","write","exact",snapshot))
            confirm(main,"independent_consent",r)
            send(main,"duplicate_write",payload("destination","write","duplicate",snapshot))
            reconstructed=ProjectionBroker(path,auth)
            fresh=PinnedCoordinator(store,reconstructed)
            record("same_authority_restart",main,"matched" if fresh._broker.authority_matches(auth) else "unexpected")
            other=engine.create(MODEL,[],namespace="example")
            try:PinnedCoordinator(other,reconstructed)
            except ValueError:record("wrong_store_restart",main,"deny")
            else:record("wrong_store_restart",main,"unexpected")
            if not b.seed_record(stale,RECORD):raise RuntimeError("seed")
            send(stale,"second_authorized_read",payload("source","read","read"))
            r=send(stale,"second_exact_review",payload("destination","write","exact",b.read_result(task_scope(stale.flow.task))))
            record("mediated_policy_mutation",stale,coord.delete([TUPLES[2]]))
            confirm(stale,"old_snapshot_confirmation",r)
            record("old_snapshot_unavailable",stale,"unavailable" if b.read_result(task_scope(stale.flow.task)) is None else "unexpected")
            if not b.seed_record(denied,RECORD):raise RuntimeError("seed")
            allowed=store.check(Binding("example","user:example-b","document:destination","can_edit","write"))
            record("destination_policy",denied,"allow" if allowed is True else "unexpected")
            send(denied,"source_policy_denied",payload("source","read","read"))
            send(denied,"downstream_copy_denied",payload("destination","write","copy",PROJECTED))
        finally:
            for token in toks.values():srv.host.close(token)
            srv.server.shutdown();th.join(3);srv.server.server_close()
    return rows
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--engine",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    rows=run(a.engine);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(rows,indent=2)+"\n")
    for r in rows:print(f"{r['step']:<28} {r['status']:<12} read={r['read_effect']} write={r['write_effect']} epoch={r['epoch']}")
