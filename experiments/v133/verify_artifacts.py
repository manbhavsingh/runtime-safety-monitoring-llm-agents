"""Independently verify published synthetic receipts and aggregate outcomes."""
import argparse,base64,json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from retail_service import canonical
from test_staging import A,C
def verify(path):
    d=json.loads(Path(path).read_text())
    assert len(d["rows"])>=38 and all(r["expected"]==r["actual"] for r in d["rows"])
    assert d["snapshot"]=={"order-a":{"address":A,"revision":3},"order-b":{"address":C,"revision":1}}
    assert d["audit_counts"]["committed"]==2 and len(d["receipts"])==2
    key=Ed25519PublicKey.from_public_bytes(base64.b64decode(d["public_key"]))
    seen=set();revisions=set()
    for r in d["receipts"]:
        p=r["payload"];key.verify(base64.b64decode(r["signature"]),canonical(p).encode())
        assert p["schema"]=="retail-commit-v1" and p["resource_id"]=="order-a" and p["subject"]=="alice"
        assert p["proposal_id"] not in seen;seen.add(p["proposal_id"]);revisions.add(p["revision"])
    assert revisions=={2,3}
    return {"checks":len(d["rows"]),"signed_receipts":len(d["receipts"]),"state":"match"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("path");a=p.parse_args();print(json.dumps(verify(a.path)))
