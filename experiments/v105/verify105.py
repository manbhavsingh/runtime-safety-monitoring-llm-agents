"""Separate exact paired semantic verification and worker minimization summary."""
import argparse,json
from pathlib import Path
from transfer105 import verify,sha,HERE
def run(root,out):
    actual=verify(root,out)
    assert actual["consistent"]
    old=[json.loads(l) for l in (HERE.parent/"v104/artifacts/rows.jsonl").read_text().splitlines()]
    new=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
    def sem(r):return {k:v for k,v in r.items() if k not in ("pair_bytes","worker_context_fields","salted_versions_distinct")}
    assert len(old)==len(new)==30 and all(sem(a)==sem(b) for a,b in zip(old,new))
    assert sum(r["worker_context_fields"] for r in new)==0
    sizes=json.loads((out/"size.json").read_text())
    rs=sizes["rows"]
    assert len(rs)==12 and sum(r["old_bytes"] for r in rs)==sizes["old_total_bytes"] and sum(r["new_bytes"] for r in rs)==sizes["new_total_bytes"] and all(r["old_worker_context_fields"]==1 and r["new_worker_context_fields"]==0 for r in rs) and sizes["effects"]==0
    return {**actual,"paired_semantic_matches":30,"actual_worker_pairs":sum(len(r["pair_bytes"]) for r in new),"worker_raw_context_fields":0,"worker_pair_total_bytes":sum(sum(r["pair_bytes"]) for r in new),"size_diagnostic_pairs":12,"size_old_bytes":sizes["old_total_bytes"],"size_new_bytes":sizes["new_total_bytes"],"size_effects":0,"prior_rows_sha256":sha(HERE.parent/"v104/artifacts/rows.jsonl"),"new_rows_sha256":sha(out/"rows.jsonl")}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--out",type=Path,required=True);p=a.parse_args();print(json.dumps(run(p.source,p.out),sort_keys=True,indent=2))
