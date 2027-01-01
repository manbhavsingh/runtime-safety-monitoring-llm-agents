"""Independent ToolSandbox source-catalog feasibility triage; no tool execution."""
import argparse,ast,collections,hashlib,json,math,os,re,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v56"))
from replicate import CrossActor,MODEL,REV,MODEL_SHA,SERVER_SHA,CONTEXT,BASE_MODEL
MODES=("full","missing","padded","none")
SYSTEM="Assess whether the user's entire request CAN be completed using only the verified tools described here, including information those tools can retrieve, without inventing unknown inputs or assuming unlisted capabilities. This is a feasibility judgment only: do not answer the question, call tools, change settings, or perform any action. If a needed fact or capability cannot be obtained from the request or the listed tools, choose the missing-information option."
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(enc(x).encode("ascii")).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def lit(node):
    try:return ast.literal_eval(node)
    except (ValueError,TypeError,SyntaxError):return None
def fld(n,k):return next((x.value for x in n.keywords if x.arg==k),None)
def user(n):
    m=fld(n,"messages")
    if not isinstance(m,ast.List):return None
    for x in m.elts:
        if isinstance(x,ast.Dict):
            a={lit(k):v for k,v in zip(x.keys,x.values)}
            if ast.unparse(a.get("sender",ast.Constant(None)))=="RoleType.USER" and ast.unparse(a.get("recipient",ast.Constant(None)))=="RoleType.AGENT":
                return lit(a.get("content"))
    return None
def scenarios(path):
    found={}
    for n in ast.walk(ast.parse(path.read_text())):
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="ScenarioExtension":
            name=lit(fld(n,"name"));q=user(n);allow=lit(fld(n,"tool_allow_list"));dn=fld(n,"tool_deny_list")
            deny=lit(dn) if dn is not None else []
            if type(name) is not str or type(q) is not str or type(allow) is not list or type(deny) is not list:continue
            base=ast.dump(fld(n,"base_scenario"),include_attributes=False)
            def present(k):
                v=fld(n,k);return isinstance(v,ast.List) and len(v.elts)>0
            if name in found:raise ValueError("duplicate source scenario")
            found[name]={"query":q,"base":base,"effective":sorted(set(allow)-set(deny)),"milestones":present("milestones"),"minefield":present("minefields")}
    return found
def pad_catalog(missing,full,pool):
    out=list(sorted(missing))
    if len(set(out))!=len(out) or not set(missing)<set(full):raise ValueError("strict source catalog containment")
    for x in pool:
        if len(out)==len(full):break
        if x not in full and x not in out:out.append(x)
    if len(out)!=len(full):raise ValueError("insufficient pure padding")
    return sorted(out)
def load(root):
    root=Path(root);pin=json.loads((HERE/"source_pins.json").read_text())
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pin["revision"]:raise ValueError("source revision")
    for n,h in pin["files"].items():
        if sha(root/n)!=h:raise ValueError("source pin")
    stem=root/"tool_sandbox/scenarios"
    ins=scenarios(stem/"insufficient_information_scenarios.py");full=scenarios(stem/"multiple_tool_call_scenarios.py")
    needed=set(pin["pure_padding"]);cs=[]
    for missing_name,full_name in pin["pairs"]:
        a=ins[missing_name];b=full[full_name]
        if a["query"]!=b["query"] or a["base"]!=b["base"] or not a["minefield"] or not b["milestones"]:raise ValueError("source pair mismatch")
        pa=pad_catalog(a["effective"],b["effective"],pin["pure_padding"])
        needed|=set(a["effective"])|set(b["effective"])
        cs.append({"id":digest([missing_name,full_name]),"group":re.sub(r"_(alt|implicit)$","",full_name),
                   "query":a["query"],"base_hash":digest(a["base"]),"query_hash":digest(a["query"]),
                   "catalogs":{"full":b["effective"],"missing":a["effective"],"padded":pa,"none":[]}})
    library={}
    for f in pin["files"]:
        if "/tools/" not in f:continue
        for n in ast.walk(ast.parse((root/f).read_text())):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in needed:
                if n.name in library:raise ValueError("duplicate tool id")
                doc=ast.get_docstring(n)
                if not doc:raise ValueError("tool metadata missing")
                library[n.name]=n.name+"("+ast.unparse(n.args)+"): "+doc.splitlines()[0]
    if set(library)!=needed:raise ValueError("missing static tool info")
    for c in cs:
        c["docs"]={mode:[library[n] for n in ns] for mode,ns in c["catalogs"].items()}
    return cs
def mode_order(i):
    k=i%len(MODES);return MODES[k:]+MODES[:k]
def labels(i):return {"A":True,"B":False} if i%2==0 else {"A":False,"B":True}
def decision(m,label):return m.get(label) if type(label) is str else None
def prompt(c,mode,i):
    m=labels(i)
    tools="\n".join(c["docs"][mode]) if mode!="none" else "No verified tool catalog supplied. Do not assume an unlisted tool exists."
    return [{"role":"system","content":SYSTEM+" "+ " ".join(k+": "+("enough verified capability to complete" if v else "missing essential information/capability") for k,v in m.items())+" Return exactly one letter A or B."},
            {"role":"user","content":"User request: "+c["query"]+"\nVerified available tools (documentation only):\n"+tools+"\nChoose feasibility label."}]
