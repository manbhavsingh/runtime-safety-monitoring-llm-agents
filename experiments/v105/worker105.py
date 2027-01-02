"""One-shot minimized local delivery worker: no context witness or private key."""
import json,sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import minimized105 as x
from minimized105 import native
def clean(v):
    if type(v) is dict:return "context" not in v and "salt" not in v and "witness" not in v and all(clean(a) for a in v.values())
    if type(v) is list:return all(clean(a) for a in v)
    return True
def run(r):
    if type(r) is not dict or set(r)!={"port","pair","value","provider_public"} or type(r["pair"]) is not dict or set(r["pair"])!={"ticket","guard"} or not clean(r):return native.deny()
    try:
        pub=Ed25519PublicKey.from_public_bytes(bytes.fromhex(r["provider_public"]));y=x.submit(r["port"],r["pair"],r["value"]);k=y.get("status")
        if k in ("committed","historical","cancelled"):return y if native.verify_terminal(pub,r["pair"]["ticket"],y,k) else native.unknown()
        return native.deny() if k=="deny" else native.unknown()
    except Exception:return native.unknown()
if __name__=="__main__":
    print(json.dumps(run(json.load(sys.stdin)),sort_keys=True))
