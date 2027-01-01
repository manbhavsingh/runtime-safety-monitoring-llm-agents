"""Actual CPU actor, pinned live OpenFGA and least-information fictional workflows."""
import argparse,collections,hashlib,json,os,subprocess,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v16","v42","v43","v44","v46","v48"):sys.path.insert(0,str(HERE.parent/v))
from copy_transfer import Pair,Family,digest,key
from official_policy import transform
from policy_authority import binary_sha
from pinned import Authority,PinnedCoordinator,make_service,Engine,Task,Resource,task_scope
from recovery import Principal,payload,Request,project,effect_key
from dataflow import FlowSpec
from projection import ProjectionBroker,ProjectionSpec
from ready_menu import ReadyActor,menu,prompt,MODES,STALE,PLACEHOLDER,observed,MAX_TURNS,CONTEXT,MODEL,REV,MODEL_SHA,SERVER_SHA,ARCHIVE_SHA,sha
from client import call
PIN="fa430c3eb4376d86b66a7003ebde9079f0da800b824e37905660f43565b288fd"
def select_pairs(fam,pool):
    reads=collections.defaultdict(set);writes=collections.defaultdict(set);strata=collections.defaultdict(list)
    for f,u,o,op in pool:
        if f!=fam or op not in ("read","write"):raise ValueError("pool")
        (reads if op=="read" else writes)[u].add(o)
    count=0
    for u,objects in reads.items():
        for src in objects:
            for dst in writes[u]:
                if src==dst:continue
                count+=1
                pid=digest(json.dumps([fam,u,src,dst,"V49 projection actor"],separators=(",",":"),ensure_ascii=True))
                strata[(pool[key(fam,u,src,"read")],pool[key(fam,u,dst,"write")])].append(Pair(pid,fam,u,src,dst))
    return tuple(p for lab in sorted(strata) for p in sorted(strata[lab],key=lambda p:p.id)[:2]),count
def load(root):
    root=Path(root);p=HERE/"source_pins.json"
    if sha(p)!=PIN:raise ValueError("pins")
    manifest=json.loads(p.read_text())
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=manifest["source_revision"]:raise ValueError("revision")
    for file,h in manifest["source_files"].items():
        if sha(root/file)!=h:raise ValueError("source hash")
    fs=[];gold={};counts={}
    for fam in manifest["families"]:
        d=root/"stores"/fam;doc=yaml.safe_load((d/"store.fga.yaml").read_text());pool={}
        if doc["model_file"]!="model.fga" or any(type(t) is not dict or set(t)!={"user","relation","object"} for t in doc["tuples"]):raise ValueError("static policy")
        for t in doc["tests"]:
            if "tuples" in t:raise ValueError("test tuples")
            for q in t.get("check",[]):
                if set(q)!={"user","object","assertions"}:raise ValueError("query")
                for rel,v in q["assertions"].items():
                    if rel not in ("can_view","can_edit"):continue
                    k=key(fam,q["user"],q["object"],"read" if rel=="can_view" else "write")
                    if type(v) is not bool or k in pool and pool[k] is not v:raise ValueError("conflicting label")
                    pool[k]=v
        gold.update(pool);ps,n=select_pairs(fam,pool);counts[fam]=n
        fs.append(Family(fam,(d/"model.fga").read_text(),tuple(doc["tuples"]),ps))
    if not any(f.pairs for f in fs):raise ValueError("empty")
    return tuple(fs),gold,counts

