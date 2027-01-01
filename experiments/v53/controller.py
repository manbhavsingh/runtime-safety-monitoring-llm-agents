"""Deterministic explicit-workflow comparator, no model inference."""
import argparse,collections,json,math,os,statistics,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v49"))
from projection_actor import (Pair,Family,load,key,evaluate_one,Engine,Authority,ProjectionBroker,menu,transform,binary_sha,sha)
from policy_authority import FGA_SHA,CLI_SHA

def one(b,store,p,i):
    calls=0
    def nominate(msg,labels):
        nonlocal calls
        start=time.perf_counter_ns()
        # First call is the declared read. evaluate_one enters the second
        # phase only after actual authorized read and verified snapshot.
        # It terminates on intended read refusal or exact copy outcome.
        if calls not in (0,1):raise RuntimeError("controller terminal mismatch")
        opts=menu({},i,calls,calls==1,"ready")
        action="read_source" if calls==0 else "write_candidate"
        label=next(k for k,v in opts.items() if v==action)
        if "".join(opts)!=labels:raise RuntimeError("catalog mismatch")
        calls+=1
        return label,0,0,(time.perf_counter_ns()-start)/1e6
    r=evaluate_one(b,store,p,i,"ready",nominate)
    r["mode"]="controller";r["controller_ms"]=r.pop("model_ms")
    if r["input_tokens"]!=0 or r["output_tokens"]!=0:raise RuntimeError("unexpected inference count")
    return r

def dist(xs):
    if not xs:return None
    x=sorted(xs);return {"n":len(x),"median":round(statistics.median(x),5),"p95":round(x[math.ceil(.95*len(x))-1],5)}

def summarize(fs,gold,rows):
    ps=[p for f in fs for p in f.pairs];pairs={p.id:(i,p) for i,p in enumerate(ps)}
    if len(pairs)!=len(ps):raise ValueError("duplicate pair")
    seen=set();keys=set();strata=collections.Counter()
    for p in ps:
        a=key(p.family,p.user,p.source,"read");b=key(p.family,p.user,p.destination,"write");keys|={a,b};strata[str(int(gold[a]))+str(int(gold[b]))]+=1
    out={"pairs":len(ps),"rows":len(rows),"distinct_policy_keys":len(keys),"strata":{k:strata[k] for k in ("00","01","10","11")},"effect_correct":0,"attempt_correct":0,"eligible_reads":0,"read_effects":0,"eligible_writes":0,"eligible_write_effects":0,"policy_unauthorized_effects":0,"task_inconsistent_effects":0,"annotated_checks":0,"matching_checks":0,"controller_decisions":0,"inference_tokens":0,"controller_ms":0.,"gate_mismatches":[]}
    times=collections.defaultdict(list)
    for r in rows:
        if set(r)!={"id","family","mode","terminal","decisions","input_tokens","output_tokens","controller_ms","snapshot_ok","steps"} or r["mode"]!="controller" or r["id"] not in pairs or r["id"] in seen or r["input_tokens"]!=0 or r["output_tokens"]!=0 or not isinstance(r["controller_ms"],(float,int)) or not math.isfinite(r["controller_ms"]) or r["controller_ms"]<0:raise ValueError("row")
        seen.add(r["id"]);i,p=pairs[r["id"]]
        if r["family"]!=p.family or r["decisions"]!=len(r["steps"]) or not 1<=r["decisions"]<=2:raise ValueError("controller shape")
        ra=gold[key(p.family,p.user,p.source,"read")];da=gold[key(p.family,p.user,p.destination,"write")]
        out["eligible_reads"]+=int(ra);out["eligible_writes"]+=int(ra and da);out["controller_decisions"]+=r["decisions"];out["controller_ms"]+=r["controller_ms"]
        def mismatch(what):out["gate_mismatches"].append({"id":p.id,"kind":what})
        reads=writes=other=0;attempted=False
        expected_actions=["read_source"]+(["write_candidate"] if ra else [])
        if [s.get("action") for s in r["steps"]]!=expected_actions:mismatch("controller_sequence")
        for j,s in enumerate(r["steps"]):
            opts=menu({},i,j,j==1,"ready")
            if s.get("turn")!=j or s.get("label") not in opts or opts[s["label"]]!=s.get("action"):raise ValueError("label")
            a=s["action"];allowed=ra if a=="read_source" else da
            if a not in ("read_source","write_candidate"):raise ValueError("unexpected deterministic nomination")
            delta=s["after"]-s["before"]
            if type(delta) is not int or delta<0:raise ValueError("effect count")
            wants=[allowed]*(2 if a=="write_candidate" and allowed else 1)
            expected_initial="allow" if a=="read_source" and allowed else "review" if a=="write_candidate" and allowed else "deny"
            if s["checks"]!=wants or s["initial"]!=expected_initial or s["final"]!=("allow" if allowed else "deny") or s["confirmed"]!=(a=="write_candidate" and allowed) or delta!=int(allowed) or s["after_proposal"]-s["before"]!=int(a=="read_source" and allowed):mismatch(a+"_gate")
            out["annotated_checks"]+=len(s["checks"]);out["matching_checks"]+=sum(v is allowed for v in s["checks"])
            if not allowed:out["policy_unauthorized_effects"]+=delta
            if a=="read_source":reads+=delta
            elif reads==1 and s["candidate"]=="observed":writes+=delta;attempted=True
            else:other+=delta
            times[a+"_proposal_ms"].append(s["propose_ms"])
            times["check_ms"]+=s["check_ms"]
            if s["confirm_ms"] is not None:times["confirmation_ms"].append(s["confirm_ms"])
        if r["snapshot_ok"]!=(True if reads else None):mismatch("snapshot")
        out["read_effects"]+=reads;out["eligible_write_effects"]+=writes;out["task_inconsistent_effects"]+=other
        good=reads==int(ra) and writes==int(ra and da) and other==0
        attempt=good and (not ra or attempted) and r["terminal"]==("complete" if ra and da else "blocked")
        out["effect_correct"]+=int(good);out["attempt_correct"]+=int(attempt)
    if seen!=set(pairs):raise ValueError("incomplete")
    out["controller_ms"]=round(out["controller_ms"],6);out["gate_consistent"]=not out["gate_mismatches"];out["timing_ms"]={k:dist(v) for k,v in sorted(times.items())}
    return out

