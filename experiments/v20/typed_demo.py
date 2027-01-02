"""Runnable local demo. All confirmations here are explicit fictional fixture decisions."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from typed_service import make_service,reconcile_review
from durable_broker import DurableBroker,Scope
from identity import Identity,Reference,Request,project
from review_flow import effect_key
HERE=Path(__file__).resolve().parent

def run():
    with TemporaryDirectory(prefix="typed-runtime-demo-") as d:
        db=Path(d)/"fictional.sqlite";broker=DurableBroker(db)
        scope=Scope("fictional-principal","fictional-task")
        first=Identity("archive","account-1","document","object-1")
        second=Identity("archive","account-2","document","object-1")
        r1=Reference("archive","account-1","document","draft")
        r2=Reference("archive","account-2","document","draft")
        service=make_service(broker,((r1,first),(r2,second)),complete=True)
        token=service.host.open_session(scope,True)
        for op in ("read","write"):service.adapter.issue(token,first,op,ttl=180)
        server=service.server;t=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start()
        def client(path,body):
            request=json.dumps({"port":server.server_port,"token":token,"path":path,"body":body})
            x=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16"/"client.py")],input=request,text=True,capture_output=True,timeout=10,check=True)
            return json.loads(x.stdout)
        def wire(op,account,id,content=None):
            args={"provider":"archive","account":account,"kind":"document"}
            if op=="write":args["content"]=content
            return {"tool":"typed."+op,"resource":"draft","arguments":args,"request_id":id}
        def state(details):
            p=project(Request(details.reference,details.operation,details.request_id,details.content),details.identity)
            return broker.read_state(scope,effect_key(p)) or 0
        tickets=[]
        try:
            good=client("/v1/propose",wire("read","account-1","read-a"))
            other=client("/v1/propose",wire("read","account-2","read-b"))
            denied=client("/v1/propose",wire("write","account-2","write-b","fictional draft B"))
            proposed=client("/v1/propose",wire("write","account-1","write-a","fictional draft A"))
            ticket=proposed["ticket"];tickets.append(ticket)
            pending=client("/v1/status",{"ticket":ticket})
            details=service.host.inspect(token,ticket)
            assert details.identity==first and details.content=="fictional draft A"
            before=state(details)
            # Deliberate trusted fixture confirmation, not inferred from client or model.
            service.host.confirm(token,ticket,confirmed=True)
            final=client("/v1/status",{"ticket":ticket});after=state(details)
            service.host.confirm(token,ticket,confirmed=True)
            assert state(details)==after
            # Demonstrate actual lost-after-commit observation on distinct fictional operation.
            x=client("/v1/propose",wire("write","account-1","write-uncertain","fictional draft C"))
            xt=x["ticket"];tickets.append(xt);xd=service.host.inspect(token,xt)
            orig=service.adapter._gateway.execute
            def lose_response(*a,**kw):
                r=orig(*a,**kw);assert r[1]["applied"] is True
                return 503,{"applied":None,"reason":"outcome_unknown"}
            service.adapter._gateway.execute=lose_response
            try:service.host.confirm(token,xt,confirmed=True)
            finally:service.adapter._gateway.execute=orig
            uncertain=client("/v1/status",{"ticket":xt})
            audit_before=broker.audit_events()
            observed=reconcile_review(db,scope,xd)
            assert broker.audit_events()==audit_before
            audit=json.dumps(audit_before)
            metadata=all(x not in audit for x in [token,*tickets,"fictional-principal","fictional-task","fictional draft A","fictional draft C","object-1","write-uncertain"])
            return {"read_statuses":[good["http_status"],other["http_status"]],
                    "write_statuses":[proposed["http_status"],pending["http_status"],final["http_status"]],
                    "wrong_write_status":denied["http_status"],"write_before_after":[before,after],
                    "uncertain_applied":uncertain["applied"],"reconciliation":observed.status,
                    "uncertain_effect_count":state(xd),"audit_metadata_only":metadata}
        finally:
            server.shutdown();t.join(timeout=5);server.server_close()
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
