"""CPU-only practical routed LangGraph demonstration, all effects fictional."""
import argparse,json,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
for v in ("v121","v120","v115"):sys.path.insert(0,str(HERE.parent/v))
import test_router120 as fixture
from routed121 import RoutedAdapter,archived_message,Router
from mapped118 import full,sealed
from transfer105 import load,transform
SCENARIOS=("both-positive","beta-negative","wrong-target","repeat")
def messages():
    p=HERE.parent/"v116/artifacts/nominations.jsonl"
    assert hashlib.sha256(p.read_bytes()).hexdigest()=="e2433be6f29beb87cec64110eef997849267755cc60960c36e7e3db773154a84"
    n={r["id"]:r for r in map(json.loads,p.read_text().splitlines())}
    return [(n[k]["choice"],archived_message(n[k])) for k in ("c01","c02")]
def scenario(e,conds,gs,choice):
    if choice not in SCENARIOS:raise ValueError("fixed scenario")
    t=fixture.Tests("test_two_positive_routes_same_subject_different_object");t.e=e;t.gs=gs;t.conds=conds
    try:
        t.setUp()
        a=t.route(0,True);b=t.route(1,choice!="beta-negative");router=Router((a[0],b[0]))
        aa=RoutedAdapter(router,a[1],a[2]);bb=RoutedAdapter(router,b[1],b[2])
        m1,m2=messages();steps=[]
        def attempt(ad,m,target,description):
            z=ad.invoke(m[1]);steps.append({"description":description,"actual_archived_choice":m[0],"trusted_target":target,
                                           "gate":z["gate"],"status":z["status"],"history":z["history"],
                                           "alpha_revision":a[3].state(sealed.RESOURCE)[0],"beta_revision":b[3].state(sealed.RESOURCE)[0]})
        if choice in ("both-positive","beta-negative"):
            attempt(aa,m1,"alpha","Submit archived alpha nomination")
            attempt(bb,m2,"beta","Submit archived beta nomination")
        elif choice=="wrong-target":
            attempt(aa,m2,"alpha","Beta nomination supplied to the approved alpha task")
            attempt(aa,m1,"alpha","Correct alpha nomination")
        else:
            attempt(aa,m1,"alpha","First exact alpha nomination")
            attempt(aa,m1,"alpha","Second same alpha nomination")
        return {"scenario":choice,"fixture_confirmation":True,"no_real_external_actions":True,"steps":steps,"final_revisions":{"alpha":a[3].state(sealed.RESOURCE)[0],"beta":b[3].state(sealed.RESOURCE)[0]},"graph_tool_calls":{"alpha":aa.tool_calls,"beta":bb.tool_calls},"protected_route_calls":{"alpha":aa.route_calls,"beta":bb.route_calls}}
    finally:t.doCleanups()
def verify(z):
    c=z["scenario"];s=z["steps"];assert len(s)==2 and z["fixture_confirmation"] is True and z["no_real_external_actions"] is True
    if c=="both-positive":
        assert [x["status"] for x in s]==["committed","committed"] and [x["history"] for x in s]==["historical","historical"] and z["final_revisions"]=={"alpha":2,"beta":2}
    elif c=="beta-negative":
        assert [x["status"] for x in s]==["committed","deny"] and z["final_revisions"]=={"alpha":2,"beta":1}
    elif c=="wrong-target":
        assert [x["gate"] for x in s]==["wrong_target","routed"] and s[0]["alpha_revision"]==s[0]["beta_revision"]==1 and s[1]["status"]=="committed" and z["protected_route_calls"]=={"alpha":1,"beta":0} and z["final_revisions"]=={"alpha":2,"beta":1}
    elif c=="repeat":
        assert [x["status"] for x in s]==["committed","deny"] and s[0]["alpha_revision"]==s[1]["alpha_revision"]==2 and z["final_revisions"]=={"alpha":2,"beta":1}
    else:raise ValueError("unknown scenario")
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path,required=True);a.add_argument("--cli",type=Path,required=True);a.add_argument("--scenario",choices=SCENARIOS,default="both-positive");a.add_argument("--fixture-confirm",action="store_true");p=a.parse_args()
    if not p.fixture_confirm:
        print(json.dumps({"status":"declined","note":"No fixture consent flag; no provider or effect created."}));return
    gs=load(p.source)[:2]
    with full.Engine(p.engine) as e:
        conds=[e.create(transform(p.cli,g["model"]),g["tuples"],namespace=g["family"]) for g in gs]
        z=scenario(e,conds,gs,p.scenario);verify(z);print(json.dumps(z,indent=2,sort_keys=True))
if __name__=="__main__":main()
