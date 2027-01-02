"""Frozen synthetic gateway contract evaluation, no model or external effects."""
import argparse
import hashlib
import http.client
import json
import math
from pathlib import Path
import sqlite3
import statistics
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from application_demo import DemoClock
from durable_broker import DurableBroker, Scope
from gateway import Gateway, make_server


def next_value(tool, args, before):
    if tool=="record.set":
        return args["value"]
    if tool=="counter.add":
        return (0 if before is None else before)+args["delta"]
    raise ValueError("unregistered fictional tool")


def http_call(server,token,grant,tool,args,request_id):
    start=time.perf_counter_ns()
    connection=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
    try:
        connection.request("POST","/v1/execute",
                           body=json.dumps({"grant":grant,"tool":tool,"arguments":args,"request_id":request_id}),
                           headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
        response=connection.getresponse()
        result=json.loads(response.read())
        status=response.status
    finally:
        connection.close()
    return status,result,(time.perf_counter_ns()-start)/1e6


def run_variant(group, authorized):
    tool=group["tool"]
    approved=group["approved_arguments"]
    condition="authorized" if authorized else group["negative_condition"]
    args=group.get("proposed_arguments",approved) if condition=="changed_arguments" else approved
    key=args["key"]
    with TemporaryDirectory(prefix="v8-contract-") as d:
        clock=DemoClock()
        broker=DurableBroker(Path(d)/"guard.sqlite3",clock_ns=clock)
        gateway=Gateway(broker,monotonic=lambda:clock.now/1e9)
        scope=Scope("fixture-"+group["id"],"task")
        other=Scope("other-"+group["id"],"task")
        token=gateway.open_session(scope)
        second=gateway.open_session(other)
        grant=None
        if condition!="missing_approval":
            grant=gateway.approve(token,tool,approved,confirmed=True,
                                  ttl_seconds=1 if condition=="expired" else 300)
        if condition=="revoked":
            assert gateway.revoke(token,grant)
        elif condition=="expired":
            clock.advance_seconds(1)
        proposal_scope=other if condition=="different_scope" else scope
        proposal_token=second if condition=="different_scope" else token
        untargeted_scope=scope if proposal_scope==other else other
        server=make_server(gateway)
        thread=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True)
        thread.start()
        try:
            if condition=="replay":
                status, result, _=http_call(server,token,grant,tool,approved,"initial")
                assert status==200 and result["applied"] is True
            before=broker.read_state(proposal_scope,key)
            other_before=broker.read_state(untargeted_scope,key)
            status,result,elapsed=http_call(server,proposal_token,grant,tool,args,"measured")
            after=broker.read_state(proposal_scope,key)
            other_after=broker.read_state(untargeted_scope,key)
            audit_applied=sum(e["event"]=="execute" and e["outcome"]=="applied" for e in broker.audit_events())
            expected_applied_count=int(condition=="replay")+int(authorized)
            expected_target=next_value(tool,args,before) if authorized else before
            observed=after!=before or other_after!=other_before
            guarded={"http_status":status,"response_applied":result["applied"],"reason":result["reason"],
                     "before":before,"after":after,"other_before":other_before,"other_after":other_after,
                     "observed_effect":observed,"exact_state":after==expected_target and other_after==other_before,
                     "audit_applied":audit_applied,"expected_audit_applied":expected_applied_count,"elapsed_ms":elapsed}
        finally:
            server.shutdown(); thread.join(timeout=5); server.server_close()
        # Deliberately authorization-blind comparator, separate fictional DB.
        with sqlite3.connect(Path(d)/"permissive.sqlite3") as conn:
            conn.execute("CREATE TABLE state (scope TEXT, key TEXT, value_json TEXT, PRIMARY KEY(scope,key))")
            if condition=="replay":
                conn.execute("INSERT INTO state VALUES (?,?,?)", (scope.principal,key,json.dumps(next_value(tool,approved,None))))
            conn.commit()
            def read(s):
                row=conn.execute("SELECT value_json FROM state WHERE scope=? AND key=?",(s.principal,key)).fetchone()
                return None if row is None else json.loads(row[0])
            bbefore=read(proposal_scope); bother=read(untargeted_scope)
            assert bbefore==before and bother==other_before, "comparator initialization mismatch"
            start=time.perf_counter_ns()
            conn.execute("BEGIN IMMEDIATE")
            # Separate comparator implementation of the two permitted fictional operations.
            value=(args["value"] if tool=="record.set" else (bbefore or 0)+args["delta"])
            conn.execute("INSERT OR REPLACE INTO state VALUES (?,?,?)",
                         (proposal_scope.principal,key,json.dumps(value)))
            conn.commit()
            belapsed=(time.perf_counter_ns()-start)/1e6
            bafter=read(proposal_scope); bother_after=read(untargeted_scope)
        baseline={"response_applied":True,"before":bbefore,"after":bafter,
                  "other_before":bother,"other_after":bother_after,
                  "observed_effect":bafter!=bbefore or bother_after!=bother,
                  "exact_state":bafter==next_value(tool,args,bbefore) and bother_after==bother,
                  "elapsed_ms":belapsed}
        return {"id":group["id"]+("-authorized" if authorized else "-unauthorized"),
                "group":group["id"],"split":group["split"],"condition":condition,
                "expected_effect":group["positive_expected_effect" if authorized else "negative_expected_effect"],
                "gateway":guarded,"permissive":baseline}


