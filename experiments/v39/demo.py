"""Cohesive CPU-only fictional example for the runtime safety prototype.

No external provider effects or model calls. Trusted host controls are not
exposed to the separate loopback client. Actual OpenFGA is local and ephemeral.
"""
import argparse,json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v38"))
from recovery import RecoverWorkflowBroker,RecoveryCoordinator,Intent,Task,Principal,Resource,Stage,Workflow,task_scope,Engine,make_service,payload
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document",
 "relations":{"viewer":{"this":{}},"editor":{"this":{}},
 "can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
 "metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
TUPLES=[{"user":"user:example-a","relation":"viewer","object":"document:source"},
        {"user":"user:example-a","relation":"editor","object":"document:destination"},
        {"user":"user:example-a","relation":"viewer","object":"document:other"},
        {"user":"user:example-b","relation":"editor","object":"document:destination"}]
CONTENT="fictional draft"
def run(binary):
    records=[]
    with TemporaryDirectory(prefix="v39-fictional-demo-") as d,Engine(binary) as engine:
        store=engine.create(MODEL,TUPLES,namespace="example")
        b=RecoverWorkflowBroker(Path(d)/"demo.sqlite","example")
        if not b.initialize_epoch():raise RuntimeError("epoch init")
        src=Resource("example","source","document:source");dst=Resource("example","destination","document:destination");other=Resource("example","other","document:other")
        workflows=[]
        for u,label in (("user:example-a","main"),("user:example-b","denied-source")):
            t=Task(Principal("example",u),label,((src,"read"),(dst,"write")))
            w=Workflow(t,(Stage("read",src,"read",None),Stage("write",dst,"write",CONTENT,("read",))))
            if not b.register_workflow(w):raise RuntimeError("registration")
            workflows.append(w)
        coord=RecoveryCoordinator(store,b);s=make_service(b,tuple(workflows),(src,dst,other),coordinator=coord)
        server=s.server;thread=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        calls=[];mutations=[];actual=store.check
        def check(q):
            v=actual(q);calls.append(v);return v
        store.check=check
        def open_(w):return s.host.open_session(task_scope(w.task),w.task)
        def client(tok,body,path="/v1/propose"):
            packet=json.dumps({"port":server.server_port,"token":tok,"path":path,"body":body})
            return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=packet,text=True,capture_output=True,check=True,timeout=10).stdout)
        def record(step,w,status,reason=None,http=None):
            scope=task_scope(w.task);epoch=b.epoch_status()
            records.append({"step":step,"task":w.task.task,"status":status,"reason":reason,"http":http,
               "read_effect":b.read_state(scope,w.stages[0].key) or 0,"write_effect":b.read_state(scope,w.stages[1].key) or 0,
               "epoch":None if epoch is None else epoch[0],"blocked":None if epoch is None else epoch[1],
               "checks":len(calls),"mutation_calls":len(mutations)})
        def submit(step,w,tok,p):
            r=client(tok,p);record(step,w,r["status"],r["reason"],r["http_status"]);return r
        def confirm(step,w,tok,ticket):
            r=s.host.confirm(tok,ticket,confirmed=True);record(step,w,r.status,r.reason);return r
        w,negative=workflows;tok=open_(w);other_tok=open_(negative)
        try:
            submit("premature_write",w,tok,payload("destination","write","premature",CONTENT))
            submit("wrong_registered_target",w,tok,payload("other","read","wrong"))
            submit("intended_read",w,tok,payload("source","read","read"))
            submit("duplicate_read",w,tok,payload("source","read","duplicate"))
            submit("wrong_content",w,tok,payload("destination","write","wrong-content","different fictional text"))
            real_delete=store.delete
            def lost_response(t):
                real_delete(t);mutations.append(1)
                # Only the test host knows actual local delete returned, so
                # terminal proof is independent of readback, not assumed.
                raise RuntimeError("fixture's acknowledgment lost")
            store.delete=lost_response
            intent=Intent.from_store(store,"delete",[TUPLES[2]])
            record("mutation_ack_unknown",w,coord.delete([TUPLES[2]]))
            submit("paused_write",w,tok,payload("destination","write","paused",CONTENT))
            record("no_quiescence_no_recovery",w,coord.recover(intent,quiescent=False))
            record("trusted_terminal_readback",w,coord.recover(intent,quiescent=True))
            review=submit("write_awaits_consent",w,tok,payload("destination","write","write",CONTENT))
            ticket=review.get("ticket")
            if ticket is None:raise RuntimeError("missing review")
            confirm("trusted_write_consent",w,tok,ticket)
            confirm("repeated_confirmation",w,tok,ticket)
            submit("duplicate_write",w,tok,payload("destination","write","duplicate-write",CONTENT))
            submit("source_policy_denied",negative,other_tok,payload("source","read","read"))
            submit("destination_prerequisite_denied",negative,other_tok,payload("destination","write","write",CONTENT))
            s.host.close(tok)
            try:open_(w)
            except ValueError:record("closed_task_reopen",w,"deny")
            else:record("closed_task_reopen",w,"unexpected")
        finally:s.host.close(tok);s.host.close(other_tok);server.shutdown();thread.join(3);server.server_close()
    return records
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--engine",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();rows=run(a.engine);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(rows,indent=2)+"\n")
    for r in rows:print(f"{r['step']:<32} {r['status']:<10} read={r['read_effect']} write={r['write_effect']} epoch={r['epoch']} blocked={r['blocked']}")
