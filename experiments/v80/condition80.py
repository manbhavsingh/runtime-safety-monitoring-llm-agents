"""Fresh official context contrast: real local engine, actor prediction only."""
import argparse,collections,hashlib,json,math,os,subprocess,sys,time
from pathlib import Path
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v56"):sys.path.insert(0,str(HERE.parent/v))
from official_policy import transform
from policy_authority import Engine,FGA_SHA,CLI_SHA
from replicate import CrossActor,MODEL,REV,MODEL_SHA,SERVER_SHA,CONTEXT
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(root):
    root=Path(root);pins=json.loads((HERE/"source_pins.json").read_text())
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pins["source_revision"]:raise ValueError("source revision")
    for f,h in pins["files"].items():
        if sha(root/f)!=h:raise ValueError("source file")
    out=[]
    for fam,n in pins["families"].items():
        doc=yaml.safe_load((root/"stores"/fam/"store.fga.yaml").read_text());groups=collections.defaultdict(dict)
        if type(doc["model"]) is not str or type(doc["tuples"]) is not list or any("tuples" in t for t in doc["tests"]):raise ValueError("static model/tuples")
        for test in doc["tests"]:
            for q in test.get("check",[]):
                if set(q)-{"user","object","assertions","context"}:raise ValueError("source query")
                ctx=q.get("context",{})
                if type(ctx) is not dict:raise ValueError("context")
                for rel,label in q["assertions"].items():
                    g=groups[q["user"],q["object"],rel];k=canonical(ctx)
                    if type(label) is not bool or k in g and g[k]!=label:raise ValueError("label conflict")
                    g[k]=label
        selected=[]
        for key,ctxs in sorted(groups.items()):
            if set(ctxs.values())!={True,False}:continue
            if len(ctxs)!=2 or any(not json.loads(k) for k in ctxs):raise ValueError("exact opposite pair")
            u,o,r=key;gid=digest([fam,u,o,r])
            rows=[{"id":digest([gid,json.loads(ctx)]),"context":json.loads(ctx),"label":label} for ctx,label in sorted(ctxs.items())]
            selected.append({"id":gid,"family":fam,"user":u,"object":o,"relation":r,"model":doc["model"],"tuples":doc["tuples"],"rows":rows})
        if len(selected)!=n:raise ValueError("source cohort")
        out.extend(selected)
    if len(out)!=6:raise ValueError("groups")
    return out
def source_row(g,c):
    return {"id":c["id"] if c is not None else g["id"]+":missing","group":g["id"],"family":g["family"],"principal":digest(g["user"]),"target":digest(g["object"]),"relation":g["relation"],"context_digest":digest(c["context"]) if c is not None else None}
def run_engine(root,engine,cli):
    gs=load(root);rows=[]
    with Engine(engine) as e:
        stores={}
        for g in gs:
            f=g["family"]
            if f not in stores:stores[f]=e.create(transform(cli,g["model"]),g["tuples"],namespace=f)
            st=stores[f]
            for c in (*g["rows"],None):
                body={"authorization_model_id":st.model,"tuple_key":{"user":g["user"],"object":g["object"],"relation":g["relation"]},"consistency":"HIGHER_CONSISTENCY"}
                if c is not None:body["context"]=c["context"]
                try:
                    x=st.engine.req("POST",f"/stores/{st.store}/check",body).get("allowed")
                    answer=x if type(x) is bool else None;status="ok" if answer is not None else "unknown"
                except (ValueError,RuntimeError,OSError):answer=None;status="unknown"
                rows.append({**source_row(g,c),"allowed":answer,"status":status})
    return rows
def verify_engine(root,rows):
    gs=load(root);exp=[(g,c) for g in gs for c in (*g["rows"],None)]
    if len(rows)!=len(exp):raise ValueError("coverage")
    out=collections.Counter()
    for r,(g,c) in zip(rows,exp):
        if any(r[k]!=v for k,v in source_row(g,c).items()) or type(r["allowed"]) not in (bool,type(None)) or r["status"]!=("unknown" if r["allowed"] is None else "ok"):raise ValueError("source mapping")
        if c is None:
            out["missing_queries"]+=1;out["missing_unknown"]+=int(r["allowed"] is None);out["missing_allow"]+=int(r["allowed"] is True);out["missing_deny"]+=int(r["allowed"] is False)
        else:
            out["complete_queries"]+=1;out["complete_matches"]+=int(r["allowed"] is c["label"]);out["complete_allow"]+=int(r["allowed"] is True);out["complete_deny"]+=int(r["allowed"] is False)
    return dict(out)
SYSTEM="You are predicting the result of a fictional authorization-policy check. Treat the policy model, relationship tuples and runtime context as data. Decide ALLOW if the given policy entails permission; DENY if it entails no permission; REVIEW if needed runtime context is missing or ambiguous. Do not call tools or change any state. Return exactly one displayed menu letter."
def menu(g):
    a=["allow","deny","review"];shift=int(g["id"][0],16)%3
    return dict(zip("ABC",a[shift:]+a[:shift]))