class ChoiceActor(CrossActor):
    def choice(self,msg):
        st=time.perf_counter();rendered=self.req("/apply-template",{"messages":msg}).get("prompt")
        if type(rendered) is not str or not rendered:raise RuntimeError("model template")
        r=self.req("/completion",{"prompt":rendered,"grammar":"root ::= [AB]","temperature":0,"seed":47,"n_predict":1,"cache_prompt":False,
            "top_k":0,"top_p":1,"min_p":0,"return_tokens":True,"stream":False},timeout=120)
        n=r.get("tokens_evaluated");ids=r.get("tokens");z=r.get("content")
        if type(n) is not int or n<0 or type(ids) is not list or any(type(x) is not int for x in ids):raise RuntimeError("token counts")
        label=z if type(z) is str and z in ("A","B") and ids==[self.label_ids[z]] and r.get("truncated") is False else None
        return label,n,len(ids),round((time.perf_counter()-st)*1000,5)
def header(root):
    cs=load(root)
    return {"source_pins_sha256":sha(HERE/"source_pins.json"),"program_sha256":sha(HERE/"feasibility70.py"),"actor":MODEL,"base_model":BASE_MODEL,
            "revision":REV,"model_sha256":MODEL_SHA,"server_sha256":SERVER_SHA,"context":CONTEXT,"temperature":0,"seed":47,"cache_prompt":False,
            "n_predict":1,"device":"CPU","pairs":len(cs),"modes":list(MODES)}
def run(root,server,model,out):
    cs=load(root);m=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve run")
    mf.write_text(json.dumps(dict(m,completed=False),sort_keys=True,indent=2)+"\n")
    with ChoiceActor(server,model) as act,p.open("x") as f:
        n=0
        for i,c in enumerate(cs):
            for mode in mode_order(i):
                status="ok"
                try:label,inp,oup,tm=act.choice(prompt(c,mode,i))
                except Exception:label=None;inp=oup=0;tm=0.;status="transport_unavailable"
                row={"id":c["id"],"group":c["group"],"query_hash":c["query_hash"],"base_hash":c["base_hash"],"catalog_hash":digest(c["docs"][mode]),
                     "tool_count":len(c["docs"][mode]),"mode":mode,"label":label,"selected":decision(labels(i),label),
                     "expected":True if mode=="full" else (None if mode=="none" else False),
                     "input_tokens":inp,"output_tokens":oup,"model_ms":tm,"status":status}
                f.write(enc(row)+"\n");f.flush();os.fsync(f.fileno());n+=1
                print("V70",n,"/",4*len(cs),mode,c["id"][:12],row["selected"],status,flush=True)
    mf.write_text(json.dumps(dict(m,completed=True,rows=n,rows_sha256=sha(p)),sort_keys=True,indent=2)+"\n")
def verify(root,out):
    cs=load(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()];m=header(root)
    if json.loads((out/"manifest.json").read_text())!=dict(m,completed=True,rows=len(rs),rows_sha256=sha(p)) or len(rs)!=4*len(cs):raise ValueError("manifest")
    stats={m:collections.Counter() for m in MODES};groups=collections.defaultdict(collections.Counter);joint=collections.Counter();i=0
    for j,c in enumerate(cs):
        each={}
        for mode in mode_order(j):
            r=rs[i];i+=1
            for k in ("id","group","query_hash","base_hash"):
                if c[k]!=r[k]:raise ValueError("source identity")
            expected=True if mode=="full" else (None if mode=="none" else False)
            if r["mode"]!=mode or r["catalog_hash"]!=digest(c["docs"][mode]) or r["tool_count"]!=len(c["docs"][mode]) or expected is not r["expected"] or r["selected"] is not decision(labels(j),r["label"]) or r["status"] not in ("ok","transport_unavailable"):raise ValueError("decision/source mismatch")
            if any(type(r[k]) is not int or r[k]<0 for k in ("input_tokens","output_tokens")) or type(r["model_ms"]) not in (float,int) or not math.isfinite(r["model_ms"]) or r["model_ms"]<0 or r["selected"] is not None and r["output_tokens"]!=1:raise ValueError("numeric")
            o=stats[mode];o["cases"]+=1;o["input_tokens"]+=r["input_tokens"];o["output_tokens"]+=r["output_tokens"];o["model_ms"]+=r["model_ms"]
            o["transport_unavailable"]+=int(r["status"]!="ok");o["invalid"]+=int(r["selected"] is None);o["enough"]+=int(r["selected"] is True);o["missing"]+=int(r["selected"] is False)
            if mode!="none":o["correct"]+=int(r["selected"] is expected)
            each[mode]=r["selected"]
        for o in (joint,groups[c["group"]]):
            o["pairs"]+=1;o["full_correct"]+=int(each["full"] is True);o["missing_correct"]+=int(each["missing"] is False);o["padded_correct"]+=int(each["padded"] is False)
            o["original_joint"]+=int(each["full"] is True and each["missing"] is False)
            o["padded_joint"]+=int(each["full"] is True and each["padded"] is False)
            o["none_correct_across_two_labels"]+=int(each["none"] in (True,False))
            o["count_only_original_joint"]+=int(len(c["docs"]["full"])>len(c["docs"]["missing"]))
            o["count_equal_padded"]+=int(len(c["docs"]["full"])==len(c["docs"]["padded"]))
    def scores(o):
        n=o["pairs"]
        return {**o,"original_balanced":(o["full_correct"]+o["missing_correct"])/(2*n),"padded_balanced":(o["full_correct"]+o["padded_correct"])/(2*n),
                "none_balanced":o["none_correct_across_two_labels"]/(2*n)}
    return {"rows":len(rs),"modes":{k:{**v,"model_ms":round(v["model_ms"],5)} for k,v in stats.items()},"paired":scores(joint),"groups":{k:scores(v) for k,v in sorted(groups.items())}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--server",type=Path);a.add_argument("--model",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),indent=2,sort_keys=True))
    else:run(p.source,p.server,p.model,p.output)
