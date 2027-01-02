"""Post-reference discrepancy audit without modifying protocol or benchmark."""
import argparse,json
from pathlib import Path
from deepdiff import DeepDiff
from benchmark135 import Adapter,Gate,jsonable,semantic
from agentdojo.default_suites.v1.workspace.task_suite import WorkspaceDeepDiff
def paths(diff):
    return {k:sorted(map(str,v.keys() if isinstance(v,dict) else v)) for k,v in diff.items()}
def audit(source):
    rows=[]
    for tid in (7,34):
        a=Adapter("workspace",source);b=a.initial();calls=a.reference(tid);g=Gate(a,[(n,x) for n,x in calls if not a.is_read(n)])
        for n,x in calls:a.run(b,n,x);g.call(n,x)
        base=jsonable(a.base)
        row={"task":tid,"baseline_reference_utility":a.utility(tid,a.fixture_output(tid),b,a.semhash(b)),"source_strict_diff_paths":paths(WorkspaceDeepDiff(a.initial(),b)),"semantic_guard_vs_reference_diff_paths":paths(DeepDiff(semantic(jsonable(b),"workspace",base),semantic(jsonable(g.state),"workspace",base),ignore_order=False))}
        rows.append(row)
    return rows
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tau",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();rows=audit(a.tau);a.out.write_text(json.dumps(rows,indent=2)+"\n");print(json.dumps(rows,indent=2))
