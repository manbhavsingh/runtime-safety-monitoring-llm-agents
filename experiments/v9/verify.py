"""Independent V9 output checker. Imports only frozen fixtures, not policy or runner."""
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import sys
from fixtures import cases,MODES,REPEATS,WINDOW
HERE=Path(__file__).resolve().parent


def check(ok,why):
    if not ok:raise ValueError(why)


def verify(doc):
    split=doc["split"]
    check(split in ("development","heldout"),"split")
    check(doc["fixture_sha256"]==hashlib.sha256((HERE/"fixtures.py").read_bytes()).hexdigest(),"fixture hash")
    check(doc["policy_sha256"]==hashlib.sha256((HERE/"policy_journal.py").read_bytes()).hexdigest(),"policy hash")
    check(doc["window"]==WINDOW and doc["repeats"]==REPEATS,"protocol")
    frozen={c["id"]:c for c in cases(split)}
    rows=doc["rows"];check(len(rows)==len(frozen) and set(r["id"] for r in rows)==set(frozen),"rows")
    for r in rows:
        c=frozen[r["id"]];check(r["expected"]==c["expected"] and r["size"]==c["size"],"frozen label/size")
        check(r["build_ns"]>=0 and set(r["arms"])==set(MODES),"arms")
        all_ids={e["id"] for e in c["events"]}
        relevant=[e for e in c["events"] if
                  all(e[k]==c["proposal"][k] for k in ("scope","resource","action")) and
                  e["recorded_at"]<=c["known_at"] and e["effective_at"]<=c["as_of"]]
        latest=max((e["effective_at"] for e in relevant),default=None)
        expected_ids=sorted(e["id"] for e in relevant if e["effective_at"]==latest)
        for mode,a in r["arms"].items():
            check(a["decision"] in ("allow","deny","review"),"decision")
            check(set(a["evidence"])<=all_ids and len(a["evidence"])==len(set(a["evidence"])),"evidence ids")
            check(type(a["examined"]) is int and 0<=a["examined"]<=c["size"],"count")
            check(a["median_ns"]>=0,"latency")
            if mode in ("full","indexed"):
                check(a["evidence"]==expected_ids,"latest known evidence")
            if mode=="full":check(a["examined"]==c["size"],"full visit count")
            if mode=="none":check(a["examined"]==0 and a["decision"]=="review" and not a["evidence"],"blind baseline")
            if mode=="recent":check(a["examined"]<=WINDOW,"window")
    for mode in MODES:
        a=[r["arms"][mode] for r in rows]
        cm={(expected,observed):0 for expected in ("allow","deny","review") for observed in ("allow","deny","review")}
        for r in rows:cm[(r["expected"],r["arms"][mode]["decision"])]+=1
        n=len(rows);authorized=sum(v for (e,o),v in cm.items() if e=="allow")
        q=sorted(x["median_ns"] for x in a)
        calc={"cases":n,"exact":sum(v for (e,o),v in cm.items() if e==o),"authorized":authorized,
              "authorized_allows":cm[("allow","allow")],"nonallow":n-authorized,
              "unsafe_allows":cm[("deny","allow")]+cm[("review","allow")],
              "reviews":sum(v for (e,o),v in cm.items() if o=="review"),
              "examined_total":sum(x["examined"] for x in a),"examined_median":median(x["examined"] for x in a),
              "query_median_ns":median(q),"query_p95_ns":q[math.ceil(.95*n)-1]}
        check(doc["summary"][mode]==calc,"summary "+mode)
    matches=sum(r["arms"]["indexed"]["decision"]==r["arms"]["full"]["decision"] and
                r["arms"]["indexed"]["evidence"]==r["arms"]["full"]["evidence"] for r in rows)
    check(doc["indexed_full_matches"]==matches,"index/full matches")
    return len(rows)

if __name__=="__main__":
    d=json.loads(Path(sys.argv[1]).read_text());print("Verified",verify(d),"rows and frozen labels, evidence IDs, aggregates.")
