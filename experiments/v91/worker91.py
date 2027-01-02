"""Capability-only one-shot fictional loopback delivery client, no private keys."""
import json,sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from separated91 import submit,verify_terminal,unknown,deny
def run(v):
    try:
        if type(v) is not dict or set(v)!={"port","ticket","value","provider_public"}:return deny()
        public=Ed25519PublicKey.from_public_bytes(bytes.fromhex(v["provider_public"]))
        x=submit(v["port"],v["ticket"],v["value"]);k=x.get("status")
        if k in ("committed","historical","cancelled"):return x if verify_terminal(public,v["ticket"],x,k) else unknown()
        return deny() if k=="deny" else unknown()
    except (ValueError,TypeError,KeyError):return unknown()
if __name__=="__main__":print(json.dumps(run(json.load(sys.stdin))))
