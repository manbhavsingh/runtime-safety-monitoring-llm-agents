"""Standalone fictional context receipt with AEAD host-only witness.
This is a constrained loopback prototype, not an authenticated network or
a production key distribution scheme. Provider and trusted host share a
fresh independent fixture key. Workers do not receive that key.
"""
import sys,hashlib,secrets,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v105"))
import minimized105 as legacy
from minimized105 import (native,RESOURCE,scope,publish_request,observe_request,
    publish_http,observe_http,submit,issue_pair,verify_witness,verify_observation,
    check_policy,force_pair,context_valid)
stop=legacy.stop
DOMAIN="context-witness-aead-v107"
def key_id(key):
    if type(key) is not bytes or len(key)!=32:raise ValueError("independent 256-bit witness key required")
    return hashlib.sha256(b"key-id-v107\0"+key).hexdigest()

def aad(req,receipt):
    return native.enc({"domain":DOMAIN,"request":req,"receipt":receipt})

def encrypt_witness(key,req,receipt,witness):
    key_id(key)
    if not verify_witness(receipt,witness):raise ValueError("witness mismatches signed receipt")
    nonce=secrets.token_bytes(12)
    ciphertext=AESGCM(key).encrypt(nonce,native.enc(witness),aad(req,receipt))
    return {"nonce":nonce.hex(),"ciphertext":ciphertext.hex()}

def open_witness(key,issuer_pub,provider_pub,p,req,response,now):
    try:
        key_id(key)
        if type(response) is not dict or set(response)!={"status","receipt","sealed_witness"} or response["status"]!="observed":return None
        r=response["receipt"];s=response["sealed_witness"]
        if not verify_observation(issuer_pub,provider_pub,p,req,r,now):return None
        if type(s) is not dict or set(s)!={"nonce","ciphertext"} or any(type(s[k]) is not str for k in s):return None
        nonce=bytes.fromhex(s["nonce"]);ct=bytes.fromhex(s["ciphertext"])
        if len(nonce)!=12 or not 16<=len(ct)<=8192 or nonce.hex()!=s["nonce"] or ct.hex()!=s["ciphertext"]:return None
        w=native.parse(AESGCM(key).decrypt(nonce,ct,aad(req,r)))
        return w if verify_witness(r,w) else None
    except Exception:return None

class Provider(legacy.Provider):
    def __init__(self,db,*,witness_key,**kw):
        self.witness_key_id=key_id(witness_key)
        self._witness_key=witness_key
        super().__init__(db,**kw)
    def _meta_body(self,n):
        return {**super()._meta_body(n),"protocol":107,"witness_key_id":self.witness_key_id}
    def observe(self,req):
        # V105 obtains the raw witness only inside the trusted provider.
        # Every response serializable to the client contains encrypted bytes.
        try:
            result=super().observe(req)
            if result["status"]!="observed":return result
            r=result["receipt"];sealed=encrypt_witness(self._witness_key,req,r,result["witness"])
            return {"status":"observed","receipt":r,"sealed_witness":sealed}
        except Exception:return native.unknown()

def start(p):
    if type(p) is not Provider:raise ValueError("sealed fictional provider")
    s=ThreadingHTTPServer(("127.0.0.1",0),legacy.Handler);s.provider=p
    t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start()
    return s,t
