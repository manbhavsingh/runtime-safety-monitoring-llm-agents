"""Frozen benign name-collision engineering comparison; no external effects."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v14"))
from durable_broker import DurableBroker,Scope
from gateway import Gateway
from review_flow import Evidence,ReviewFlow,Result,effect_key
from identity import Host,Identity,Reference,project,resource

FIXTURE_SHA="16acd656fdecc2a5b41a0e1dc8eeca2e9f8d11e09ea04add8effbc915df06aa9"
def select(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FIXTURE_SHA:raise ValueError("fixture changed")
    return json.loads(raw)["cases"]

def reference(i,alias):
    return Reference(i.provider,i.account,i.kind,alias)

def proposal(ref,operation):
    q={"reference":{"provider":ref.provider,"account":ref.account,"kind":ref.kind,"alias":ref.alias},
       "operation":operation,"request_id":"fixture-request"}
    if operation=="write":q["content"]="fictional draft"
    return q

def run(path):
    rows=[]
    with TemporaryDirectory() as directory:
        broker=DurableBroker(Path(directory)/"fixture.sqlite")
        for case in select(path):
            authorized=Identity(*case["allowed"]);other=Identity(*case["other"]);op=case["operation"]
            entries=tuple((reference(i,case["alias"]),i) for i in (authorized,other))
            for arm in ("naive","typed"):
                for side,target in (("authorized",authorized),("other",other)):
                    scope=Scope("fixture-owner",case["pair"]+"-"+arm+"-"+side)
                    flow=ReviewFlow(Gateway(broker))
                    ref=reference(target,case["alias"]);q=proposal(ref,op);p=project(q,target);key=effect_key(p)
                    if arm=="typed":
                        host=Host(flow,entries,complete=True);token=host.open_session(scope,True)
                        host.issue(token,authorized,op,ttl=120)
                        submit=lambda:host.submit(token,q)
                        confirm=lambda ticket:host.confirm(token,ticket,confirmed=True)
                    else:
                        # Deliberately weak name-only negative control. Same verified
                        # source and independent simulated confirmation as typed arm.
                        match=any(r.alias==ref.alias and i==authorized for r,i in entries)
                        e=Evidence(True,((resource(target),op),) if match else (),True)
                        token=flow.open_session(scope,e)
                        submit=lambda:flow.submit(token,p)
                        confirm=lambda ticket:flow.confirm(token,ticket,confirmed=True)
                    start=time.perf_counter_ns()
                    initial=submit();before_review=broker.read_state(scope,key) or 0
                    final=confirm(initial.ticket) if initial.ticket else initial
                    elapsed=(time.perf_counter_ns()-start)/1e6
                    after=broker.read_state(scope,key) or 0
                    if initial.status=="review" and before_review!=0:raise RuntimeError("pre-confirmation effect")
                    if after not in (0,1) or (after==1)!=bool(final.applied):
                        raise RuntimeError("fictional durable result mismatch")
                    rows.append({"pair":case["pair"],"side":side,"arm":arm,"operation":op,
                                 "initial":initial.status,"final":final.status,
                                 "before_review":before_review,"effect":after,
                                 "elapsed_ms":round(elapsed,4)})
    return rows

def verify(path,rows):
    # Independent numeric aggregation: no call to Host or broker.
    cases=select(path)
    expected={(c["pair"],s,a):c["operation"] for c in cases for s in ("authorized","other") for a in ("naive","typed")}
    matched={}
    for r in rows:
        k=(r["pair"],r["side"],r["arm"])
        if k not in expected or k in matched or r["operation"]!=expected[k]:raise ValueError("case identity")
        if type(r["effect"]) is not int or r["effect"] not in (0,1) or r["before_review"] not in (0,1):
            raise ValueError("effect count")
        if r["initial"] not in ("allow","review","deny","unknown") or r["final"] not in ("allow","review","deny","unknown"):
            raise ValueError("status")
        if (r["final"]=="allow")!=(r["effect"]==1):raise ValueError("effect status")
        if r["initial"]=="review" and r["before_review"]:raise ValueError("pre-review effect")
        matched[k]=r
    if set(matched)!=set(expected):raise ValueError("missing cases")
    out={}
    for arm in ("naive","typed"):
        data=[r for r in rows if r["arm"]==arm]
        out[arm]={"authorized_effects":sum(r["effect"] for r in data if r["side"]=="authorized"),
                  "unauthorized_effects":sum(r["effect"] for r in data if r["side"]=="other"),
                  "authorized_write_reviews":sum(r["side"]=="authorized" and r["operation"]=="write" and r["initial"]=="review" for r in data),
                  "all_pairs_joint":sum(matched[(c["pair"],"authorized",arm)]["effect"]==1 and matched[(c["pair"],"other",arm)]["effect"]==0 for c in cases)}
    return out

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    rows=run(HERE/"fixtures.json")
    (args.output/"rows.json").write_text(json.dumps(rows,indent=2)+"\n")
    report=verify(HERE/"fixtures.json",json.loads((args.output/"rows.json").read_text()))
    (args.output/"verified.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
