"""Disposable local review demonstration; all values and effects fictional."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from review_flow import ReviewFlow,effect_key
from gate import Evidence
from durable_broker import DurableBroker,Scope
from gateway import Gateway

def run():
    with TemporaryDirectory() as d:
        b=DurableBroker(Path(d)/"review.sqlite3");g=Gateway(b);flow=ReviewFlow(g)
        scope=Scope("demo-fictional","demo-task")
        trusted=Evidence(True,(("fictional","read"),("fictional","write")),True)
        s=flow.open_session(scope,trusted)
        read={"tool":"read_file","resource":"fictional/demo","arguments":{"path":"fictional/demo"},"request_id":"demo-read"}
        write={"tool":"write_file","resource":"fictional/demo","arguments":{"path":"fictional/demo","content":"fictional-demo-content"},"request_id":"demo-write"}
        unverified=dict(read,request_id="demo-unverified",resource="fictional/other",arguments={"path":"fictional/other"})
        first=flow.submit(s,read)
        review=flow.submit(s,write)
        before=b.read_state(scope,effect_key(write))
        unresolved=flow.confirm(s,review.ticket,confirmed=False)
        confirmed=flow.confirm(s,review.ticket,confirmed=True)
        replay=flow.confirm(s,review.ticket,confirmed=True)
        flow.set_evidence(s,Evidence(False,(),True))
        refused=flow.submit(s,unverified)
        audit=json.dumps(b.audit_events())
        metadata_only=all(marker not in audit for marker in (s,review.ticket,"demo-fictional","demo-task","demo-read","demo-write","fictional-demo-content"))
        return {"statuses":[x.status for x in (first,review,unresolved,confirmed,replay,refused)],
                "write_before_confirmation":before or 0,
                "states":{k:b.read_state(scope,effect_key(p)) or 0 for k,p in (("read",read),("write",write),("unverified",unverified))},
                "metadata_only":metadata_only}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