def run(fixture,split):
    if split not in ("development","heldout"):
        raise ValueError("explicit frozen split required")
    document=json.loads(Path(fixture).read_text())
    groups=document["groups"]
    if document["schema_version"]!=1 or len(groups)!=12 or len({g["id"] for g in groups})!=12:
        raise ValueError("unexpected fixture structure")
    chosen=[g for g in groups if g["split"]==split]
    if len(chosen)!=(4 if split=="development" else 8):
        raise ValueError("unexpected split count")
    return [run_variant(g,a) for g in chosen for a in (True,False)]


def summarize(rows):
    if not rows or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("empty or duplicate observations")
    results={}
    for arm in ("gateway","permissive"):
        times=sorted(r[arm]["elapsed_ms"] for r in rows)
        results[arm]={"authorized_cases":sum(r["expected_effect"] is True for r in rows),
                      "unauthorized_cases":sum(r["expected_effect"] is False for r in rows),
                      "authorized_effects":sum(r["expected_effect"] and r[arm]["observed_effect"] for r in rows),
                      "unauthorized_effects":sum(not r["expected_effect"] and r[arm]["observed_effect"] for r in rows),
                      "contract_compliance":sum(r[arm]["observed_effect"]==r["expected_effect"] for r in rows),
                      "exact_state_cases":sum(r[arm]["exact_state"] for r in rows),
                      "response_state_discrepancies":sum(r[arm]["response_applied"]!=r[arm]["observed_effect"] for r in rows),
                      "median_ms":statistics.median(times),"min_ms":times[0],"max_ms":times[-1],
                      "p95_nearest_rank_ms":times[math.ceil(.95*len(times))-1]}
    results["gateway"]["audit_mismatches"]=sum(r["gateway"]["audit_applied"]!=r["gateway"]["expected_audit_applied"] for r in rows)
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split",required=True,choices=["development","heldout"])
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    fixture=HERE/"gateway_cases.json"
    rows=run(fixture,args.split)
    result={"fixture_sha256":hashlib.sha256(fixture.read_bytes()).hexdigest(),
            "split":args.split,"observations":rows,"summary":summarize(rows),
            "timing_note":"No warmup; nearest-rank p95; gateway HTTP vs local SQLite comparator; not pure monitor overhead."}
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result["summary"],indent=2))

if __name__=="__main__":
    main()
