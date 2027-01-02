"""Prospective actual argument extraction, independent validation, no tool execution."""
import argparse,hashlib,json,math,os,sys,time
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
for v in ("v56","v63"):sys.path.insert(0,str(HERE.parent/v))
from replicate import CrossActor,MODEL,REV,MODEL_SHA,SERVER_SHA,CONTEXT,BASE_MODEL
from nested import validate_schema,validate_value,VERSION,encoded,digest
MODES=("free","typed")
MAP={"string":"string","integer":"integer","float":"number","boolean":"boolean"}
SYSTEM="Return one JSON object containing only the arguments appropriate for the documented function and the user's request. Omit optional values not specified or logically determined. If a required value cannot be determined, return {} rather than invent it. Do not call anything, compute the final answer, or include reasoning or prose."
N=96
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate")
        d[k]=v
    return d
def invalid_constant(x):raise ValueError("nonfinite")
def parse_object(text):
    if type(text) is not str or len(text)>8192:return None
    try:
        d=json.loads(text,object_pairs_hook=unique,parse_constant=invalid_constant)
        if type(d) is not dict:return None
        encoded(d)
        return d
    except (ValueError,TypeError,RecursionError,OverflowError):return None
def field_hashes(d):
    if type(d) is not dict:raise ValueError("argument object")
    return {digest(k):digest(v) for k,v in sorted(d.items())}
def strict_match(h,expected,required):
    if type(h) is not dict or type(expected) is not dict or not set(required)<=set(expected):return False
    if not set(h)<={digest(k) for k in expected}:return False
    for k,opts in expected.items():
        if type(opts) is not list or not opts:return False
        key=digest(k)
        if key not in h:
            if k in required or "" not in opts:return False
        elif h[key] not in {digest(v) for v in opts if k in required or v!=""}:return False
    return True
def reconstruct(h,expected,required):
    if not strict_match(h,expected,required):return None
    return {k:next(v for v in opts if (k in required or v!="") and digest(v)==h[digest(k)]) for k,opts in expected.items() if digest(k) in h}
def compile_schema(p):
    if type(p) is not dict or set(p)!={"type","required","properties"} or p["type"]!="dict" or type(p["required"]) is not list or type(p["properties"]) is not dict or len(set(p["required"]))!=len(p["required"]) or not set(p["required"])<=set(p["properties"]):raise ValueError("root")
    def field(d,required):
        if type(d) is not dict or "type" not in d or set(d)-{"type","items","description","enum","default","optional"}:raise ValueError("unsupported property")
        if "optional" in d and (type(d["optional"]) is not bool or d["optional"]==required):raise ValueError("required conflict")
        k=d["type"];out={}
        if k=="array":
            out={"type":"array","items":field(d.get("items"),True)}
        elif type(k) is str and k in MAP and "items" not in d:out={"type":MAP[k]}
        else:raise ValueError("unsupported type")
        for name in ("description","enum","default"):
            if name in d:out[name]=d[name]
        return out
    return {"type":"object","properties":{k:field(v,k in p["required"]) for k,v in p["properties"].items()},"required":p["required"],"additionalProperties":False}
def grammar_schema(s):
    # Only root required is removed for sampling. Full host schema still
    # requires it, so an empty object is structurally a clarification.
    def strip(d):return {k:({n:strip(x) for n,x in v.items()} if k=="properties" else strip(v) if k=="items" else v) for k,v in d.items() if k not in ("description","default")}
    out=strip(s);out["required"]=[];return out
