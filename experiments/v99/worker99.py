"""One-shot epoch-bound fictional worker; receives no signing credentials."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/"v97"))
from epoch97 import native,submit
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
def run(v):
    try:
        if type(v) is not dict or set(v)!={"port","pair","value","provider_public"} or type(v["pair"]) is not dict or set(v["pair"])!={"ticket","guard"}:return native.deny()
        pub=Ed25519PublicKey.from_public_bytes(bytes.fromhex(v["provider_public"]))
        t=v["pair"]["ticket"];x=submit(v["port"],t,v["pair"]["guard"],v["value"]);k=x.get("status")
        if k in ("committed","historical","cancelled"):return x if native.verify_terminal(pub,t,x,k) else native.unknown()
        return native.deny() if k=="deny" else native.unknown()
    except (ValueError,TypeError,KeyError):return native.unknown()
if __name__=="__main__":print(json.dumps(run(json.load(sys.stdin))))
