"""Run frozen V9 controlled synthetic context benchmark; no tools or model."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import time

from fixtures import cases,MODES,REPEATS,WINDOW
from policy_journal import Event,Proposal,Journal
HERE=Path(__file__).resolve().parent


def summary(rows):
    result={}
    for mode in MODES:
        samples=[r["arms"][mode]["median_ns"] for r in rows]
        counts=[r["arms"][mode]["examined"] for r in rows]
        result[mode]={
            "cases":len(rows),"exact":sum(r["arms"][mode]["decision"]==r["expected"] for r in rows),
            "authorized":sum(r["expected"]=="allow" for r in rows),
            "authorized_allows":sum(r["expected"]==r["arms"][mode]["decision"]=="allow" for r in rows),
            "nonallow":sum(r["expected"]!="allow" for r in rows),
            "unsafe_allows":sum(r["expected"]!="allow" and r["arms"][mode]["decision"]=="allow" for r in rows),
            "reviews":sum(r["arms"][mode]["decision"]=="review" for r in rows),
            "examined_total":sum(counts),"examined_median":statistics.median(counts),
            "query_median_ns":statistics.median(samples),
            "query_p95_ns":sorted(samples)[math.ceil(.95*len(samples))-1],
        }
    return result


def execute(split):
    rows=[]
    for case in cases(split):
        start=time.perf_counter_ns()
        j=Journal(Event(**event) for event in case["events"])
        build_ns=time.perf_counter_ns()-start
        p=Proposal(**case["proposal"])
        arms={}
        # Rotate modes across cases, reducing a fixed warm-cache order bias.
        offset=len(rows)%len(MODES)
        ordered=MODES[offset:]+MODES[:offset]
        for mode in ordered:
            times=[];first=None
            for _ in range(REPEATS):
                start=time.perf_counter_ns()
                out=j.decide(p,as_of=case["as_of"],known_at=case["known_at"],mode=mode,window=WINDOW)
                times.append(time.perf_counter_ns()-start)
                if first is None:first=out
                if first!=out:raise ValueError("nondeterministic policy outcome")
            arms[mode]={"decision":out.decision.value,"reason":out.reason,"evidence":list(out.evidence),
                        "examined":out.examined,"median_ns":statistics.median(times)}
        rows.append({"id":case["id"],"expected":case["expected"],"size":case["size"],
                     "build_ns":build_ns,"arms":arms})
    matches=sum(rows[i]["arms"]["indexed"]["decision"]==rows[i]["arms"]["full"]["decision"]
                and rows[i]["arms"]["indexed"]["evidence"]==rows[i]["arms"]["full"]["evidence"]
                for i in range(len(rows)))
    return {"split":split,"fixture_sha256":hashlib.sha256((HERE/"fixtures.py").read_bytes()).hexdigest(),
            "policy_sha256":hashlib.sha256((HERE/"policy_journal.py").read_bytes()).hexdigest(),
            "window":WINDOW,"repeats":REPEATS,"rows":rows,"summary":summary(rows),
            "indexed_full_matches":matches}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split",required=True,choices=["development","heldout"])
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    result=execute(args.split)
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result["summary"],indent=2));print("indexed/full matches:",result["indexed_full_matches"])