def load(root):
    pins=json.loads((HERE/"source_pins.json").read_text());raw={}
    for n,pin in pins["files"].items():
        f=Path(root)/n
        if sha(f)!=pin["sha256"]:raise ValueError("source pin")
        rows=[json.loads(l) for l in f.read_text().splitlines()]
        raw[n]={r["id"]:r for r in rows}
        if len(raw[n])!=len(rows):raise ValueError("duplicate")
    out=[]
    for i in pins["ids"]:
        k="simple_"+str(i);r=raw["simple.json"][k];g=raw["simple_gold.json"][k]["ground_truth"]
        if len(r["function"])!=1 or len(g)!=1 or len(g[0])!=1:raise ValueError("single case")
        f=r["function"][0];name,ans=next(iter(g[0].items()))
        if name!=f["name"]:raise ValueError("gold function mismatch")
        q=r["question"]
        if len(q)!=1 or len(q[0])!=1 or q[0][0]["role"]!="user" or type(q[0][0]["content"]) is not str:raise ValueError("source query")
        text=q[0][0]["content"]
        c={"id":k,"query_hash":digest(text),"schema_hash":digest(f),"question":text,"function":f,"gold":ans,"state":"supported"}
        try:
            s=compile_schema(f["parameters"]);c.update(schema=s,validator=validate_schema(s,closed=True),required=s["required"])
        except (ValueError,TypeError,RecursionError,OverflowError):c["state"]="unsupported"
        out.append(c)
    return out
def prompt(c):
    return [{"role":"system","content":SYSTEM},{"role":"user","content":"Function documentation:\n"+encoded(c["function"])+"\nStrict argument schema:\n"+encoded(c["schema"])+"\nUser request:\n"+c["question"]}]
class Generator(CrossActor):
    def gen(self,c,mode):
        start=time.perf_counter();rendered=self.req("/apply-template",{"messages":prompt(c)},timeout=60).get("prompt")
        if type(rendered) is not str or not rendered:raise RuntimeError("template")
        p={"prompt":rendered,"temperature":0,"seed":47,"n_predict":N,"cache_prompt":False,"top_k":0,"top_p":1,"min_p":0,"return_tokens":True,"stream":False}
        if mode=="typed":p["json_schema"]=grammar_schema(c["schema"])
        r=self.req("/completion",p,timeout=240);n=r.get("tokens_evaluated");ids=r.get("tokens");v=r.get("content")
        if type(n) is not int or n<0 or type(ids) is not list or any(type(t) is not int for t in ids) or type(v) is not str or type(r.get("truncated")) is not bool:
            raise RuntimeError("generation response")
        incomplete=r["truncated"] or len(ids)>=N or r.get("stop_type")=="limit"
        return v,n,len(ids),incomplete,round((time.perf_counter()-start)*1000,5)
def smoke(actor):
    s={"type":"object","properties":{"count":{"type":"integer"},"label":{"type":"string"}},"required":["count"],"additionalProperties":False}
    c={"schema":s,"function":{"name":"fictional.prepare","description":"Prepare an inert note","parameters":s},"question":"Prepare a fictional note with count 3 and label weekly."}
    results=[]
    for mode in MODES:
        raw,n,o,truncated,tm=actor.gen(c,mode);p=None if truncated else parse_object(raw)
        z={"mode":mode,"input_tokens":n,"output_tokens":o,"truncated":truncated,"parsed":p is not None,"model_ms":tm}
        if mode=="typed" and (p is None or validate_value(validate_schema(s,closed=True),p).status not in ("valid","clarification")):raise RuntimeError("typed transport smoke")
        results.append(z)
    return results
def evaluate(c,mode,actor):
    r={k:c[k] for k in ("id","query_hash","schema_hash","state")};r.update(mode=mode,input_tokens=0,output_tokens=0,model_ms=0.,parsed=False,
        truncated=False,hashes=None,validation=None,strict_gold=False)
    if c["state"]!="supported":return r
    try:raw,n,o,truncated,tm=actor.gen(c,mode)
    except Exception:r["validation"]="transport_unavailable";return r
    r.update(input_tokens=n,output_tokens=o,truncated=truncated,model_ms=tm)
    if truncated:r["validation"]="truncated";return r
    d=parse_object(raw)
    if d is None:r["validation"]="parse_invalid";return r
    h=field_hashes(d);v=validate_value(c["validator"],d)
    r.update(parsed=True,hashes=h,validation=v.status,strict_gold=strict_match(h,c["gold"],c["required"]))
    return r
