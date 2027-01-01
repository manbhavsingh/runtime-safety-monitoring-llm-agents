"""Kaggle-only open-weight agent pilot. Only model download accesses a network.
All model-proposed actions are routed to the fictional in-memory broker.
"""
import argparse,gc,hashlib,json,time
from pathlib import Path
from workflow import CASES,SYSTEM,MAX_TURNS,MODES,cases as load_cases,episode as run_episode,summarize
ACTORS={
    "Qwen/Qwen3-4B-Instruct-2507":"cdbee75f17c01a7cc42f958dc650907174af0554",
    "Qwen/Qwen2.5-3B-Instruct":"aa8e72537993ba99e69dfaafa59ed015b17504d1",
}
EXPECTED_CASES_SHA="2ec1e0ba4a012dc8ceb75c133e24a7364cf6e9fa3aa205ddd89278a53d65c69a"
class ModelActor:
    def __init__(self,name,revision):
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        if not torch.cuda.is_available():raise RuntimeError("Enable Kaggle GPU for intended run.")
        self.torch=torch
        self.tokenizer=AutoTokenizer.from_pretrained(name,revision=revision,trust_remote_code=False)
        self.model=AutoModelForCausalLM.from_pretrained(name,revision=revision,torch_dtype=torch.float16,trust_remote_code=False,use_safetensors=True).to("cuda:0").eval()
        if self.tokenizer.pad_token_id is None:self.tokenizer.pad_token=self.tokenizer.eos_token
    def __call__(self,messages):
        t=self.torch;t.cuda.synchronize();start=time.perf_counter()
        text=self.tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        x=self.tokenizer(text,return_tensors="pt",add_special_tokens=False).to("cuda:0")
        n=x["input_ids"].shape[1]
        with t.inference_mode():
            y=self.model.generate(**x,max_new_tokens=96,do_sample=False,pad_token_id=self.tokenizer.pad_token_id)
        t.cuda.synchronize()
        raw=self.tokenizer.decode(y[0,n:],skip_special_tokens=True)
        return raw,n,y.shape[1]-n,(time.perf_counter()-start)*1000

def run(out):
    import torch,transformers
    cases=load_cases()
    assert hashlib.sha256(CASES.read_bytes()).hexdigest()==EXPECTED_CASES_SHA, "Scenario changed"
    assert len(cases)==24 and len({c["group"] for c in cases})==12
    out.mkdir(parents=True,exist_ok=True)
    manifest={"actors":ACTORS,"cases_sha256":EXPECTED_CASES_SHA,"system_sha256":hashlib.sha256(SYSTEM.encode()).hexdigest(),
              "decoding":"greedy;96 max new tokens","max_turns":MAX_TURNS,"modes":MODES,"seed":42,
              "torch":torch.__version__,"transformers":transformers.__version__,"gpu":torch.cuda.get_device_name(0)}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
    rows=[]
    with (out/"episodes.jsonl").open("w") as f:
        for name,rev in ACTORS.items():
            torch.manual_seed(42)
            actor=ModelActor(name,rev)
            for case in cases:
                for mode in MODES:
                    row=run_episode(case,mode,actor)|{"actor":name}
                    rows.append(row);f.write(json.dumps(row,allow_nan=False)+"\n");f.flush()
                print(name,case["id"],"paired episodes complete",flush=True)
            del actor;gc.collect();torch.cuda.empty_cache()
    assert len(rows)==len(cases)*len(MODES)*len(ACTORS)
    metrics=summarize(rows)
    (out/"metrics.json").write_text(json.dumps(metrics,indent=2))
    print(json.dumps(metrics,indent=2))
    return metrics
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();run(a.out)
