"""Trusted local host + separate client subprocess; synthetic state only."""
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

def run():
    with TemporaryDirectory(prefix="review-http-demo-") as d:
        b=DurableBroker(Path(d)/"demo.sqlite3");g=Gateway(b);flow=ReviewFlow(g);host=Host(flow)
        scope=Scope("fictional-host","fictional-task")
        token=host.open_session(scope,Evidence(True,(("fictional","write"),),True))
        proposal={"tool":"write_file","resource":"fictional/record","arguments":{"path":"fictional/record","content":"fictional value"},"request_id":"fictional-id"}
        server=make_server(host)
        t=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start()
        def client(path,body):
            request=json.dumps({"port":server.server_port,"token":token,"path":path,"body":body})
            # Token via stdin rather than process command line. Captured response
            # is never printed, and ticket/token omitted from the demo artifact.
            p=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("client.py"))],
                             input=request,text=True,capture_output=True,timeout=10,check=True)
            return json.loads(p.stdout)
        try:
            submitted=client("/v1/propose",proposal);ticket=submitted["ticket"]
            pending=client("/v1/status",{"ticket":ticket})
            before=b.read_state(scope,effect_key(proposal)) or 0
            assert host.inspect(token,ticket)==proposal
            host.confirm(token,ticket,confirmed=True)
            resolved=client("/v1/status",{"ticket":ticket})
            after=b.read_state(scope,effect_key(proposal)) or 0
            audit=json.dumps(b.audit_events())
            metadata_only=all(x not in audit for x in (token,ticket,"fictional-host","fictional-task","fictional value","fictional-id"))
            return {"client_states":[x["status"] for x in (submitted,pending,resolved)],
                    "statuses":[x["http_status"] for x in (submitted,pending,resolved)],
                    "before_confirmation":before,"after_confirmation":after,"metadata_only":metadata_only}
        finally:server.shutdown();t.join(timeout=5);server.server_close()
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