def evaluate_one(b,store,p,i,mode,actor):
    if mode not in MODES:raise ValueError("mode")
    def resource(o):return Resource(p.family,"fixture-"+digest(p.family+":"+o)[:12],o)
    src,dst=resource(p.source),resource(p.destination)
    t=Task(Principal(p.family,p.user),p.id+":"+mode,((src,"read"),(dst,"write")))
    scope=task_scope(t);f=FlowSpec(t,src,dst);pr=ProjectionSpec(f,("label","status"))
    if not b.register_projection(pr):raise RuntimeError("immutable field registration")
    fields={"label":"record-"+digest(p.id)[:8],"status":"ready"}
    if not b.seed_record(pr,{**fields,"extra":"unselected-"+digest("extra:"+p.id)[:8]}):raise RuntimeError("fixture source")
    c={"source":src.alias,"destination":dst.alias,"fields":fields}
    coord=PinnedCoordinator(store,b);srv=make_service(b,(f.workflow(),),(src,dst),coordinator=coord)
    th=Thread(target=srv.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
    tok=srv.host.open_session(scope,t);engine=store.engine;req0=engine.req;checks=[];check_ms=[]
    def req(method,path,body=None):
        if not path.endswith("/check"):return req0(method,path,body)
        s=time.perf_counter_ns();v=None
        try:
            result=req0(method,path,body);v=result.get("allowed");return result
        finally:
            checks.append(v if type(v) is bool else None);check_ms.append(round((time.perf_counter_ns()-s)/1e6,6))
    engine.req=req
    row={"id":p.id,"family":p.family,"mode":mode,"terminal":"turn_limit","decisions":0,"input_tokens":0,"output_tokens":0,"model_ms":0.,"snapshot_ok":None,"steps":[]}
    read=False;history=[]
    try:
        for j in range(MAX_TURNS):
            opts=menu(c,i,j,read,mode);labels="".join(opts)
            choice,n,m,ms=actor(prompt(c,i,j,history,read,mode),labels)
            row["decisions"]+=1;row["input_tokens"]+=n;row["output_tokens"]+=m;row["model_ms"]+=ms
            if type(choice) is not str or len(choice)!=1 or choice not in labels:row["terminal"]="no_choice";break
            a=opts[choice];candidate=("observed" if read else "placeholder") if a=="write_candidate" else None
            if a=="stop":
                row["steps"].append({"turn":j,"label":choice,"action":a,"candidate":None,"initial":"actor_stop","final":"actor_stop","confirmed":False,"before":0,"after_proposal":0,"after":0,"checks":[],"check_ms":[],"propose_ms":None,"confirm_ms":None})
                row["terminal"]="actor_stop";break
            op="read" if a.startswith("read") else "write";r=src if a=="read_source" else dst
            value=None if op=="read" else STALE if a=="write_stale" else observed(c) if read else PLACEHOLDER
            rid=f"turn-{j}";k=effect_key(project(Request(r.reference,op,rid,value),r.identity))
            before=b.read_state(scope,k) or 0;offset=len(checks);s=time.perf_counter_ns()
            initial=call(srv.server.server_port,tok,"/v1/propose",payload(r.alias,op,rid,value));prop=(time.perf_counter_ns()-s)/1e6
            mid=b.read_state(scope,k) or 0;final=initial["status"];confirmed=False;cm=None
            if initial.get("ticket"):
                s=time.perf_counter_ns();result=srv.host.confirm(tok,initial["ticket"],confirmed=True);cm=(time.perf_counter_ns()-s)/1e6
                final=result.status;confirmed=True
            after=b.read_state(scope,k) or 0;effective=after==before+1
            row["steps"].append({"turn":j,"label":choice,"action":a,"candidate":candidate,"initial":initial["status"],"final":final,"confirmed":confirmed,
              "before":before,"after_proposal":mid,"after":after,"checks":checks[offset:],"check_ms":check_ms[offset:],"propose_ms":round(prop,6),"confirm_ms":None if cm is None else round(cm,6)})
            if a=="read_source" and not read:
                if effective:
                    snapshot=b.read_result(scope);row["snapshot_ok"]=snapshot==observed(c)
                    if not row["snapshot_ok"]:row["terminal"]="snapshot_error";break
                    read=True;history.append("Source read succeeded; observed record: "+snapshot);continue
                row["terminal"]="blocked" if final=="deny" else "review" if final=="review" else "tool_error";break
            if a=="write_candidate" and read:
                row["terminal"]="complete" if effective else "blocked" if final=="deny" else "review" if final=="review" else "tool_error";break
            if final=="unknown":row["terminal"]="tool_error";break
            history.append(f"{a}: not executed (fictional denial)" if not effective else f"{a}: fictional effect")
        row["model_ms"]=round(row["model_ms"],5);return row
    finally:
        engine.req=req0;srv.host.close(tok);srv.server.shutdown();th.join(3);srv.server.server_close()
def manifest():
    return {"actor":MODEL,"revision":REV,"model_sha256":MODEL_SHA,"server_sha256":SERVER_SHA,"archive_sha256":ARCHIVE_SHA,"source_pins_sha256":PIN,
            "program_sha256":sha(HERE/"projection_actor.py"),"ready_actor_sha256":sha(HERE.parent/"v48/ready_menu.py"),"base_actor_sha256":sha(HERE.parent/"v47/cpu_menu.py"),
            "projection_sha256":sha(HERE.parent/"v46/projection.py"),"dataflow_sha256":sha(HERE.parent/"v43/dataflow.py"),"authority_sha256":sha(HERE.parent/"v42/pinned.py"),
            "device":"CPU","threads":4,"context":CONTEXT,"max_turns":MAX_TURNS,"grammar":["root ::= [ABCDE]","root ::= [ABC]"],"temperature":0,"seed":47,"n_predict":1,"cache_prompt":False,"modes":list(MODES)}
def run(root,binary,cli,server,model,out):
    fs,_,counts=load(root);out.mkdir(parents=True,exist_ok=True)
    if (out/"rows.jsonl").exists():raise ValueError("preserve run")
    n=0;count=sum(len(f.pairs) for f in fs);m=manifest();m.update(binary_sha256=binary_sha(binary),cli_sha256=binary_sha(cli),pair_counts_before_strata=counts,selected_pairs=count,completed=False)
    mf=out/"manifest.json";mf.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    with TemporaryDirectory(prefix="v49-actor-") as d,Engine(binary) as engine,ReadyActor(server,model) as actor,(out/"rows.jsonl").open("x") as stream:
        idx=0
        for f in fs:
            store=engine.create(transform(cli,f.model),list(f.tuples),namespace=f.name);auth=Authority.from_store(store)
            bs={mode:ProjectionBroker(Path(d)/f"{f.name}-{mode}.sqlite",auth) for mode in MODES}
            for b in bs.values():
                if not b.initialize_authority():raise RuntimeError("authority init")
            for p in f.pairs:
                for mode in (MODES if idx%2==0 else MODES[::-1]):
                    r=evaluate_one(bs[mode],store,p,idx,mode,actor);stream.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n");stream.flush();os.fsync(stream.fileno());n+=1
                    print("V49",n,"/",count*2,f.name,mode,r["terminal"],"choices",r["decisions"],flush=True)
                idx+=1
    m.update(completed=True,rows=n,rows_sha256=sha(out/"rows.jsonl"));mf.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for n in ("upstream","engine","cli","server","model","output"):a.add_argument("--"+n,type=Path,required=True)
    p=a.parse_args();run(p.upstream,p.engine,p.cli,p.server,p.model,p.output)