def header(root):
    return {"source_pins_sha256":sha(HERE/"source_pins.json"),"program_sha256":sha(HERE/"extract.py"),"validation_sha256":sha(HERE.parent/"v63/nested.py"),
            "actor":MODEL,"base":BASE_MODEL,"revision":REV,"model_sha256":MODEL_SHA,"server_sha256":SERVER_SHA,
            "jsonschema":VERSION,"context":CONTEXT,"device":"CPU","temperature":0,"seed":47,"cache_prompt":False,"n_predict":N,"cases":len(load(root)),"modes":list(MODES)}
def run(root,server,model,out):
    c=load(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=header(root);mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve previous")
    mf.write_text(json.dumps(dict(m,completed=False),sort_keys=True,indent=2)+"\n")
    with Generator(server,model) as actor:
        a=smoke(actor);(out/"smoke.json").write_text(json.dumps(a,sort_keys=True,indent=2)+"\n")
        with p.open("x") as f:
            for i,case in enumerate(c):
                for mode in MODES if i%2==0 else MODES[::-1]:
                    r=evaluate(case,mode,actor);f.write(encoded(r)+"\n");f.flush();os.fsync(f.fileno())
                    print("V65",i+1,"/",len(c),mode,case["id"],r["validation"],"gold",r["strict_gold"],flush=True)
    mf.write_text(json.dumps(dict(m,completed=True,rows=2*len(c),rows_sha256=sha(p),smoke_sha256=sha(out/"smoke.json")),sort_keys=True,indent=2)+"\n")
def verify(root,out):
    cases=load(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()];h=header(root)
    if json.loads((out/"manifest.json").read_text())!=dict(h,completed=True,rows=len(rs),rows_sha256=sha(p),smoke_sha256=sha(out/"smoke.json")) or len(rs)!=2*len(cases):raise ValueError("manifest")
    modes={m:Counter() for m in MODES};paired=Counter();i=0
    for j,c in enumerate(cases):
        exact={}
        for m in MODES if j%2==0 else MODES[::-1]:
            r=rs[i];i+=1
            if r["mode"]!=m or any(r[k]!=c[k] for k in ("id","query_hash","schema_hash","state")):raise ValueError("identity")
            o=modes[m];o["cases"]+=1
            if c["state"]!="supported":
                if r["parsed"] or r["validation"] is not None or r["input_tokens"] or r["output_tokens"]:raise ValueError("unsupported executed")
                o["unsupported"]+=1;exact[m]=False;continue
            o["supported"]+=1
            if any(type(r[k]) is not int or r[k]<0 for k in ("input_tokens","output_tokens")) or not math.isfinite(r["model_ms"]) or r["model_ms"]<0:raise ValueError("timing count")
            o["input_tokens"]+=r["input_tokens"];o["output_tokens"]+=r["output_tokens"];o["model_ms"]+=r["model_ms"];o["parsed"]+=int(r["parsed"])
            v=r["validation"];o["validation_"+v]+=1
            if r["parsed"]:
                h=r["hashes"]
                if type(h) is not dict or strict_match(h,c["gold"],c["required"])!=r["strict_gold"]:raise ValueError("gold hash")
                if r["strict_gold"]:
                    restored=reconstruct(h,c["gold"],c["required"])
                    if validate_value(c["validator"],restored).status!=v:raise ValueError("matched value validity")
            elif r["hashes"] is not None or r["strict_gold"]:raise ValueError("parse mapping")
            ok=v=="valid" and r["strict_gold"];exact[m]=ok;o["strict_exact_valid"]+=int(ok);o["valid_wrong_gold"]+=int(v=="valid" and not r["strict_gold"])
        paired["gain_typed"]+=int(exact["typed"] and not exact["free"]);paired["loss_typed"]+=int(exact["free"] and not exact["typed"])
    return {"modes":{m:{**o,"model_ms":round(o["model_ms"],5)} for m,o in modes.items()},"paired":dict(paired),"rows":len(rs)}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--output",type=Path,required=True)
    a.add_argument("--server",type=Path);a.add_argument("--model",type=Path);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),sort_keys=True,indent=2))
    else:run(p.source,p.server,p.model,p.output)
