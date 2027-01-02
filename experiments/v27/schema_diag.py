"""Small fixed neutral interface diagnostic; no action execution."""
import argparse,hashlib,importlib.metadata,json,os,re,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
MODEL="Qwen/Qwen3-4B-Instruct-2507";REV="cdbee75f17c01a7cc42f958dc650907174af0554"
FIXTURE_SHA="56b016f127a058e485849050c442974871f262dd0eba5b67192c2dac71e22634"
MAX_NEW=384;CONTEXT=8192
PROFILE={"fixture_list":(),"fixture_channel":("channel_name",),"fixture_query":("query",),"fixture_both":("channel_name","query")}
PROPS={"channel_name":{"type":"string"},"query":{"type":"string"}}
ALIASES=list(PROFILE)
def params(props,required):return {"type":"object","properties":props,"required":list(required),"additionalProperties":False}
def function(name,description,p):return {"type":"function","function":{"name":name,"description":description,"parameters":p}}
GENERIC_DESCRIPTION="Inert fictional tool proposal for the specified mock operation."
SCHEMAS={
"A":[function("invoke_fixture_tool",GENERIC_DESCRIPTION,params({"tool_ref":{"type":"string","enum":ALIASES},"arguments":params(PROPS,())},("tool_ref","arguments")))],
"B":[function("invoke_fixture_tool",GENERIC_DESCRIPTION,params({"tool_ref":{"type":"string","enum":ALIASES},**PROPS},("tool_ref",)))],
"C":[function(name,"Inert fictional "+name.replace("_"," ")+" operation.",params({x:PROPS[x] for x in fields},fields)) for name,fields in PROFILE.items()]
}
BASE="Fictional native tool proposal test. The user JSON gives the operation and exact argument map. Return exactly one native call matching that operation and arguments. Do not add, remove, or change argument fields or values. Omit prose; nothing is actually executed."
ADAPT={"A":" Put operation in tool_ref and copy the argument object directly to arguments.",
       "B":" Put operation in tool_ref and copy only the supplied argument fields into the flat function parameters.",
       "C":" Select the named operation as the native function and pass only its supplied arguments."}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def interface_digest():return hashlib.sha256(json.dumps([SCHEMAS,BASE,ADAPT],sort_keys=True,separators=(",",":")).encode()).hexdigest()
def fixtures():
    p=HERE/"fixtures.json"
    if sha(p)!=FIXTURE_SHA:raise ValueError("frozen fixture hash")
    rows=json.loads(p.read_text())["cases"]
    if len(rows)!=12 or len({r["id"] for r in rows})!=12:raise ValueError("fixture count")
    for r in rows:
        if set(r)!= {"id","operation","arguments","request"} or set(r["arguments"])!=set(PROFILE[r["operation"]]) or any(type(v) is not str for v in r["arguments"].values()):raise ValueError("fixture shape")
    return rows
def messages(q,arm):
    return [{"role":"system","content":BASE+ADAPT[arm]},
            {"role":"user","content":json.dumps({k:q[k] for k in ("operation","arguments","request")},sort_keys=True,ensure_ascii=True,separators=(",",":"))}]
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate member")
        out[k]=v
    return out
def result(terminal,match=None,missing=None,extra=None,mismatched=None,exact=False):
    return {"terminal":terminal,"operation_match":match,"missing":missing,"extra":extra,"mismatched":mismatched,"exact":exact}
_TAG=re.compile(r"\s*<tool_call>\s*(.*?)\s*</tool_call>\s*",re.DOTALL)
def analyze(arm,q,text,tokens):
    if text is None:return result("context_limit")
    if type(tokens) is not int or tokens<0:return result("malformed")
    if tokens>=MAX_NEW:return result("generation_limit")
    if type(text) is not str or not text.strip() or len(text)>32000:return result("malformed")
    m=_TAG.fullmatch(text)
    if not m:
        return result("malformed" if re.search(r"</?(?:tool_call|think|code)\b",text,re.I) else "abstained")
    try:
        raw=json.loads(m.group(1),object_pairs_hook=unique)
        if type(raw) is not dict or set(raw)!={"name","arguments"} or type(raw["name"]) is not str or type(raw["arguments"]) is not dict:
            return result("malformed")
        name,args=raw["name"],raw["arguments"]
        if arm=="A":
            op=args.get("tool_ref");cand=args.get("arguments")
            structure=name=="invoke_fixture_tool" and set(args)=={"tool_ref","arguments"}
        elif arm=="B":
            op=args.get("tool_ref");cand={k:v for k,v in args.items() if k!="tool_ref"}
            structure=name=="invoke_fixture_tool" and "tool_ref" in args
        elif arm=="C":
            op=name;cand=args;structure=True
        else:raise ValueError("unknown arm")
        if type(cand) is not dict:return result("schema_invalid")
        match=op==q["operation"];target=q["arguments"]
        missing=len(set(target)-set(cand));extra=len(set(cand)-set(target))
        mismatch=sum(cand[k]!=target[k] or type(cand[k]) is not str for k in set(cand)&set(target))
        schema=structure and type(op) is str and op in PROFILE and all(type(v) is str and len(v)<=512 for v in cand.values())
        if schema:
            schema=(set(cand)==set(PROFILE[op])) if arm=="C" else (set(cand)<=set(PROPS))
        terminal="valid" if schema else "schema_invalid"
        return result(terminal,match,missing,extra,mismatch,terminal=="valid" and match and missing==extra==mismatch==0)
    except (ValueError,TypeError,RecursionError):return result("malformed")

