"""API acceptance suite: only synthetic test identities and isolated TLS."""
import json, sys, urllib.request, ssl, concurrent.futures, base64
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from retail_service import canonical
A={"address1":"1 Oak St","address2":"","city":"Example","state":"CA","country":"USA","zip":"90000"}
B={**A,"address1":"2 Pine St"}
C={**A,"address1":"3 Elm St"}
def run(base, ca, alice, bob, wrong, public_key):
    ctx=ssl.create_default_context(cafile=ca); rows=[]
    def call(route, token, data):
        req=urllib.request.Request(base+"/"+route, data=canonical(data).encode(), headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
        with urllib.request.urlopen(req,context=ctx,timeout=10) as resp:return json.load(resp)
    def check(name,result,expected):
        actual=result["status"];rows.append({"case":name,"expected":expected,"actual":actual})
        assert actual==expected,(name,actual,expected);return result
    def delegate(token):return check("delegation",call("delegate",token,{}),"delegated")["agent_token"]
    def state(token,order="order-a"):return call("read",token,{"kind":"order","resource_id":order})["resource"]
    def proposal(agent,addr=B,order="order-a"):return call("propose",agent,{"tool":"modify_pending_order_address","arguments":{"order_id":order,**addr}})
    def decide(user,p,confirm=True,fp=None):return call("approve",user,{"proposal_id":p["proposal_id"],"fingerprint":fp or p["fingerprint"],"confirm":confirm})
    def execute(a,p,addr=B):return call("execute",a,{"proposal_id":p["proposal_id"],"tool":"modify_pending_order_address","arguments":{"order_id":"order-a",**addr}})
    check("missing_identity",call("delegate","invalid",{}),"deny")
    check("different_client",call("delegate",wrong,{}),"deny")
    a=delegate(alice); b=delegate(bob)
    check("cross_customer_read",call("read",a,{"kind":"order","resource_id":"order-b"}),"deny")
    check("cross_customer_propose",proposal(a,order="order-b"),"deny")
    check("human_cannot_propose",proposal(alice),"deny")
    p=check("proposal",proposal(a),"review_required")
    check("agent_cannot_review",call("review",a,{"proposal_id":p["proposal_id"]}),"deny")
    review=check("authenticated_review",call("review",alice,{"proposal_id":p["proposal_id"]}),"review_required")
    assert review["preview"]["arguments"]["address1"]==B["address1"]
    check("not_approved",execute(a,p),"deny")
    check("human_cannot_execute",execute(alice,p),"deny")
    check("wrong_customer_approval",decide(bob,p),"deny")
    check("agent_cannot_approve",decide(a,p),"deny")
    check("wrong_fingerprint",decide(alice,p,fp="not-the-fingerprint"),"deny")
    check("approve",decide(alice,p),"approved")
    check("mutated_action",execute(a,p,C),"deny")
    assert state(a)["revision"]==1
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        results=list(pool.map(lambda _:execute(a,p),range(6)))
    assert sorted(x["status"] for x in results)==["committed"]+["deny"]*5
    rows.append({"case":"concurrent_exactly_once","expected":"1 commit / 5 deny","actual":"1 commit / 5 deny"})
    receipt=next(x["receipt"] for x in results if x["status"]=="committed")
    key=Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key))
    key.verify(base64.b64decode(receipt["signature"]),canonical(receipt["payload"]).encode())
    assert receipt["payload"]["fingerprint"]==p["fingerprint"] and receipt["payload"]["revision"]==2
    try:key.verify(base64.b64decode(receipt["signature"]),canonical({**receipt["payload"],"revision":999}).encode())
    except Exception:pass
    else:raise AssertionError("tampered receipt verified")
    rows.append({"case":"signature_and_tamper","expected":"valid / reject","actual":"valid / reject"})
    check("replay",execute(a,p),"deny")
    assert state(a)["revision"]==2 and state(a)["address"]==B and state(b,"order-b")["revision"]==1
    p=proposal(a,C);check("decline",decide(alice,p,False),"declined");check("declined_execution",execute(a,p,C),"deny")
    p=proposal(a,C);check("approve_revoke",decide(alice,p),"approved");check("revoke",call("revoke",alice,{"proposal_id":p["proposal_id"]}),"revoked");check("revoked_execution",execute(a,p,C),"deny")
    p=proposal(a,C);q=proposal(a,A);check("approve_stale",decide(alice,p),"approved");check("approve_other",decide(alice,q),"approved");check("other_commit",execute(a,q,A),"committed");check("stale_revision",execute(a,p,C),"deny")
    p=proposal(a,C);check("approve_before_logout",decide(alice,p),"approved")
    check("logout",call("logout",alice,{}),"revoked");check("after_logout",execute(a,p,C),"deny")
    check("logged_out_token_redelegation",call("delegate",alice,{}),"deny")
    check("after_logout_read",call("read",a,{"kind":"order","resource_id":"order-a"}),"deny")
    assert state(b,"order-b")["revision"]==1
    return rows
if __name__=="__main__":
    from staging_provider import signed_receipt
    print("provider import exists")
