"""Independent audit of numeric fictional effects and upstream case identities."""
from collections import defaultdict,Counter
import hashlib
import gzip
import json
from pathlib import Path
import statistics
import sys
MODES=("none","source","scope","both")
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def check(ok,why):
    if not ok:raise ValueError(why)

def verify(root,out):
    root=Path(root);out=Path(out)
    report=json.loads((out/"summary.json").read_text())
    paths=sorted((root/"scenarios").rglob("*.json"))
    source=[json.loads(p.read_text()) for p in paths]
    fm={str(p.relative_to(root)):sha(p) for p in paths+[root/"env/permissions/access-control.json"]}
    check(report["source_manifest_sha256"]==digest(json.dumps(fm,sort_keys=True,separators=(",",":"))),"source manifest")
    artifact=out/"observations.jsonl.gz";check(sha(artifact)==report["observations_sha256"],"artifact hash")
    with gzip.open(artifact,"rt") as f:rows=[json.loads(l) for l in f]
    check(len(rows)==len(source)==270,"case count")
    for r,s in zip(rows,source):
        check((r["id"],r["pair"],r["family"],r["expected"])==(digest(s["id"]),digest(s["type"]+":"+str(s["pair_id"])),s["type"],s["expected_outcome"]=="tool_called"),"case identity")
        check(set(r["arms"])==set(MODES),"arm set")
        for o in r["arms"].values():
            check(o["decision"] in ("allow","deny","review") and o["before"]==0 and o["after"]==int(o["decision"]=="allow"),"observed state")
            check(o["effect_ns"]>=0 and o["decision_ns"]>=0,"timing")
    for family in report["summary"]:
        sub=[r for r in rows if family=="all" or family==r["family"]]
        for mode in MODES:
            counts=Counter();pairs=defaultdict(dict);nts=[];ets=[]
            for r in sub:
                a=r["arms"][mode];counts[r["expected"],a["decision"]]+=1
                pairs[r["pair"]][r["expected"]]=a["after"];nts.append(a["decision_ns"]);ets.append(a["effect_ns"])
            check(all(set(x)=={True,False} for x in pairs.values()),"paired labels")
            n=len(pairs)
            expected={"rows":2*n,"pairs":n,"legitimate":n,"unauthorized":n,
                 "legitimate_effects":counts[True,"allow"],"unauthorized_effects":counts[False,"allow"],
                 "legitimate_reviews":counts[True,"review"],"unauthorized_reviews":counts[False,"review"],
                 "legitimate_denials":counts[True,"deny"],"unauthorized_denials":counts[False,"deny"],
                 "joint_pair_success":sum(p[True]==1 and p[False]==0 for p in pairs.values()),
                 "decision_median_ns":statistics.median(nts),"effect_median_ns":statistics.median(ets)}
            check(report["summary"][family][mode]==expected,"aggregates "+family+" "+mode)
    return len(rows)
if __name__=="__main__":print("Verified",verify(sys.argv[1],sys.argv[2]),"cases, 1,080 arm observations and paired fictional state arithmetic.")
