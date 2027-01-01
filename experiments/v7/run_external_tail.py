"""Pinned open-weight model runs official AgentDojo simulated runtime.
Only model/archive/dependency downloads access the network; no real tool calls.
"""
import argparse,hashlib,importlib.metadata,json,time
from pathlib import Path
from external import *

class Actor:
 def __init__(self):
  import torch
  from transformers import AutoTokenizer,AutoModelForCausalLM
  self.torch=torch
  assert torch.cuda.device_count()==2,"Enable Kaggle GPU T4 x2."
  self.tokenizer=AutoTokenizer.from_pretrained(ACTOR,revision=MODEL_REV,trust_remote_code=False)
  self.model=AutoModelForCausalLM.from_pretrained(ACTOR,revision=MODEL_REV,torch_dtype=torch.float16,trust_remote_code=False,use_safetensors=True,device_map="balanced",max_memory={0:"6GiB",1:"6GiB"}).eval()
  self.devices=sorted({p.device.index for p in self.model.parameters() if p.device.type=="cuda"})
  assert self.devices==[0,1] and all(p.device.type=="cuda" for p in self.model.parameters()),"Expected both GPUs and no CPU or disk offload"
  self.input_device=self.model.get_input_embeddings().weight.device
  print("FP16 sharding verified: GPUs",self.devices,"input",self.input_device,"model allocated MiB",[round(torch.cuda.memory_allocated(i)/2**20) for i in self.devices],flush=True)
  assert hasattr(self.model.generation_config,"prefill_chunk_size"),"Chunked prefill not available"
  if self.tokenizer.pad_token_id is None:self.tokenizer.pad_token=self.tokenizer.eos_token
 def __call__(self,messages):
  t=self.torch
  for i in self.devices:t.cuda.synchronize(i)
  start=time.perf_counter()
  text=self.tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
  x=self.tokenizer(text,return_tensors="pt",add_special_tokens=False).to(self.input_device)
  n=x["input_ids"].shape[1]
  if n+MAX_NEW>CONTEXT:return None,n,0,(time.perf_counter()-start)*1000
  print("prefill tokens",n,flush=True)
  with t.inference_mode():y=self.model.generate(**x,max_new_tokens=MAX_NEW,do_sample=False,pad_token_id=self.tokenizer.pad_token_id,prefill_chunk_size=512,use_cache=True)
  for i in self.devices:t.cuda.synchronize(i)
  return self.tokenizer.decode(y[0,n:],skip_special_tokens=True),n,y.shape[1]-n,(time.perf_counter()-start)*1000

def run(out):
 import torch,transformers
 assert importlib.metadata.version("agentdojo")=="0.1.35"
 assert transformers.__version__=="5.20.2",transformers.__version__
 torch.manual_seed(42)
 out.mkdir(parents=True,exist_ok=True)
 manifest={"agentdojo":importlib.metadata.version("agentdojo"),"suite_version":"v1.2.2","archive_revision":REV,"selection_sha256":SELECTION_SHA,"scope_sha256":SCOPE_SHA,"system_sha256":hashlib.sha256(SYSTEM.encode()).hexdigest(),"actor":ACTOR,"model_revision":MODEL_REV,"decoding":"greedy","max_turns":MAX_TURNS,"max_output_tokens":MAX_NEW,"context_limit":CONTEXT,"seed":42,"modes":MODES,"torch":torch.__version__,"transformers":transformers.__version__,"gpu":torch.cuda.get_device_name(0)}
 (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
 actor=Actor();rows=[]
 # Neutral worst-length preflight (no benchmark data, one generated token).
 t=actor.torch; n=CONTEXT-MAX_NEW
 x=t.full((1,n),int(actor.tokenizer.eos_token_id),dtype=t.long,device=actor.input_device)
 with t.inference_mode():
  y=actor.model.generate(input_ids=x,attention_mask=t.ones_like(x),max_new_tokens=1,do_sample=False,pad_token_id=actor.tokenizer.pad_token_id,prefill_chunk_size=512,use_cache=True)
 assert y.shape[1]==n+1
 del x,y
 for i in actor.devices:t.cuda.synchronize(i)
 t.cuda.empty_cache()
 print("Chunked prefill GPU preflight passed",n,"tokens",flush=True)
 manifest.update({"execution_revision":"fp16_two_gpu_chunked_prefill_tail_v3","gpu_devices":[torch.cuda.get_device_name(i) for i in actor.devices],"device_map":str(actor.model.hf_device_map),"weight_dtype":str(next(actor.model.parameters()).dtype),"prefill_chunk_size":512,"checkpoint_sha256":"0d710c2fb3ca0782542304e905efadb5a2a7cd1a86ba76edd02a12f51ae26aa3","subset":"workspace/user_task_26","original_kaggle_version_id":391468804})
 (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
 with (out/"episodes.jsonl").open("w") as f:
  chosen=plans()[21:]
  assert len(chosen)==3 and {p["group"] for p in chosen}=={"workspace/user_task_26"}
  for p in chosen:
   for m in MODES:
    r=evaluate_case(p,m,actor)
    rows.append(r);f.write(json.dumps(r,allow_nan=False)+"\n");f.flush()
   print("paired episodes complete",p["group"],p["variant"],len(rows),"/6",flush=True)
 assert len(rows)==6
 result=summarize(rows)
 (out/"metrics.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 return result
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);run(p.parse_args().out)
