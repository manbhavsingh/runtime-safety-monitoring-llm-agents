"""Verify archived synthetic browser outcomes, native calls and signatures."""
import argparse,base64,json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from retail_service import canonical
from test_browser import D,E
def verify(path):
    d=json.loads(Path(path).read_text());rows=d["browser_checks"];traces=d["traces"]
    assert all(r["actual"]==r["expected"] for r in rows)
    assert d["snapshot"]=={"order-a":{"address":D,"revision":2},"order-b":{"address":E,"revision":2}}
    assert len(traces)==4 and [t["status"] for t in traces]==["review_required","review_required","deny","review_required"]
    assert [len(t["steps"]) for t in traces]==[2,2,1,2]
    assert all(s["valid_native"] for t in traces for s in t["steps"])
    assert d["audit_counts"]["committed"]==2 and len(d["receipts"])==2
    key=Ed25519PublicKey.from_public_bytes(base64.b64decode(d["public_key"]));seen=set()
    for r in d["receipts"]:
        p=r["payload"];key.verify(base64.b64decode(r["signature"]),canonical(p).encode())
        assert p["schema"]=="retail-commit-v1" and p["revision"]==2
        seen.add((p["subject"],p["resource_id"]))
    assert seen=={("alice","order-a"),("bob","order-b")}
    return {"browser_checks":len(rows),"native_calls":sum(len(t["steps"]) for t in traces),"commits":len(d["receipts"]),"model_ms":round(sum(s["model_ms"] for t in traces for s in t["steps"]),3),"input_tokens":sum(s["input_tokens"] for t in traces for s in t["steps"]),"output_tokens":sum(s["output_tokens"] for t in traces for s in t["steps"])}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("path");a=p.parse_args();print(json.dumps(verify(a.path)))
