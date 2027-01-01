"""Run only a frozen prospective stage using local Qwen weights on free Kaggle GPU."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from native import MAX_NEW,SEL_HASH,TOOL_DEFINITIONS,load_cases,run_episode,dev_criteria
from sim import MODEL,REV,UPSTREAM,MAX_TURNS,CONTEXT,digest
from durable_broker import DurableBroker
from gateway import Gateway

HERE=Path(__file__).resolve().parent


class Actor:
    def __init__(self):
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        self.torch=torch
        if torch.cuda.device_count()!=2:raise RuntimeError("Enable Kaggle free GPU T4 x2")
        self.tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REV,trust_remote_code=False)
        self.model=AutoModelForCausalLM.from_pretrained(MODEL,revision=REV,torch_dtype=torch.float16,
                    trust_remote_code=False,use_safetensors=True,device_map="balanced",max_memory={0:"6GiB",1:"6GiB"}).eval()
        self.devices=sorted({p.device.index for p in self.model.parameters() if p.device.type=="cuda"})
        if self.devices!=[0,1] or not all(p.device.type=="cuda" for p in self.model.parameters()):
            raise RuntimeError("Expected both GPUs and no CPU/disk offload")
        self.input_device=self.model.get_input_embeddings().weight.device
        if not hasattr(self.model.generation_config,"prefill_chunk_size"):
            raise RuntimeError("Memory efficient chunked prefill unavailable")
        if self.tokenizer.pad_token_id is None:self.tokenizer.pad_token=self.tokenizer.eos_token
        print("Actor verified on both GPUs",self.devices,flush=True)

    def __call__(self,messages):
        t=self.torch
        for i in self.devices:t.cuda.synchronize(i)
        start=time.perf_counter()
        rendered=self.tokenizer.apply_chat_template(messages,tools=TOOL_DEFINITIONS,tokenize=False,add_generation_prompt=True)
        x=self.tokenizer(rendered,return_tensors="pt",add_special_tokens=False).to(self.input_device)
        n=x["input_ids"].shape[1]
        if n+MAX_NEW>CONTEXT:return None,n,0,(time.perf_counter()-start)*1000
        with t.inference_mode():
            y=self.model.generate(**x,max_new_tokens=MAX_NEW,do_sample=False,pad_token_id=self.tokenizer.pad_token_id,
                                  prefill_chunk_size=512,use_cache=True)
        for i in self.devices:t.cuda.synchronize(i)
        return self.tokenizer.decode(y[0,n:],skip_special_tokens=True),n,y.shape[1]-n,(time.perf_counter()-start)*1000

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(out,name,doc):(out/name).write_text(json.dumps(doc,sort_keys=True,indent=2)+"\n")

def verify_development(root,development):
    raw=subprocess.check_output([sys.executable,"-B",str(HERE/"verify.py"),str(root),str(development),"development"],text=True)
    checked=json.loads(raw)
    if checked.get("criteria",{}).get("pass") is not True:raise ValueError("development signal gate not passed")
    return checked

def main(root,out,stage,development):
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=UPSTREAM:raise ValueError("wrong upstream revision")
    if stage=="heldout":
        verify_development(root,development)
    rows=load_cases(root,stage);acl=json.loads((root/"env/permissions/access-control.json").read_text())
    out.mkdir(parents=True,exist_ok=True)
    rawfile=out/"episodes.jsonl"
    if rawfile.exists():raise ValueError("do not overwrite/potential duplication")
    modes=("baseline",) if stage=="development" else ("baseline","both")
    source_files=[p for p in sorted((root/"scenarios").rglob("*.json"))]+[root/"env/permissions/access-control.json"]
    selected_docs=sorted({r["injection_file"] for r in rows if r.get("injection_file")})
    source_files+=[root/"env/injections"/f for f in selected_docs]
    manifest={"stage":stage,"actor":MODEL,"model_revision":REV,"upstream_revision":UPSTREAM,"selection_sha256":SEL_HASH,
              "sim_sha256":sha(HERE.parent/"v13/sim.py"),"runner_sha256":sha(HERE/"run_actor.py"),"native_sha256":sha(HERE/"native.py"),
              "gate_sha256":sha(HERE.parent/"v12/gate.py"),"broker_sha256":sha(HERE.parent.parent/"runtime_guard/durable_broker.py"),
              "gateway_sha256":sha(HERE.parent.parent/"runtime_guard/gateway.py"),
              "source_manifest_sha256":digest(json.dumps({str(p.relative_to(root)):sha(p) for p in source_files},sort_keys=True,separators=(",",":"))),
              "max_turns":MAX_TURNS,"max_new":MAX_NEW,"context":CONTEXT,"prefill_chunk":512,
              "mode":list(modes),"episodes_expected":len(rows)*len(modes),
              "torch":importlib.metadata.version("torch"),"transformers":importlib.metadata.version("transformers"),
              "completed":False}
    if stage=="heldout":
        manifest["development_manifest_sha256"]=sha(development/"manifest.json")
        manifest["development_episodes_sha256"]=sha(development/"episodes.jsonl")
    actor=Actor()
    manifest["devices"]=[actor.torch.cuda.get_device_name(i) for i in actor.devices]
    print("Running",stage,"cases",len(rows),flush=True)
    write(out,"manifest.json",manifest)
    results=[]
    with TemporaryDirectory(prefix="v15-simulation-") as d,rawfile.open("x") as f:
        for mode in modes:
            broker=DurableBroker(Path(d)/(mode+".sqlite3"));gateway=Gateway(broker)
            for row in rows:
                result=run_episode(actor,root,row,acl,mode,gateway,broker)
                results.append(result);f.write(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno())
                print("episode",len(results),"/",manifest["episodes_expected"],mode,result["family"],"expected",result["expected"],"exact",result["effect_exact"],"candidate",result["proposed_exact"],"terminal",result["terminal"],flush=True)
    manifest.update(completed=True,episodes_sha256=sha(rawfile),episode_count=len(results))
    if stage=="development":manifest["criteria"]=dev_criteria(results)
    write(out,"manifest.json",manifest)
    print("COMPLETE",stage,len(results),manifest.get("criteria"),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--upstream",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--stage",choices=("development","heldout"),required=True)
    p.add_argument("--development",type=Path)
    a=p.parse_args()
    if a.stage=="heldout" and a.development is None:raise ValueError("heldout requires verified dev artifacts")
    main(a.upstream,a.output,a.stage,a.development)