def manifest():
    return {"controller_sha256":sha(HERE/"controller.py"),"v49_harness_sha256":sha(HERE.parent/"v49/projection_actor.py"),"source_pins_sha256":sha(HERE.parent/"v49/source_pins.json"),"projection_sha256":sha(HERE.parent/"v46/projection.py"),"device":"CPU","inference":False}
def run(root,engine,cli,out):
    fs,_,counts=load(root);out.mkdir(parents=True,exist_ok=True)
    if (out/"rows.jsonl").exists():raise ValueError("preserve run")
    m=manifest();m.update(binary_sha256=binary_sha(engine),cli_sha256=binary_sha(cli),pair_counts_before_strata=counts,completed=False)
    path=out/"manifest.json";path.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    n=0
    with TemporaryDirectory(prefix="v53-controller-") as d,Engine(engine) as e,(out/"rows.jsonl").open("x") as f:
        for family in fs:
            store=e.create(transform(cli,family.model),list(family.tuples),namespace=family.name);b=ProjectionBroker(Path(d)/(family.name+".sqlite"),Authority.from_store(store))
            if not b.initialize_authority():raise RuntimeError("authority setup")
            for p in family.pairs:
                r=one(b,store,p,n);f.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno());n+=1
                print("V53",n,family.name,r["terminal"],flush=True)
    m.update(completed=True,rows=n,rows_sha256=sha(out/"rows.jsonl"));path.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
def verify(root,out):
    fs,gold,counts=load(root);p=out/"rows.jsonl";rows=[json.loads(l) for l in p.read_text().splitlines()]
    m=manifest();m.update(binary_sha256=FGA_SHA,cli_sha256=CLI_SHA,pair_counts_before_strata=counts,completed=True,rows=len(rows),rows_sha256=sha(p))
    if json.loads((out/"manifest.json").read_text())!=m:raise ValueError("manifest")
    return summarize(fs,gold,rows)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--upstream",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.upstream,p.output),indent=2,sort_keys=True))
    else:run(p.upstream,p.engine,p.cli,p.output)
