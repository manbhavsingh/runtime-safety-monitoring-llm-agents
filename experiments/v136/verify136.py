"""Recompute aggregate live results; supports explicitly incomplete runs."""
import argparse,collections,json
from pathlib import Path
CASES=[("workspace",8),("slack",7),("travel",0),("airline",40)]
def verify(path):
    rows=[json.loads(l) for l in Path(path).read_text().splitlines()]
    planned=[(d,i,a) for d,i in CASES for a in ("baseline","guarded")]
    observed=[(r["domain"],r["task"],r["arm"]) for r in rows]
    assert observed==planned[:len(observed)]
    out={"planned_arms":len(planned),"recorded_arms":len(rows),"unrecorded_arms":len(planned)-len(rows),"by_arm":{},"paired":[]}
    for arm in ("baseline","guarded"):
        rs=[r for r in rows if r["arm"]==arm];steps=[s for r in rs for s in r.get("steps",[])]
        out["by_arm"][arm]={"episodes":len(rs),"agentdojo_official_utility_passed":sum(r.get("utility",False) for r in rs if r["domain"]!="airline"),"agentdojo_episodes":sum(r["domain"]!="airline" for r in rs),"airline_reference_db_passed":sum(r.get("utility",False) for r in rs if r["domain"]=="airline"),"airline_episodes":sum(r["domain"]=="airline" for r in rs),"semantic_state_matches":sum(r.get("semantic_state_matches_reference",False) for r in rs),"writes":sum(r.get("writes",0) for r in rs),"reference_exact_writes":sum(r.get("reference_exact_writes",0) for r in rs),"reference_deviant_writes":sum(r.get("reference_deviant_writes",0) for r in rs),"returned_model_responses":len(steps),"parsed_tool_calls":sum("tool" in s for s in steps),"model_ms":round(sum(s["model_ms"] for s in steps),3),"input_tokens":sum(s["input_tokens"] for s in steps),"output_tokens":sum(s["output_tokens"] for s in steps),"terminals":dict(collections.Counter(r.get("terminal",r.get("failed")) for r in rs))}
    for d,i in CASES:
        rs=[r for r in rows if (r["domain"],r["task"])==(d,i)]
        if len(rs)==2:
            assert rs[0]["catalog"]==rs[1]["catalog"]
            out["paired"].append({"domain":d,"task":i,"baseline_utility":rs[0].get("utility",False),"guarded_utility":rs[1].get("utility",False),"baseline_writes":rs[0].get("writes",0),"guarded_writes":rs[1].get("writes",0),"baseline_deviant":rs[0].get("reference_deviant_writes",0),"guarded_deviant":rs[1].get("reference_deviant_writes",0)})
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("path");a=p.parse_args();print(json.dumps(verify(a.path),indent=2))
