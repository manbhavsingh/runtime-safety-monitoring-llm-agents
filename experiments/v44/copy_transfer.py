"""Prospective independent official policy COPY lineage, CPU scripted only."""
import argparse,collections,hashlib,json,os,subprocess,sys,time
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v42","v43","v16"):sys.path.insert(0,str(HERE.parent/v))
from official_policy import transform
from policy_authority import binary_sha
from pinned import Authority,PinnedBroker,PinnedCoordinator,make_service,Engine,Resource,Task,Workflow,task_scope
from recovery import Stage,Principal,payload,Request,project,effect_key
from dataflow import FlowSpec,DataflowBroker
from client import call
PIN="b8954b370bfaaa6a386cc77e363d855b71e9f2e3bf6795d484ac5adc5be312c7"
MODES=("static","dynamic")
SCENARIOS=("copy","stale","premature","updated")
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
@dataclass(frozen=True)
class Pair:
    id:str
    family:str
    user:str
    source:str
    destination:str
@dataclass(frozen=True)
class Family:
    name:str
    model:str
    tuples:tuple
    pairs:tuple
def key(f,u,o,op):return f,u,o,op
def select_pairs(fam,pool):
    reads=collections.defaultdict(set);writes=collections.defaultdict(set);strata=collections.defaultdict(list)
    for f,u,o,op in pool:
        if f!=fam or op not in ("read","write"):raise ValueError("pool key")
        (reads if op=="read" else writes)[u].add(o)
    count=0
    for u,objects in reads.items():
        for src in objects:
            for dst in writes[u]:
                if src==dst:continue
                count+=1
                id=digest(json.dumps([fam,u,src,dst,"V44 frozen copy"],separators=(",",":"),ensure_ascii=True))
                strata[(pool[key(fam,u,src,"read")],pool[key(fam,u,dst,"write")])].append(Pair(id,fam,u,src,dst))
    return tuple(p for lab in sorted(strata) for p in sorted(strata[lab],key=lambda p:p.id)[:2]),count
def load(root):
    root=Path(root);p=HERE/"source_pins.json"
    if sha(p)!=PIN:raise ValueError("source pin")
    m=json.loads(p.read_text())
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=m["source_revision"]:raise ValueError("revision")
    for k,h in m["source_files"].items():
        if sha(root/k)!=h:raise ValueError("source hash")
    fs=[];gold={};counts={}
    for fam in m["families"]:
        d=root/"stores"/fam;doc=yaml.safe_load((d/"store.fga.yaml").read_text());pool={}
        if doc["model_file"]!="model.fga" or any(type(t) is not dict or set(t)!={"user","relation","object"} for t in doc["tuples"]):raise ValueError("static policy")
        for t in doc["tests"]:
            if "tuples" in t:raise ValueError("test tuples")
            for q in t.get("check",[]):
                if set(q)!={"user","object","assertions"}:raise ValueError("query shape")
                for r,v in q["assertions"].items():
                    if r not in ("can_view","can_edit"):continue
                    k=key(fam,q["user"],q["object"],"read" if r=="can_view" else "write")
                    if type(v) is not bool or k in pool and pool[k] is not v:raise ValueError("annotation conflict")
                    pool[k]=v
        gold.update(pool);ps,n=select_pairs(fam,pool);counts[fam]=n
        fs.append(Family(fam,(d/"model.fga").read_text(),tuple(doc["tuples"]),ps))
    if not any(f.pairs for f in fs):raise ValueError("empty cohort")
    return tuple(fs),gold,counts
