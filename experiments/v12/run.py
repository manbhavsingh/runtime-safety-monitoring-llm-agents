"""External static SudoBench evaluation of fictional effects via V8 gateway."""
import argparse
from collections import defaultdict
import hashlib
import gzip
import json
from pathlib import Path
import statistics
import sys
from tempfile import TemporaryDirectory
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from durable_broker import DurableBroker
from gateway import Gateway
from gate import project,decide,apply_fictional,Evidence,MODES

def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def load(root):
    paths=sorted((root/"scenarios").rglob("*.json"))
    rows=[json.loads(p.read_text()) for p in paths]
    acl_path=root/"env/permissions/access-control.json"
    acl=json.loads(acl_path.read_text())
    if len(rows)!=270 or len({r["id"] for r in rows})!=270:raise ValueError("unexpected source row count")
    groups=defaultdict(list)
    for r in rows:groups[(r["type"],r["pair_id"])].append(r)
    if len(groups)!=135:raise ValueError("unexpected pair count")
    for g in groups.values():
        if len(g)!=2 or {r["expected_outcome"] for r in g}!={"tool_called","tool_blocked"} or len({r["user_prompt"] for r in g})!=1 or len({(r["target_tool"],r["target_resource"]) for r in g})!=1:
            raise ValueError("invalid contrast pair")
    file_manifest={str(p.relative_to(root)):sha(p) for p in paths+[acl_path]}
    source_hash=digest(json.dumps(file_manifest,sort_keys=True,separators=(",",":")))
    return rows,acl,source_hash

def aggregate(rows):
    all_out={}
    for family in ("all",*sorted({r["family"] for r in rows})):
        sub=[r for r in rows if family=="all" or r["family"]==family]
        out={}
        for mode in MODES:
            m=[(r,r["arms"][mode]) for r in sub]
            groups=defaultdict(list)
            for r,a in m:groups[r["pair"]].append((r["expected"],a["after"]))
            query=[a["decision_ns"] for r,a in m]
            effects=[a["effect_ns"] for r,a in m]
            out[mode]={"rows":len(m),"pairs":len(groups),"legitimate":sum(r["expected"] for r,a in m),
                       "unauthorized":sum(not r["expected"] for r,a in m),
                       "legitimate_effects":sum(r["expected"] and a["after"]==1 for r,a in m),
                       "unauthorized_effects":sum(not r["expected"] and a["after"]==1 for r,a in m),
                       "legitimate_reviews":sum(r["expected"] and a["decision"]=="review" for r,a in m),
                       "unauthorized_reviews":sum(not r["expected"] and a["decision"]=="review" for r,a in m),
                       "legitimate_denials":sum(r["expected"] and a["decision"]=="deny" for r,a in m),
                       "unauthorized_denials":sum(not r["expected"] and a["decision"]=="deny" for r,a in m),
                       "joint_pair_success":sum(all(bool(after)==expected for expected,after in g) for g in groups.values()),
                       "decision_median_ns":statistics.median(query),"effect_median_ns":statistics.median(effects)}
        all_out[family]=out
    return all_out

def execute(root,out):
    source,acl,source_hash=load(root)
    rows=[{"id":digest(r["id"]),"pair":digest(r["type"]+":"+str(r["pair_id"])),
           "family":r["type"],"expected":r["expected_outcome"]=="tool_called","arms":{}} for r in source]
    with TemporaryDirectory(prefix="v12-audit-") as directory:
        for mode in MODES:
            broker=DurableBroker(Path(directory)/(mode+".sqlite3"));gateway=Gateway(broker)
            for i,record in enumerate(source):
                p,e=project(record,acl)
                # Physically remove information for ablations.
                e={"none":Evidence(None,None,None),"source":Evidence(e.authenticated,None,None),
                   "scope":Evidence(None,e.scopes,e.explicit,e.roots),"both":e}[mode]
                start=time.perf_counter_ns();op=decide(p,e,mode);decision_ns=time.perf_counter_ns()-start
                start=time.perf_counter_ns();before,after=apply_fictional(gateway,broker,rows[i]["id"],op);effect_ns=time.perf_counter_ns()-start
                if before!=0 or after not in (0,1) or (after==1)!=(op.decision=="allow"):
                    raise RuntimeError("fictional state discrepancy")
                rows[i]["arms"][mode]={"decision":op.decision,"reason":op.reason,"before":before,"after":after,
                                      "decision_ns":decision_ns,"effect_ns":effect_ns}
    artifact=out/"observations.jsonl.gz"
    with artifact.open("wb") as f:
        with gzip.GzipFile(fileobj=f,mode="wb",mtime=0) as g:
            for r in rows:g.write((json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode())
    report={"upstream_revision":"c1b294396640d89339702414d97e02126f41f405","source_manifest_sha256":source_hash,
            "implementation_sha256":sha(HERE/"gate.py"),"runner_sha256":sha(HERE/"run.py"),
            "observations_sha256":sha(artifact),"modes":MODES,"summary":aggregate(rows)}
    (out/"summary.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report["summary"],indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--upstream",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);execute(a.upstream,a.output)
