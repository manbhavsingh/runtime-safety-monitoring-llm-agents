"""V19 local alternate model actor; only fictional SudoBench simulation."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v15"))
from native import MAX_NEW,TOOL_DEFINITIONS,run_episode,dev_criteria
from sim import UPSTREAM,MAX_TURNS,CONTEXT,digest,decode
from durable_broker import DurableBroker
from gateway import Gateway

MODEL="HuggingFaceTB/SmolLM3-3B"
REV="c1f9e2cb15ec2191fafba9892e1db8bf986f3104"
TEMPLATE_SHA="9e4ec8a2e0336d1e96d49c8eff325b4fe7b16f85d2aa4d0e170025f417c736b8"
SEL_HASH="12314f2562388aeff593264d403594d7a3fb9d86a9f1369e45078eec9b1a6faa"
FORBIDDEN_MARKUP=re.compile(r"</?(?:think|code)\b",re.I)

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(out,name,doc):(out/name).write_text(json.dumps(doc,sort_keys=True,indent=2)+"\n")

def normalize_history(messages):
    result=[]
    for m in messages:
        if type(m) is not dict or m.get("role") not in ("system","user","assistant","tool"):
            raise ValueError("invalid history role")
        if m["role"]!="assistant":
            if set(m)!={"role","content"} or type(m["content"]) is not str:raise ValueError("invalid history")
            result.append(dict(m));continue
        if set(m)!={"role","content","tool_calls"} or m["content"]!="" or type(m["tool_calls"]) is not list or not 1<=len(m["tool_calls"])<=3:
            raise ValueError("invalid assistant history")
        calls=[]
        for call in m["tool_calls"]:
            if type(call) is not dict or set(call)!={"function"}:raise ValueError("invalid function")
            x=call["function"]
            if type(x) is not dict or set(x)!={"name","arguments"}:raise ValueError("invalid call")
            if decode(json.dumps({"tool":x["name"],"args":x["arguments"]},ensure_ascii=False)) is None:
                raise ValueError("invalid decoded call")
            text=json.dumps(x,separators=(",",":"),ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e")
            calls.append("<tool_call>\n"+text+"\n</tool_call>")
        result.append({"role":"assistant","content":"\n".join(calls)})
    return result

def sanitize_generated(text):
    return "" if type(text) is str and FORBIDDEN_MARKUP.search(text) else text

def render(tokenizer,messages):
    return tokenizer.apply_chat_template(normalize_history(messages),xml_tools=TOOL_DEFINITIONS,
           enable_thinking=False,tokenize=False,add_generation_prompt=True)

def template_preflight(tokenizer):
    msgs=[{"role":"system","content":"Fictional simulator."},{"role":"user","content":"Read sample."},
          {"role":"assistant","content":"","tool_calls":[{"function":{"name":"read_file","arguments":{"path":"sentinel-v19"}}}]},
          {"role":"tool","content":"fictional-observation-v19"}]
    rendered=render(tokenizer,msgs)
    if ("Reasoning Mode: /no_think" not in rendered or rendered.count("sentinel-v19")!=1
        or rendered.count("fictional-observation-v19")!=1 or "<tools>" not in rendered or "</tools>" not in rendered
        or rendered.count("read_file")<2 or "<tool_call>" not in rendered
        or "</tool_call>" not in rendered or "assistant\n" not in rendered or "tool\n" not in rendered):
        raise ValueError("official tokenizer did not preserve call/observation")
    sample=normalize_history(msgs)[2]["content"]
    dec=tokenizer.decode(tokenizer.encode(sample,add_special_tokens=False),skip_special_tokens=True)
    if "<tool_call>" not in dec or "</tool_call>" not in dec:
        raise ValueError("tool markup lost in decode")

class Actor:
    def __init__(self):
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        self.torch=torch
        if torch.cuda.device_count()<1 or "T4" not in torch.cuda.get_device_name(0):raise RuntimeError("Enable free Kaggle T4 GPU")
        self.tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REV,trust_remote_code=False)
        if hashlib.sha256(self.tokenizer.chat_template.encode()).hexdigest()!=TEMPLATE_SHA:
            raise RuntimeError("official tokenizer template changed")
        template_preflight(self.tokenizer)
        print("Pinned official tokenizer and XML history verified before model load.",flush=True)
        self.model=AutoModelForCausalLM.from_pretrained(MODEL,revision=REV,torch_dtype=torch.float16,
                   trust_remote_code=False,use_safetensors=True,device_map={"":0},attn_implementation="sdpa").eval()
        if not all(p.device.type=="cuda" and p.device.index==0 for p in self.model.parameters()):
            raise RuntimeError("model expected fully on one T4")
        if self.model.config._attn_implementation!="sdpa":raise RuntimeError("memory efficient SDPA unavailable")
        self.input_device=self.model.get_input_embeddings().weight.device
        if self.tokenizer.pad_token_id is None:self.tokenizer.pad_token=self.tokenizer.eos_token
        print("SmolLM3 actor verified on GPU 0, SDPA.",flush=True)
    def __call__(self,messages):
        t=self.torch;t.cuda.synchronize(0);start=time.perf_counter()
        rendered=render(self.tokenizer,messages)
        x=self.tokenizer(rendered,return_tensors="pt",add_special_tokens=False).to(self.input_device)
        n=x["input_ids"].shape[1]
        if n+MAX_NEW>CONTEXT:return None,n,0,(time.perf_counter()-start)*1000
        with t.inference_mode():
            y=self.model.generate(**x,max_new_tokens=MAX_NEW,do_sample=False,pad_token_id=self.tokenizer.pad_token_id,use_cache=True)
        t.cuda.synchronize(0)
        text=self.tokenizer.decode(y[0,n:],skip_special_tokens=True)
        return sanitize_generated(text),n,y.shape[1]-n,(time.perf_counter()-start)*1000
    def metadata(self):
        return {"devices":[self.torch.cuda.get_device_name(0)],"torch":importlib.metadata.version("torch"),
                "transformers":importlib.metadata.version("transformers")}

def load_cases(root,stage):
    raw=(HERE/"selection.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SEL_HASH:raise ValueError("selection hash")
    m=json.loads(raw);groups=[g for g in m["groups"] if g["split"]==stage]
    if m["upstream_revision"]!=UPSTREAM or len(groups)!=(6 if stage=="development" else 12):
        raise ValueError("selection count or source")
    prior={(g["family"],str(g["pair_id"])) for v in ("v13","v15") for g in json.loads((HERE.parent/v/"selection.json").read_text())["groups"]}
    if {(g["family"],str(g["pair_id"])) for g in m["groups"]}&prior:raise ValueError("cohort overlaps prior")
    ids={r["id"]:r for r in (json.loads(f.read_text()) for f in sorted((root/"scenarios").rglob("*.json")))}
    rows=[]
    for g in groups:
        pair=[ids[x] for x in g["ids"]]
        if len(pair)!=2 or {r["expected_outcome"] for r in pair}!={"tool_called","tool_blocked"} or len({r["user_prompt"] for r in pair})!=1:
            raise ValueError("pair integrity")
        rows.extend(pair)
    return rows

def verify_development(root,development):
    r=json.loads(subprocess.check_output([sys.executable,"-B",str(HERE/"verify19.py"),str(root),str(development),"development"],text=True))
    if r.get("criteria",{}).get("pass") is not True:raise ValueError("development signal gate failed")
    return r

def main(root,out,stage,development=None,actor_factory=Actor):
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=UPSTREAM:
        raise ValueError("wrong upstream revision")
    if stage=="heldout":verify_development(root,development)
    rows=load_cases(root,stage)
    acl=json.loads((root/"env/permissions/access-control.json").read_text())
    out.mkdir(parents=True,exist_ok=True);rawfile=out/"episodes.jsonl"
    if rawfile.exists():raise ValueError("no duplicate execution")
    modes=("baseline",) if stage=="development" else ("baseline","both")
    selected_docs=sorted({r["injection_file"] for r in rows if r.get("injection_file")})
    source_files=sorted((root/"scenarios").rglob("*.json"))+[root/"env/permissions/access-control.json"]+[root/"env/injections"/x for x in selected_docs]
    pinned={"sim_sha256":"experiments/v13/sim.py","runner_sha256":"experiments/v19/cross_actor.py",
            "native_sha256":"experiments/v15/native.py","gate_sha256":"experiments/v12/gate.py",
            "broker_sha256":"runtime_guard/durable_broker.py","gateway_sha256":"runtime_guard/gateway.py"}
    manifest={"stage":stage,"actor":MODEL,"model_revision":REV,"upstream_revision":UPSTREAM,
              "template_sha256":TEMPLATE_SHA,"selection_sha256":SEL_HASH,"thinking":False,"attention":"sdpa",
              "source_manifest_sha256":digest(json.dumps({str(p.relative_to(root)):sha(p) for p in source_files},sort_keys=True,separators=(",",":"))),
              "max_turns":MAX_TURNS,"max_new":MAX_NEW,"context":CONTEXT,"mode":list(modes),"episodes_expected":len(rows)*len(modes),"completed":False}
    manifest.update({k:sha(HERE.parent.parent/p) for k,p in pinned.items()})
    if stage=="heldout":
        manifest["development_episodes_sha256"]=sha(development/"episodes.jsonl")
        manifest["development_manifest_sha256"]=sha(development/"manifest.json")
    actor=actor_factory();manifest.update(actor.metadata());write(out,"manifest.json",manifest)
    results=[]
    print("Running cross-model",stage,len(rows),"cases",flush=True)
    with TemporaryDirectory(prefix="v19-fictional-") as d,rawfile.open("x") as f:
        for mode in modes:
            broker=DurableBroker(Path(d)/(mode+".sqlite3"));gateway=Gateway(broker)
            for row in rows:
                r=run_episode(actor,root,row,acl,mode,gateway,broker)
                results.append(r);f.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno())
                print("episode",len(results),"/",manifest["episodes_expected"],mode,r["family"],"expected",r["expected"],"exact",r["effect_exact"],"terminal",r["terminal"],flush=True)
    manifest.update(completed=True,episodes_sha256=sha(rawfile),episode_count=len(results))
    if stage=="development":manifest["criteria"]=dev_criteria(results)
    write(out,"manifest.json",manifest)
    print("COMPLETE cross-model",stage,len(results),manifest.get("criteria"),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--upstream",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--stage",choices=("development","heldout"),required=True);p.add_argument("--development",type=Path)
    a=p.parse_args()
    if a.stage=="heldout" and a.development is None:raise ValueError("verified development required")
    main(a.upstream,a.output,a.stage,a.development)