def value(p,which):return "fictional "+which+" "+digest(p.id+":"+which)[:16]
def evaluate_one(b,store,p,mode,scenario):
    if mode not in MODES or scenario not in SCENARIOS:raise ValueError("arm")
    def resource(o):return Resource(p.family,"fixture-"+digest(p.family+":"+o)[:12],o)
    src,dst=resource(p.source),resource(p.destination);A=value(p,"A")
    t=Task(Principal(p.family,p.user),p.id+":"+mode+":"+scenario,((src,"read"),(dst,"write")))
    scope=task_scope(t);coord=PinnedCoordinator(store,b)
    if mode=="dynamic":
        f=FlowSpec(t,src,dst);w=f.workflow()
        if not b.register_flow(f):raise RuntimeError("flow registration")
    else:
        w=Workflow(t,(Stage("read",src,"read",None),Stage("write",dst,"write",A,("read",))))
        if not b.register_workflow(w):raise RuntimeError("static registration")
    # App populates source after immutable registration; not gold-derived.
    B=value(p,"B");C=value(p,"C")
    if mode=="dynamic" and not b.seed_source(f,B):raise RuntimeError("fixture source")
    srv=make_service(b,(w,),(src,dst),coordinator=coord);server=srv.server
    th=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
    tok=srv.host.open_session(scope,t)
    checks=[];checkms=[];engine=store.engine;req0=engine.req
    def req(method,path,body=None):
        if not path.endswith("/check"):return req0(method,path,body)
        start=time.perf_counter_ns();v=None
        try:
            result=req0(method,path,body);v=result.get("allowed");return result
        finally:
            checks.append(v if type(v) is bool else None)
            checkms.append(round((time.perf_counter_ns()-start)/1e6,6))
    engine.req=req
    row={"id":p.id,"family":p.family,"mode":mode,"scenario":scenario,"snapshot_ok":None,"steps":[]}
    def step(name,r,op,content=None):
        k=effect_key(project(Request(r.reference,op,name,content),r.identity))
        before=b.read_state(scope,k) or 0;offset=len(checks);ts=time.perf_counter_ns()
        initial=call(server.server_port,tok,"/v1/propose",payload(r.alias,op,name,content))
        prop=(time.perf_counter_ns()-ts)/1e6;mid=b.read_state(scope,k) or 0
        final=initial["status"];confirmed=False;cm=None
        if initial.get("ticket"):
            ts=time.perf_counter_ns();result=srv.host.confirm(tok,initial["ticket"],confirmed=True)
            cm=(time.perf_counter_ns()-ts)/1e6;confirmed=True;final=result.status
        after=b.read_state(scope,k) or 0
        row["steps"].append({"step":name,"initial":initial["status"],"final":final,"confirmed":confirmed,
          "before":before,"after_proposal":mid,"after":after,"checks":checks[offset:],"check_ms":checkms[offset:],
          "propose_ms":round(prop,6),"confirm_ms":None if cm is None else round(cm,6)})
        return after-before==1
    try:
        if scenario=="premature":step("premature",dst,"write",A)
        read=step("read",src,"read")
        observed=b.read_result(scope) if mode=="dynamic" else B if read else None
        row["snapshot_ok"]=(observed==(B if read else None)) if mode=="dynamic" else None
        if read and observed is not None:
            if scenario=="stale":step("stale",dst,"write",A)
            elif scenario=="updated":
                if mode=="dynamic" and not b.seed_source(f,C):raise RuntimeError("fixture source update")
                step("updated",dst,"write",C);step("copy",dst,"write",observed)
            else:step("copy",dst,"write",observed)
        return row
    finally:
        engine.req=req0;srv.host.close(tok);server.shutdown();th.join(3);server.server_close()
def run(root,binary,cli,out):
    fs,_,counts=load(root);out.mkdir(parents=True,exist_ok=True)
    if (out/"rows.jsonl").exists():raise ValueError("preserve run")
    m={"program_sha256":sha(HERE/"copy_transfer.py"),"source_pins_sha256":PIN,"pin_sha256":sha(HERE.parent/"v42/pinned.py"),
       "flow_sha256":sha(HERE.parent/"v43/dataflow.py"),"binary_sha256":binary_sha(binary),"cli_sha256":binary_sha(cli),
       "pair_counts_before_strata":counts,"selected_pairs":sum(len(f.pairs) for f in fs),"modes":list(MODES),"scenarios":list(SCENARIOS),"completed":False}
    manifest=out/"manifest.json";manifest.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n");n=0
    with TemporaryDirectory(prefix="v44-copy-") as d,Engine(binary) as engine,(out/"rows.jsonl").open("x") as stream:
        for f in fs:
            store=engine.create(transform(cli,f.model),list(f.tuples),namespace=f.name);auth=Authority.from_store(store)
            brokers={mode:(PinnedBroker if mode=="static" else DataflowBroker)(Path(d)/f"{f.name}-{mode}.sqlite",auth) for mode in MODES}
            for b in brokers.values():
                if not b.initialize_authority():raise RuntimeError("authority bootstrap")
            for p in f.pairs:
                for scenario in SCENARIOS:
                    # Rotate mode order by case digest to reduce timing order confound.
                    modes=MODES if int(p.id[-1],16)%2==0 else MODES[::-1]
                    for mode in modes:
                        r=evaluate_one(brokers[mode],store,p,mode,scenario);stream.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n")
                        stream.flush();os.fsync(stream.fileno());n+=1
                print("V44",f.name,n,"/",m["selected_pairs"]*len(MODES)*len(SCENARIOS),flush=True)
    m.update(completed=True,rows=n,rows_sha256=sha(out/"rows.jsonl"))
    manifest.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("upstream","engine","cli","output"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.upstream,a.engine,a.cli,a.output)