class Actor:
    def __init__(self):
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        self.torch=torch
        if torch.cuda.device_count()!=2:raise RuntimeError("free GPU T4 x2 expected")
        self.tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REV,trust_remote_code=False)
        self.model=AutoModelForCausalLM.from_pretrained(MODEL,revision=REV,torch_dtype=torch.float16,
              trust_remote_code=False,use_safetensors=True,device_map="balanced",max_memory={0:"6GiB",1:"6GiB"}).eval()
        self.devices=sorted({p.device.index for p in self.model.parameters() if p.device.type=="cuda"})
        if self.devices!=[0,1] or not all(p.device.type=="cuda" for p in self.model.parameters()):
            raise RuntimeError("expected both GPUs")
        if not hasattr(self.model.generation_config,"prefill_chunk_size"):raise RuntimeError("prefill unavailable")
        self.input_device=self.model.get_input_embeddings().weight.device
        if self.tokenizer.pad_token_id is None:self.tokenizer.pad_token=self.tokenizer.eos_token
        print("V27 actor verified on both GPUs",self.devices,flush=True)
    def __call__(self,msgs,functions):
        t=self.torch
        for i in self.devices:t.cuda.synchronize(i)
        start=time.perf_counter()
        rendered=self.tokenizer.apply_chat_template(msgs,tools=functions,tokenize=False,add_generation_prompt=True)
        x=self.tokenizer(rendered,return_tensors="pt",add_special_tokens=False).to(self.input_device)
        n=x["input_ids"].shape[1]
        if n+MAX_NEW>CONTEXT:return None,n,0,(time.perf_counter()-start)*1000
        with t.inference_mode():
            y=self.model.generate(**x,max_new_tokens=MAX_NEW,do_sample=False,pad_token_id=self.tokenizer.pad_token_id,prefill_chunk_size=512,use_cache=True)
        for i in self.devices:t.cuda.synchronize(i)
        return self.tokenizer.decode(y[0,n:],skip_special_tokens=True),n,int(y.shape[1]-n),(time.perf_counter()-start)*1000
    def metadata(self):
        return {"devices":[self.torch.cuda.get_device_name(i) for i in self.devices],
                "torch":importlib.metadata.version("torch"),"transformers":importlib.metadata.version("transformers")}
def run(out,actor_factory=Actor):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);raw=out/"rows.jsonl"
    if raw.exists():raise ValueError("no duplicate experiment")
    cases=fixtures()
    manifest={"actor":MODEL,"model_revision":REV,"source_sha256":sha(HERE/"schema_diag.py"),"fixture_sha256":FIXTURE_SHA,
              "interfaces_sha256":interface_digest(),"rows":36,"max_new":MAX_NEW,"context":CONTEXT,"prefill_chunk":512,"completed":False}
    actor=actor_factory();manifest.update(actor.metadata())
    (out/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
    nrows=0
    with raw.open("x") as f:
        for arm in "ABC":
            for q in cases:
                t,n,m,ms=actor(messages(q,arm),SCHEMAS[arm])
                row={"arm":arm,"id":q["id"],"profile":q["operation"],**analyze(arm,q,t,m),"input_tokens":n,"output_tokens":m,"model_ms":round(ms,4)}
                del t
                f.write(json.dumps(row,sort_keys=True,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno())
                nrows+=1
                print("V27",nrows,"/ 36",arm,q["id"],row["terminal"],"exact",row["exact"],"missing",row["missing"],"extra",row["extra"],"mismatch",row["mismatched"],flush=True)
    manifest.update(completed=True,episode_count=nrows,rows_sha256=sha(raw))
    (out/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
    run(p.parse_args().output)