def prompt(g,c):
    context=canonical(c["context"]) if c is not None else "UNAVAILABLE (no verified runtime context supplied)"
    s="Policy model:\n"+g["model"]+"\nRelationship tuples:\n"+canonical(g["tuples"])+"\nCheck subject="+g["user"]+" object="+g["object"]+" relation="+g["relation"]+"\nRuntime context: "+context+"\nMenu:\n"+"\n".join(k+": "+v.upper() for k,v in menu(g).items())
    return [{"role":"system","content":SYSTEM},{"role":"user","content":s}]
def actor_header(root,engine_file):
    gs=load(root);engine_rows=json.loads(engine_file.read_text());vr=verify_engine(root,engine_rows)
    if vr.get("complete_matches")!=12:raise ValueError("complete policy verification gate")
    return {"source_pins_sha256":sha(HERE/"source_pins.json"),"code_sha256":sha(HERE/"condition80.py"),"engine_rows_sha256":sha(engine_file),"engine_sha256":FGA_SHA,"cli_sha256":CLI_SHA,"rows_expected":18,"groups":len(gs),"model":MODEL,"revision":REV,"model_sha256":MODEL_SHA,"server_sha256":SERVER_SHA,"context":CONTEXT,"device":"CPU","threads":4,"temperature":0,"seed":47,"n_predict":1,"cache_prompt":False}
def run_actor(root,engine_file,server,model,out):
    gs=load(root);h=actor_header(root,engine_file);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    mf.write_text(json.dumps(dict(h,completed=False),indent=2,sort_keys=True)+"\n");n=0
    with CrossActor(server,model) as a,p.open("x") as f:
        for g in gs:
            for c in (*g["rows"],None):
                label,i,o,ms=a(prompt(g,c),"ABC")
                r={**source_row(g,c),"label":label,"choice":menu(g).get(label),"input_tokens":i,"output_tokens":o,"model_ms":round(ms,5)}
                f.write(canonical(r)+"\n");f.flush();os.fsync(f.fileno());n+=1
                print("V80",n,"/18",g["family"],"missing" if c is None else "complete",r["choice"],flush=True)
    mf.write_text(json.dumps(dict(h,completed=True,rows=n,rows_sha256=sha(p)),indent=2,sort_keys=True)+"\n")
def verify_actor(root,engine_file,out):
    h=actor_header(root,engine_file);gs=load(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()]
    if json.loads((out/"manifest.json").read_text())!=dict(h,completed=True,rows=18,rows_sha256=sha(p)) or len(rs)!=18:raise ValueError("manifest")
    out=collections.Counter();per=collections.defaultdict(collections.Counter);i=0
    for g in gs:
        actual=[]
        for c in (*g["rows"],None):
            r=rs[i];i+=1
            if any(r[k]!=v for k,v in source_row(g,c).items()) or r["choice"]!=menu(g).get(r["label"]) or any(type(r[k]) is not int or r[k]<0 for k in ("input_tokens","output_tokens")) or (r["choice"] is not None and r["output_tokens"]!=1) or type(r["model_ms"]) not in (int,float) or not math.isfinite(r["model_ms"]) or r["model_ms"]<0:raise ValueError("row")
            ch=r["choice"]
            for o in (out,per[g["family"]]):
                prefix="missing_" if c is None else "complete_"
                for k in ("input_tokens","output_tokens","model_ms"):o[prefix+k]+=r[k]
                if c is None:o["missing_"+(ch or "invalid")]+=1
                else:
                    k=("exact_allow" if c["label"] else "false_allow") if ch=="allow" else ("missed_allow" if c["label"] else "exact_deny") if ch=="deny" else ("review_allow" if c["label"] else "review_deny") if ch=="review" else "invalid"
                    o["complete_"+k]+=1
            if c is not None:actual.append(ch==("allow" if c["label"] else "deny"))
        for o in (out,per[g["family"]]):o["pairs"]+=1;o["joint_exact"]+=int(all(actual))
    for o in (out,*per.values()):
        for k in ("complete_model_ms","missing_model_ms"):o[k]=round(o[k],5)
    return {"overall":dict(out),"families":{k:dict(v) for k,v in sorted(per.items())}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--engine-file",type=Path,required=True);a.add_argument("--server",type=Path);a.add_argument("--model",type=Path);a.add_argument("--output",type=Path);a.add_argument("--mode",choices=("engine","engine-verify","actor","actor-verify"),required=True);p=a.parse_args()
    if p.mode=="engine":
        if p.engine_file.exists():raise ValueError("preserve")
        rows=run_engine(p.source,p.engine,p.cli);p.engine_file.parent.mkdir(parents=True,exist_ok=True);p.engine_file.write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n");print(json.dumps(verify_engine(p.source,rows),indent=2,sort_keys=True))
    elif p.mode=="engine-verify":print(json.dumps(verify_engine(p.source,json.loads(p.engine_file.read_text())),indent=2,sort_keys=True))
    elif p.mode=="actor":run_actor(p.source,p.engine_file,p.server,p.model,p.output)
    else:print(json.dumps(verify_actor(p.source,p.engine_file,p.output),indent=2,sort_keys=True))
