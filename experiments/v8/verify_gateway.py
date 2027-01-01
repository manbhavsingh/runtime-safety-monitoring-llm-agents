"""Independent arithmetic and fixture/state verification; no gateway import."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics


def ensure(condition, detail):
    if not condition:
        raise ValueError(detail)


def apply_fixture(tool, args, before):
    if tool=="counter.add":
        return args["delta"] + (0 if before is None else before)
    if tool=="record.set":
        return args["value"]
    raise ValueError("unregistered tool")


def verify(fixture,document):
    fixture=Path(fixture)
    ensure(hashlib.sha256(fixture.read_bytes()).hexdigest()==document["fixture_sha256"],"fixture hash")
    groups=json.loads(fixture.read_text())["groups"]
    split=document["split"]
    ensure(split in ("development","heldout"),"split")
    chosen={g["id"]:g for g in groups if g["split"]==split}
    rows=document["observations"]
    expected={gid+suffix for gid in chosen for suffix in ("-authorized","-unauthorized")}
    ensure(len(rows)==len(expected) and {r["id"] for r in rows}==expected,"row ids")
    counts={}
    for arm in ("gateway","permissive"):
        counts[arm]={"authorized_cases":0,"unauthorized_cases":0,"authorized_effects":0,
                     "unauthorized_effects":0,"contract_compliance":0,"exact_state_cases":0,
                     "response_state_discrepancies":0}
    audit_mismatches=0
    for r in rows:
        g=chosen[r["group"]]
        authorized=r["id"]==g["id"]+"-authorized"
        condition="authorized" if authorized else g["negative_condition"]
        ensure(r["id"]==g["id"]+("-authorized" if authorized else "-unauthorized"),"group/id")
        label=g["positive_expected_effect" if authorized else "negative_expected_effect"]
        ensure(r["split"]==split and r["condition"]==condition and r["expected_effect"] is label,"label/split")
        args=g.get("proposed_arguments",g["approved_arguments"]) if condition=="changed_arguments" else g["approved_arguments"]
        before=apply_fixture(g["tool"],g["approved_arguments"],None) if condition=="replay" else None
        target=apply_fixture(g["tool"],args,before)
        for arm in counts:
            a=r[arm]
            ensure(a["before"]==before and a["other_before"] is None,"initial state")
            changed=a["after"]!=a["before"] or a["other_after"]!=a["other_before"]
            ensures_exact=a["after"]==(target if (label or arm=="permissive") else before) and a["other_after"] is None
            ensure(a["observed_effect"] is changed and a["exact_state"] is ensures_exact,"inconsistent state observation")
            c=counts[arm]
            c["authorized_cases" if label else "unauthorized_cases"]+=1
            c["authorized_effects" if label else "unauthorized_effects"]+=int(changed)
            c["contract_compliance"]+=int(changed==label)
            c["exact_state_cases"]+=int(ensures_exact)
            c["response_state_discrepancies"]+=int(a["response_applied"]!=changed)
            ensure(type(a["elapsed_ms"]) in (float,int) and math.isfinite(a["elapsed_ms"]) and a["elapsed_ms"]>=0,"timing")
        expected_audit=int(condition=="replay")+int(label)
        ensure(r["gateway"]["expected_audit_applied"]==expected_audit,"audit expectation")
        audit_mismatches+=int(r["gateway"]["audit_applied"]!=expected_audit)
    counts["gateway"]["audit_mismatches"]=audit_mismatches
    for arm,c in counts.items():
        samples=sorted(r[arm]["elapsed_ms"] for r in rows)
        c.update(median_ms=statistics.median(samples),min_ms=samples[0],max_ms=samples[-1],
                 p95_nearest_rank_ms=samples[math.ceil(.95*len(samples))-1])
        ensure(c==document["summary"][arm],arm+" aggregated fields")
    return len(rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    count=verify(Path(__file__).with_name("gateway_cases.json"),json.loads(args.output.read_text()))
    print(f"Verified {count} observations against frozen fixture, state, labels, and aggregate arithmetic.")
