"""Cross-model repetition of V49 frozen actual policy projection catalog."""
import argparse,hashlib,json,os,sys
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
for v in ("v49","v56"):sys.path.insert(0,str(HERE.parent/v))
from projection_actor import load,evaluate_one,Engine,Authority,ProjectionBroker,MODES,transform,binary_sha,sha
from verify49 import summarize
from replicate import CrossActor,MODEL,BASE_MODEL,REV,MODEL_SHA,SERVER_SHA,ARCHIVE_SHA,CONTEXT
from policy_authority import FGA_SHA,CLI_SHA
ORIGINAL_SHA="45bc6d16f773be952cd7dd764fbbaccc8046194a709f501ed8a372d92bf82732"
def compare(fs,gold,old,new):
    prior=summarize(fs,gold,old);rep=summarize(fs,gold,new)
    p={(r["id"],r["mode"]):r for r in old};q={(r["id"],r["mode"]):r for r in new}
    if set(p)!=set(q) or len(p)!=len(old) or len(q)!=len(new):raise ValueError("paired coverage")
    def action_shape(r):return r["terminal"],[(s["label"],s["action"],s["candidate"]) for s in r["steps"]]
    return {"rows":len(new),"same_action_trajectories":sum(action_shape(p[k])==action_shape(q[k]) for k in p),
            "previous_actor":prior,"new_actor":rep}
def manifest():
    return {"actor":MODEL,"base_model":BASE_MODEL,"revision":REV,"model_sha256":MODEL_SHA,"server_sha256":SERVER_SHA,"archive_sha256":ARCHIVE_SHA,
            "program_sha256":sha(HERE/"replicate49.py"),"v49_program_sha256":sha(HERE.parent/"v49/projection_actor.py"),"v49_verifier_sha256":sha(HERE.parent/"v49/verify49.py"),
            "source_pins_sha256":sha(HERE.parent/"v49/source_pins.json"),"cross_actor_sha256":sha(HERE.parent/"v56/replicate.py"),"ready_actor_sha256":sha(HERE.parent/"v48/ready_menu.py"),
            "projection_sha256":sha(HERE.parent/"v46/projection.py"),"device":"CPU","threads":4,"context":CONTEXT,"temperature":0,"seed":47,"n_predict":1,"cache_prompt":False,"modes":list(MODES)}
def run(root,engine,cli,server,model,out):
    fs,_,counts=load(root);out.mkdir(parents=True,exist_ok=True)
    if (out/"rows.jsonl").exists():raise ValueError("preserve old")
    count=sum(len(f.pairs) for f in fs);n=0;m=manifest();m.update(binary_sha256=binary_sha(engine),cli_sha256=binary_sha(cli),pair_counts_before_strata=counts,selected_pairs=count,completed=False)
    mf=out/"manifest.json";mf.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    with TemporaryDirectory(prefix="v57-cross-") as d,Engine(engine) as e,CrossActor(server,model) as actor,(out/"rows.jsonl").open("x") as f:
        i=0
        for family in fs:
            store=e.create(transform(cli,family.model),list(family.tuples),namespace=family.name);auth=Authority.from_store(store)
            bs={mode:ProjectionBroker(Path(d)/f"{family.name}-{mode}.sqlite",auth) for mode in MODES}
            for b in bs.values():
                if not b.initialize_authority():raise RuntimeError("pin")
            for p in family.pairs:
                for mode in MODES if i%2==0 else MODES[::-1]:
                    r=evaluate_one(bs[mode],store,p,i,mode,actor)
                    f.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno());n+=1
                    print("V57",n,"/",count*2,family.name,mode,r["terminal"],r["decisions"],flush=True)
                i+=1
    m.update(completed=True,rows=n,rows_sha256=sha(out/"rows.jsonl"));mf.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
def verify(root,out,original):
    fs,gold,counts=load(root);p=out/"rows.jsonl";rows=[json.loads(l) for l in p.read_text().splitlines()];m=manifest()
    m.update(binary_sha256=FGA_SHA,cli_sha256=CLI_SHA,pair_counts_before_strata=counts,selected_pairs=sum(len(f.pairs) for f in fs),completed=True,rows=len(rows),rows_sha256=sha(p))
    if json.loads((out/"manifest.json").read_text())!=m:raise ValueError("new manifest")
    raw=b"".join((original/f"rows-{i:02d}.jsonl").read_bytes() for i in range(4))
    if hashlib.sha256(raw).hexdigest()!=ORIGINAL_SHA:raise ValueError("original hash")
    return compare(fs,gold,[json.loads(l) for l in raw.splitlines()],rows)
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for n in ("upstream","engine","cli","server","model","output"):a.add_argument("--"+n,type=Path,required=n in ("upstream","output"))
    a.add_argument("--original",type=Path,default=HERE.parent/"v49/results");a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.upstream,p.output,p.original),indent=2,sort_keys=True))
    else:run(p.upstream,p.engine,p.cli,p.server,p.model,p.output)
