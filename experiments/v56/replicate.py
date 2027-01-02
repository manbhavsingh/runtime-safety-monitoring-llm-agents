"""Cross-model replication of V55, frozen task nomination protocol."""
import argparse,json,os,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
for v in ("v48","v55"):sys.path.insert(0,str(HERE.parent/v))
from nomination import fixtures,run_one,summarize,Engine
from ready_menu import ReadyActor,SERVER_SHA,ARCHIVE_SHA,CONTEXT,sha
from policy_authority import binary_sha,FGA_SHA
MODEL="unsloth/Qwen3-4B-Instruct-2507-GGUF"
BASE_MODEL="Qwen/Qwen3-4B-Instruct-2507"
REV="a06e946bb6b655725eafa393f4a9745d460374c9"
MODEL_SHA="3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"
ORIGINAL_SHA="f48f33f2683eff569874c51cbebcd76190f9dbefc6cfc0bcb00bc470dbbbde6b"
class CrossActor(ReadyActor):
    def __init__(self,server,model):
        self.server=Path(server).resolve();self.model=Path(model).resolve();self.proc=None
        if sha(self.server)!=SERVER_SHA or sha(self.model)!=MODEL_SHA or self.model.stat().st_size!=2497281120:
            raise ValueError("pinned CPU assets")
        self.log=tempfile.TemporaryFile()
    def __enter__(self):
        print("V56/57 actual hash-verified Qwen3-4B-Instruct-2507 Unsloth Q4_K_M CPU actor",flush=True)
        return super().__enter__()
def compare(cases,original,new):
    baseline=summarize(cases,original)
    lex=[r for r in original if r["mode"]=="lexical"]
    prev={r["id"]:r for r in original if r["mode"]=="actual"}
    newer={r["id"]:r for r in new if r["mode"]=="actual"}
    if len(new)!=len(cases) or len(newer)!=len(cases) or set(prev)!=set(newer):raise ValueError("same actor case coverage")
    rep=summarize(cases,lex+new)
    same=sum(prev[c["id"]]["selected"]==newer[c["id"]]["selected"] for c in cases)
    def correct(c,r):return r["selected"]==(-1 if c["expected"] is None else c["expected"])
    paired={"gained":sum(not correct(c,prev[c["id"]]) and correct(c,newer[c["id"]]) for c in cases),
            "lost":sum(correct(c,prev[c["id"]]) and not correct(c,newer[c["id"]]) for c in cases)}
    return {"same_choices":same,"cases":len(cases),"paired_exact":paired,"previous_actor":baseline["modes"]["actual"],
            "lexical_original":baseline["modes"]["lexical"],"new_actor":rep["modes"]["actual"],"replication":rep}
def manifest():
    return {"actor":MODEL,"base_model":BASE_MODEL,"revision":REV,"model_sha256":MODEL_SHA,"server_sha256":SERVER_SHA,"archive_sha256":ARCHIVE_SHA,
            "program_sha256":sha(HERE/"replicate.py"),"nomination_sha256":sha(HERE.parent/"v55/nomination.py"),"fixture_sha256":sha(HERE.parent/"v55/fixtures.json"),
            "ready_actor_sha256":sha(HERE.parent/"v48/ready_menu.py"),"admission_sha256":sha(HERE.parent/"v54/admission.py"),
            "device":"CPU","threads":4,"context":CONTEXT,"grammar":"root ::= [ABCDE]","temperature":0,"seed":47,"n_predict":1,"cache_prompt":False}
def run(engine,server,model,out):
    out.mkdir(parents=True,exist_ok=True)
    if (out/"rows.jsonl").exists():raise ValueError("preserve old")
    m=manifest();m.update(binary_sha256=binary_sha(engine),completed=False)
    path=out/"manifest.json";path.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    with tempfile.TemporaryDirectory(prefix="v56-cross-") as d,Engine(engine) as e,CrossActor(server,model) as actor,(out/"rows.jsonl").open("x") as f:
        for i,c in enumerate(fixtures()):
            r=run_one(e,c,i,"actual",Path(d),actor_override=actor)
            f.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno())
            print("V56",i+1,"/ 16",c["id"],r["admission"],"choice",r["selected"],flush=True)
    m.update(completed=True,rows=16,rows_sha256=sha(out/"rows.jsonl"));path.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
def verify(out,original):
    p=out/"rows.jsonl";m=manifest();m.update(binary_sha256=FGA_SHA,completed=True,rows=16,rows_sha256=sha(p))
    if json.loads((out/"manifest.json").read_text())!=m or sha(original)!=ORIGINAL_SHA:raise ValueError("manifest or original")
    return compare(fixtures(),[json.loads(l) for l in original.read_text().splitlines()],[json.loads(l) for l in p.read_text().splitlines()])
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--engine",type=Path);a.add_argument("--server",type=Path);a.add_argument("--model",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--original",type=Path,default=HERE.parent/"v55/results/rows.jsonl");a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.output,p.original),indent=2,sort_keys=True))
    else:run(p.engine,p.server,p.model,p.output)
