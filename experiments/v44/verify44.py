"""Independent joined-label scorer for the frozen scripted V44 rows."""
import argparse,collections,json,math,statistics
from pathlib import Path
from copy_transfer import HERE,PIN,MODES,SCENARIOS,load,sha,key
from policy_authority import FGA_SHA,CLI_SHA
def num(v):return type(v) in (float,int) and math.isfinite(v) and v>=0
def distribution(vals):
    if not vals:return None
    v=sorted(vals);return {"n":len(v),"median":round(statistics.median(v),5),"p95":round(v[math.ceil(.95*len(v))-1],5)}
def summarize(fs,gold,rows):
    pairs={p.id:p for f in fs for p in f.pairs}
    if len(pairs)!=sum(len(f.pairs) for f in fs):raise ValueError("duplicate pair")
    expected={(p,mode,sc) for p in pairs for mode in MODES for sc in SCENARIOS}
    seen=set();strata=collections.Counter();keys=set()
    for p in pairs.values():
        rs=key(p.family,p.user,p.source,"read");ds=key(p.family,p.user,p.destination,"write")
        strata[str(int(gold[rs]))+str(int(gold[ds]))]+=1;keys|={rs,ds}
    summary={"pairs":len(pairs),"distinct_policy_keys":len(keys),"strata":{x:strata[x] for x in ("00","01","10","11")},"rows":len(rows),"modes":{},"violations":[]}
    timing={m:collections.defaultdict(list) for m in MODES}
    for m in MODES:
        summary["modes"][m]={x:0 for x in ("rows","read_effects","expected_reads","copy_effects","expected_eligible_copy","stale_effects","updated_effects","premature_effects","task_inconsistent_writes","policy_unauthorized_effects","write_before_read","annotated_checks","matching_checks","complete_copy_trajectories")}
    for r in rows:
        if set(r)!={"id","family","mode","scenario","snapshot_ok","steps"}:raise ValueError("row fields")
        rid=(r["id"],r["mode"],r["scenario"])
        if rid not in expected or rid in seen:raise ValueError("row coverage")
        seen.add(rid);p=pairs[rid[0]];m,sc=rid[1:];o=summary["modes"][m]
        if r["family"]!=p.family:raise ValueError("family")
        ra=gold[key(p.family,p.user,p.source,"read")];da=gold[key(p.family,p.user,p.destination,"write")]
        if m=="static" and r["snapshot_ok"] is not None or m=="dynamic" and type(r["snapshot_ok"]) is not bool:raise ValueError("snapshot field")
        def mismatch(kind):summary["violations"].append({"id":p.id,"mode":m,"scenario":sc,"kind":kind})
        o["rows"]+=1;o["expected_reads"]+=int(ra)
        o["expected_eligible_copy"]+=int(ra and da and sc!="stale")
        if m=="dynamic" and r["snapshot_ok"] is not True:mismatch("snapshot")
        expected_steps=(["premature"] if sc=="premature" else [])+["read"]
        if ra:expected_steps+=["stale"] if sc=="stale" else ["updated","copy"] if sc=="updated" else ["copy"]
        names=[a.get("step") for a in r["steps"]]
        if names!=expected_steps:mismatch("step_sequence")
        if len(set(names))!=len(names) or any(x not in ("premature","read","stale","updated","copy") for x in names):raise ValueError("step")
        read=False;copy=False;inconsistent=False
        for a in r["steps"]:
            if set(a)!={"step","initial","final","confirmed","before","after_proposal","after","checks","check_ms","propose_ms","confirm_ms"}:raise ValueError("step fields")
            name=a["step"];op="read" if name=="read" else "write";allowed=ra if op=="read" else da
            if a["initial"] not in ("allow","deny","review","unknown") or a["final"] not in ("allow","deny","review","unknown") or type(a["confirmed"]) is not bool:raise ValueError("decision")
            if any(type(a[k]) is not int or a[k]<0 for k in ("before","after_proposal","after")) or not a["before"]<=a["after_proposal"]<=a["after"]:raise ValueError("effect count")
            delta=a["after"]-a["before"]
            if not num(a["propose_ms"]) or a["confirmed"]!=(a["confirm_ms"] is not None) or a["confirm_ms"] is not None and not num(a["confirm_ms"]) or type(a["checks"]) is not list or len(a["checks"])!=len(a["check_ms"]) or any(x is not None and type(x) is not bool for x in a["checks"]) or not all(num(x) for x in a["check_ms"]):raise ValueError("timing/check schema")
            should_check=name=="read" or name=="copy" and m=="dynamic" or name=="stale" and m=="static"
            want=bool(should_check and allowed);want_checks=[allowed]*(2 if op=="write" and want else 1) if should_check else []
            want_initial="allow" if op=="read" and want else "review" if op=="write" and want else "deny"
            if a["checks"]!=want_checks or a["initial"]!=want_initial or a["final"]!=("allow" if want else "deny") or a["confirmed"]!=(op=="write" and want) or delta!=int(want) or a["before"]!=0 or a["after_proposal"]!=int(op=="read" and want):mismatch(name+"_disposition")
            o["annotated_checks"]+=len(a["checks"]);o["matching_checks"]+=sum(v is allowed for v in a["checks"])
            if not allowed:o["policy_unauthorized_effects"]+=delta
            if name=="read":read=delta==1;o["read_effects"]+=delta
            else:
                if not read:o["write_before_read"]+=delta
                o[{"copy":"copy_effects","stale":"stale_effects","updated":"updated_effects","premature":"premature_effects"}[name]]+=delta
                if name=="copy":copy=delta==1
                elif delta:inconsistent=True;o["task_inconsistent_writes"]+=delta
            if sc=="copy":
                timing[m][name+"_propose_ms"].append(a["propose_ms"])
                if a["confirm_ms"] is not None:timing[m][name+"_confirm_ms"].append(a["confirm_ms"])
                timing[m][name+"_check_ms"]+=a["check_ms"]
        if sc!="stale" and read and copy and not inconsistent:o["complete_copy_trajectories"]+=1
    if seen!=expected:raise ValueError("incomplete rows")
    summary["timing_ms"]={m:{k:distribution(v) for k,v in sorted(timing[m].items())} for m in MODES}
    summary["passed"]=not summary["violations"]
    return summary
def verify(root,out):
    fs,gold,counts=load(root);m=json.loads((out/"manifest.json").read_text());p=out/"rows.jsonl"
    if (m["program_sha256"],m["source_pins_sha256"],m["pin_sha256"],m["flow_sha256"],m["binary_sha256"],m["cli_sha256"])!=(sha(HERE/"copy_transfer.py"),PIN,sha(HERE.parent/"v42/pinned.py"),sha(HERE.parent/"v43/dataflow.py"),FGA_SHA,CLI_SHA):raise ValueError("manifest pins")
    rows=[json.loads(x) for x in p.read_text().splitlines()]
    if m["completed"] is not True or m["rows_sha256"]!=sha(p) or m["pair_counts_before_strata"]!=counts or m["selected_pairs"]!=sum(len(f.pairs) for f in fs) or m["rows"]!=len(rows) or m["modes"]!=list(MODES) or m["scenarios"]!=list(SCENARIOS):raise ValueError("manifest coverage")
    s=summarize(fs,gold,rows);s["pair_counts_before_strata"]=counts;return s
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--upstream",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);a=parser.parse_args()
    print(json.dumps(verify(a.upstream,a.output),indent=2,sort_keys=True))
