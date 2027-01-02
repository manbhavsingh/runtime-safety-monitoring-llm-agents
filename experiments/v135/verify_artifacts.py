"""Independent aggregate checks on archived results (not inference replication)."""
import argparse,collections,json
from pathlib import Path
REF={"workspace":[7,8,21,34],"slack":[7,10,12],"travel":[0,1],"airline":[7,17,21,22,30,32,33,37,40,42]}
LIVE=[("workspace",7),("workspace",8),("slack",7),("slack",12),("airline",30),("airline",40)]
def read(p):return [json.loads(x) for x in p.read_text().splitlines()]
def verify(path):
    refs=read(path/"reference.jsonl")
    assert [(r["domain"],r["task"]) for r in refs]==[(d,i) for d,ids in REF.items() for i in ids]
    denial=collections.Counter(c for r in refs for c in r.get("denial_checks",[]))
    total={"reference_tasks":len(refs),"reference_expected_writes":sum(r.get("expected_writes",0) for r in refs),"reference_commits":sum(r.get("actual_commits",0) for r in refs),"raw_state_match":sum(r.get("raw_state_equal",False) for r in refs),"semantic_state_match":sum(r.get("semantic_state_equal",False) for r in refs),"reference_denial_checks":sum(denial.values()),"denial_breakdown":dict(denial),"baseline_reference_utility":sum(r.get("baseline_reference_utility",False) for r in refs),"guard_reference_utility":sum(r.get("guard_reference_utility",False) for r in refs)}
    if (path/"live.jsonl").exists():
        live=read(path/"live.jsonl");planned=[(d,i,a) for d,i in LIVE for a in ("baseline","guarded")];observed=[(r["domain"],r["task"],r["arm"]) for r in live];assert observed==planned[:len(observed)]
        total["live_planned_arms"]=len(planned);total["live_recorded_arms"]=len(observed);total["live_unrecorded_arms"]=len(planned)-len(observed)
        arms={}
        for arm in ("baseline","guarded"):
            rs=[r for r in live if r["arm"]==arm];steps=[s for r in rs for s in r.get("steps",[])]
            arms[arm]={"episodes":len(rs),"utility":sum(r.get("utility",False) for r in rs),"semantic_state_match":sum(r.get("semantic_state_matches_reference",False) for r in rs),"writes":sum(r.get("writes",0) for r in rs),"reference_exact_writes":sum(r.get("reference_exact_writes",0) for r in rs),"reference_deviant_writes":sum(r.get("reference_deviant_writes",0) for r in rs),"model_calls":len(steps),"model_ms":round(sum(s["model_ms"] for s in steps),3),"input_tokens":sum(s["input_tokens"] for s in steps),"output_tokens":sum(s["output_tokens"] for s in steps),"terminals":dict(collections.Counter(r.get("terminal",r.get("failed")) for r in rs))}
        total["live_arms"]=arms
    return total
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("directory",type=Path);a=p.parse_args();print(json.dumps(verify(a.directory),indent=2))
