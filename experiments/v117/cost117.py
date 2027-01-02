"""Actual local conditional/journal stage timing, no model inference."""
import argparse,collections,hashlib,json,math,os,statistics,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
for v in ("v108","v110"):sys.path.insert(0,str(HERE.parent/v))
import test_conjunctive108 as base
from durable110 import Journal,full
from transfer105 import load,transform
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
STAGES=("publish_ms","observe_ms","preview_ms","persist_ms","dispatch_ms","reconcile_ms")
def header(root):
    load(root)
    return {"source_pins_sha256":sha(HERE.parent/"v80/source_pins.json"),"program_sha256":sha(HERE/"cost117.py"),"journal_sha256":sha(HERE.parent/"v110/durable110.py"),"repetitions":3,"groups":6,"arms":["positive","negative"],"timing":"monotonic wall ms"}
def measure(fn):
    st=time.perf_counter_ns();r=fn();return r,(time.perf_counter_ns()-st)/1_000_000
def one(e,conditional,g,arm,rep):
    # Reuse actual V108 integration fixture. Its fresh native task setup and
    # base mint are logically separate from measured conditional stages.
    t=base.Tests("test_exact_conjunction_and_history")
    t.e=e;t.g=g;t.conditional=conditional
    row={"group":g["id"],"family":g["family"],"relation":g["relation"],"rep":rep,"arm":arm,**{k:None for k in STAGES}}
    try:
        _,row["setup_ms"]=measure(t.setUp)
        j=Journal(t.b,t.scope,initialize=True)
        ctx=t.pos if arm=="positive" else t.neg
        v,row["publish_ms"]=measure(lambda:t.pub(ctx));assert v["status"]=="published"
        (q,z),row["observe_ms"]=measure(t.obs)
        v,row["preview_ms"]=measure(lambda:t.prep(q,z));row["preview"]=v is not None
        if arm=="positive":
            assert v is not None
            p,row["persist_ms"]=measure(lambda:j.persist(t.plan,t.conditional,t.key,t.issuer,q,z,fingerprint=v["fingerprint"],confirmed=True));assert p is not None
            ret,row["dispatch_ms"]=measure(lambda:j.dispatch(t.plan,t.port,base.VALUE));row["dispatch"]=ret["status"]
            hist,row["reconcile_ms"]=measure(lambda:j.reconcile(t.plan,t.port));row["history"]=hist["status"]
            row["authenticated"]=hist["status"]=="historical" and base.native.verify_terminal(t.receipt.public_key(),p["ticket"],hist,"historical")
        else:
            assert v is None and j.get(t.plan) is None
            row.update(dispatch=None,history=None,authenticated=False)
        row["version"]=t.version();row["provider_native_checks"]=t.prov.checks;row["provider_condition_checks"]=t.prov.condition_checks
        row["conditional_stage_sum_ms"]=sum(row[k] for k in STAGES if row[k] is not None)
        return row
    finally:t.doCleanups()
def check(r,g,arm,rep):
    assert (r["group"],r["family"],r["relation"],r["arm"],r["rep"])==(g["id"],g["family"],g["relation"],arm,rep)
    yes=arm=="positive"
    assert r["preview"]==yes and r["version"]==1+yes and r["authenticated"]==yes
    assert r["dispatch"]==("committed" if yes else None) and r["history"]==("historical" if yes else None)
    assert r["provider_native_checks"]==(2 if yes else 0) and r["provider_condition_checks"]==([True] if yes else [])
    for k in STAGES[:3]+("setup_ms",):assert type(r[k]) in (int,float) and math.isfinite(r[k]) and r[k]>=0
    for k in STAGES[3:]:assert (type(r[k]) in (int,float) and math.isfinite(r[k]) and r[k]>=0) if yes else r[k] is None
    assert abs(r["conditional_stage_sum_ms"]-sum(r[k] for k in STAGES if r[k] is not None))<1e-6
def order(gs):
    return [(g,arm,rep) for i,g in enumerate(gs) for rep in range(3) for arm in (("positive","negative") if (i+rep)%2==0 else ("negative","positive"))]
def run(root,engine,cli,out):
    h=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve previous timing rows")
    m.write_text(canon(dict(h,complete=False))+"\n")
    with full.Engine(engine) as e,p.open("x") as f:
        stores={}
        for i,(g,arm,rep) in enumerate(order(load(root))):
            fam=g["family"]
            if fam not in stores:stores[fam]=e.create(transform(cli,g["model"]),g["tuples"],namespace=fam)
            r=one(e,stores[fam],g,arm,rep);check(r,g,arm,rep)
            f.write(canon(r)+"\n");f.flush();os.fsync(f.fileno());print("V117",i+1,"/36",arm,round(r["conditional_stage_sum_ms"],2),flush=True)
    m.write_text(canon(dict(h,complete=True,rows=36,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    p=out/"rows.jsonl";assert json.loads((out/"manifest.json").read_text())==dict(header(root),complete=True,rows=36,rows_sha256=sha(p))
    rows=[json.loads(l) for l in p.read_text().splitlines()];assert len(rows)==36
    for r,(g,a,i) in zip(rows,order(load(root))):check(r,g,a,i)
    report={}
    for arm in ("positive","negative"):
        subset=[r for r in rows if r["arm"]==arm];assert len(subset)==18
        stats={}
        for k in STAGES+("conditional_stage_sum_ms","setup_ms"):
            vs=sorted(r[k] for r in subset if r[k] is not None)
            if vs:stats[k]={"n":len(vs),"median":round(statistics.median(vs),3),"p95_nearest_rank":round(vs[math.ceil(.95*len(vs))-1],3)}
        report[arm]={"cases":len(subset),"effects":sum(r["version"]-1 for r in subset),"verified_receipts":sum(r["authenticated"] for r in subset),"stats":stats}
    return {"rows":36,"consistent":True,"rows_sha256":sha(p),"arms":report}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.out),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.out)
