"""Live separate-client demo with actual local policy revocation and restoration."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from live_policy import Context,scope_for,envelope,make_service
from policy_authority import Engine,Binding
from durable_broker import DurableBroker
from identity import Request,project
from review_flow import effect_key
HERE=Path(__file__).resolve().parent

def run(binary):
    model={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"editor":{"this":{}},"can_edit":{"computedUserset":{"relation":"editor"}}},"metadata":{"relations":{"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
    tup={"user":"user:fictional","relation":"editor","object":"document:draft"}
    with TemporaryDirectory(prefix="policy-live-demo-") as d,Engine(binary) as engine:
        store=engine.create(model,[tup],namespace="demo")
        observed=[]
        def check(binding):
            value=store.check(binding);observed.append(value);return value
        ctx=Context(Binding("demo","user:fictional","document:draft","can_edit","write"),"draft",check)
        b=DurableBroker(Path(d)/"demo.sqlite")
        s=make_service(b,(ctx,));server=s.server
        thread=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        def request(token,path,body):
            message=json.dumps({"port":server.server_port,"token":token,"path":path,"body":body})
            p=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16"/"client.py")],input=message,text=True,capture_output=True,timeout=10,check=True)
            return json.loads(p.stdout)
        def counter(scope,id):
            p=project(Request(ctx.reference,"write",id,"fictional draft"),ctx.identity)
            return b.read_state(scope,effect_key(p)) or 0
        try:
            revoked_scope=scope_for(ctx,"before-revocation")
            a=s.host.open_session(revoked_scope,ctx)
            first=request(a,"/v1/propose",envelope(ctx,"r1"))
            ticket=first["ticket"]
            assert counter(revoked_scope,"r1")==0
            assert s.host.inspect(a,ticket).identity==ctx.identity
            store.delete([tup])
            s.host.confirm(a,ticket,confirmed=True) # trusted fixture confirmation, not a model input
            denied=request(a,"/v1/status",{"ticket":ticket})
            revoked_effect=counter(revoked_scope,"r1")
            store.write([tup])
            restored_scope=scope_for(ctx,"after-restoration")
            new=s.host.open_session(restored_scope,ctx)
            second=request(new,"/v1/propose",envelope(ctx,"r2"))
            before=counter(restored_scope,"r2")
            s.host.confirm(new,second["ticket"],confirmed=True)
            allowed=request(new,"/v1/status",{"ticket":second["ticket"]})
            after=counter(restored_scope,"r2")
            return {"revoked_statuses":[first["http_status"],denied["http_status"]],
                    "revoked_effect":revoked_effect,"restored_statuses":[second["http_status"],allowed["http_status"]],
                    "restored_before_after":[before,after],"real_policy_checks":len(observed),"check_sequence":observed}
        finally:server.shutdown();thread.join(timeout=5);server.server_close()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--engine",type=Path,required=True)
    print(json.dumps(run(p.parse_args().engine),indent=2,sort_keys=True))
