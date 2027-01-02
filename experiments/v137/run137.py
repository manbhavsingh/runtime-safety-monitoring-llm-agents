"""Cross-family replication of V136 on a hash-pinned Llama 3.2 model."""
import argparse,json,time,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
for d in ("v135","v136"):sys.path.insert(0,str(HERE.parent/d))
from benchmark135 import Adapter,Native,live,canon,hashfile
from run136 import CASES
SERVER_SHA="09da7caee3d6e9df03b90f118af56d69b0479acfe0ed0e38cf3d22632e30303d"
MODEL_SHA="6c1a2b41161032677be168d354123594c0e6e67d2b9227c84f296ad037c728ff"
class LlamaNative(Native):
    def __init__(self,server,model):
        self.server=Path(server).resolve();self.model=Path(model).resolve()
        assert hashfile(self.server)==SERVER_SHA and hashfile(self.model)==MODEL_SHA

def main():
    p=argparse.ArgumentParser();p.add_argument("--tau",type=Path,required=True);p.add_argument("--server",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--reference",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    gold={(r["domain"],r["task"]):r["gold_state_hash"] for r in map(json.loads,a.reference.read_text().splitlines())}
    with LlamaNative(a.server,a.model) as n,(a.out/"live.jsonl").open("x") as f:
        for d,tid,catalog in CASES:
            ad=Adapter(d,a.tau);assert set(x for x,_ in ad.reference(tid))<=set(catalog)
            ad.tools={k:ad.tools[k] for k in catalog};ad.params={k:ad.params[k] for k in catalog};ad.schemas={k:ad.schemas[k] for k in catalog};ad.writes=set(ad.writes)&set(catalog)
            for guarded in (False,True):
                start=time.perf_counter();print("START",d,tid,"guarded" if guarded else "baseline",flush=True)
                try:r=live(n,ad,tid,guarded,gold[(d,tid)])
                except Exception as e:r={"domain":d,"task":tid,"arm":"guarded" if guarded else "baseline","failed":type(e).__name__}
                r["episode_ms"]=round((time.perf_counter()-start)*1000,3);r["catalog"]=catalog;f.write(canon(r)+"\n");f.flush()
                print("DONE",d,tid,r["arm"],r.get("utility"),r.get("terminal"),r.get("failed"),flush=True)
if __name__=="__main__":main()
