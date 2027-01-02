"""Interactive trusted operator illustration. All operations fictional."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import subprocess
import sys

from review_http import Host,make_server
from review_flow import ReviewFlow,effect_key
from durable_broker import DurableBroker,Scope
from gateway import Gateway
from gate import Evidence

def exercise(case,ask_operator):
    if case not in ("scope_present","missing_scope"):raise ValueError("unknown demonstration")
    with TemporaryDirectory(prefix="operator-console-") as d:
        broker=DurableBroker(Path(d)/"fiction.sqlite3")
        gate=Gateway(broker);host=Host(ReviewFlow(gate))
        scope=Scope("fictional-operator","fictional-task")
        evidence=Evidence(True,(("fictional","write"),),True) if case=="scope_present" else Evidence(True,None,None)
        token=host.open_session(scope,evidence)
        proposal={"tool":"write_file","resource":"fictional/record","arguments":{"path":"fictional/record","content":"fictional example value"},"request_id":"review-example"}
        server=make_server(host)
        thread=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        def client(path,body):
            payload=json.dumps({"port":server.server_port,"token":token,"path":path,"body":body})
            reply=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("client.py"))],
                                 input=payload,text=True,capture_output=True,timeout=10,check=True)
            return json.loads(reply.stdout)
        try:
            result=client("/v1/propose",proposal);ticket=result["ticket"]
            before=broker.read_state(scope,effect_key(proposal)) or 0
            snapshot=host.inspect(token,ticket)
            if snapshot is None:raise RuntimeError("review expired before inspection")
            confirmed=ask_operator(snapshot) is True
            host.confirm(token,ticket,confirmed=confirmed)
            terminal=client("/v1/status",{"ticket":ticket})
            after=broker.read_state(scope,effect_key(proposal)) or 0
            closed=host.close(token)
            return {"case":case,"state_before":before,"state_after":after,"operator_confirmed":confirmed,
                    "final_status":terminal["status"],"final_reason":terminal["reason"],"session_closed":closed}
        finally:server.shutdown();thread.join(timeout=5);server.server_close()

def interactive(snapshot):
    print("Fictional proposal, captured before operator decision:")
    print(json.dumps(snapshot,indent=2,sort_keys=True))
    try:return input("Type APPROVE to confirm this exact fictional operation, or anything else to decline: ").strip()=="APPROVE"
    except (EOFError,KeyboardInterrupt):return False

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--case",choices=("scope_present","missing_scope"),default="scope_present")
    args=p.parse_args();print(json.dumps(exercise(args.case,interactive),indent=2,sort_keys=True))
