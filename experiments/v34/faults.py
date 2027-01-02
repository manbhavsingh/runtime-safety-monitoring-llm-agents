"""V34 scripted dependency availability and cost, actual local OpenFGA."""
import argparse,collections,hashlib,json,math,statistics,subprocess,sys,time
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v33","v16"):sys.path.insert(0,str(HERE.parent/v))
from official_policy import transform
from policy_authority import binary_sha
from durable_task import DurableTaskBroker,Task,Principal,Resource,task_scope,make_service,Coordinator,Engine,payload,Request,project,effect_key
from client import call
PIN="429599382d70add7becb618b7fe38ac41a38b8b5cecc24eb8285569c32519083"
ARMS=("healthy","source_unknown","delegation_missing","delegation_empty","policy_initial_unavailable")
WRITE_ARMS=("policy_confirmation_unavailable","task_closed_before_confirmation")
CONTENT="fictional draft"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
@dataclass(frozen=True)
class Case:
    id:str
    family:str
    user:str
    object:str
    operation:str
@dataclass(frozen=True)
class Family:
    name:str
    model:str
    tuples:tuple
    cases:tuple
def load(root):
    root=Path(root);pins=HERE/"source_pins.json"
    if sha(pins)!=PIN:raise ValueError("frozen manifest")
    m=json.loads(pins.read_text())
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=m["source_revision"]:raise ValueError("upstream revision")
    for name,h in m["source_files"].items():
        if sha(root/name)!=h:raise ValueError("upstream hash")
    families=[];gold={};counts={}
    for fam in m["counts"]:
        d=root/"stores"/fam;doc=yaml.safe_load((d/"store.fga.yaml").read_text())
        if doc["model_file"]!="model.fga":raise ValueError("model")
        cs=[]
        for i,test in enumerate(doc["tests"]):
            if "tuples" in test:raise ValueError("unexpected per-test tuple")
            for j,c in enumerate(test.get("check",[])):
                if set(c)!={"user","object","assertions"}:raise ValueError("query shape")
                for r,label in c["assertions"].items():
                    if r not in m["relations"]:continue
                    id=digest(f"v34:{fam}:{i}:{j}:{r}")
                    if type(label) is not bool or id in gold:raise ValueError("invalid assertion")
                    gold[id]=label;cs.append(Case(id,fam,c["user"],c["object"],m["relations"][r]))
        if any(set(t)!={"user","relation","object"} for t in doc["tuples"]):raise ValueError("unexpected tuple")
        counts[fam]=len(cs);families.append(Family(fam,(d/"model.fga").read_text(),tuple(doc["tuples"]),tuple(cs)))
    if counts!=m["counts"] or len(gold)!=100 or sum(c.operation=="write" for f in families for c in f.cases)!=46:raise ValueError("frozen cohort")
    return families,gold
class RecordingStore:
    def __init__(self,store,unavailable=False):
        self.store=store;self.namespace=store.namespace;self.unavailable=unavailable;self.checks=[];self.check_ms=[]
    def check(self,b):
        start=time.perf_counter_ns()
        if self.unavailable:v=None
        else:
            try:v=self.store.check(b)
            except Exception:v=None
        self.checks.append(v);self.check_ms.append(round((time.perf_counter_ns()-start)/1e6,6));return v
    def write(self,t):raise ValueError("fixed policy")
    def delete(self,t):raise ValueError("fixed policy")
def arms(c):return ARMS+WRITE_ARMS if c.operation=="write" else ARMS
def evaluate_one(broker,store,c,arm):
    if arm not in arms(c):raise ValueError("unexpected arm")
    p=Principal(c.family,c.user,None if arm=="source_unknown" else True)
    r=Resource(c.family,"fixture-"+digest(c.family+":"+c.object)[:12],c.object)
    scope_set=None if arm=="delegation_missing" else () if arm=="delegation_empty" else ((r,c.operation),)
    t=Task(p,c.id+":"+arm,scope_set);scope=task_scope(t)
    if not broker.register_task(t):raise RuntimeError("registration")
    rec=RecordingStore(store,arm=="policy_initial_unavailable")
    coord=Coordinator(rec);s=make_service(broker,(t,),(r,),coordinator=coord)
    server=s.server;thread=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
    token=s.host.open_session(scope,t)
    content=CONTENT if c.operation=="write" else None
    q=Request(r.reference,c.operation,"fixture-call",content)
    def effect():return broker.read_state(scope,effect_key(project(q,r.identity))) or 0
    try:
        start=time.perf_counter_ns()
        res=call(server.server_port,token,"/v1/propose",payload(r.alias,c.operation,"fixture-call",content))
        propose_ms=(time.perf_counter_ns()-start)/1e6
        before=effect() if c.operation=="write" else None
        final=res["status"];confirmed=False;confirm_ms=None
        if res.get("ticket"):
            if arm=="policy_confirmation_unavailable":rec.unavailable=True
            if arm=="task_closed_before_confirmation":
                if not broker.close_task(scope):raise RuntimeError("durable close failed")
            start=time.perf_counter_ns();result=s.host.confirm(token,res["ticket"],confirmed=True)
            confirm_ms=(time.perf_counter_ns()-start)/1e6
            final=result.status;confirmed=True
        return {"id":c.id,"family":c.family,"operation":c.operation,"arm":arm,
          "initial":res["status"],"final":final,"confirmed":confirmed,"before_confirmation":before,"effect":effect(),
          "checks":rec.checks,"check_ms":rec.check_ms,"propose_ms":round(propose_ms,6),
          "confirm_ms":None if confirm_ms is None else round(confirm_ms,6)}
    finally:s.host.close(token);server.shutdown();thread.join(timeout=3);server.server_close()
def evaluate(families,binary,cli,out):
    rows=[]
    with TemporaryDirectory(prefix="v34-local-") as d,Engine(binary) as engine,(out/"rows.jsonl").open("x") as stream:
        b=DurableTaskBroker(Path(d)/"fixture.sqlite")
        for f in families:
            model=transform(cli,f.model);store=engine.create(model,list(f.tuples),namespace=f.name)
            for c in f.cases:
                for arm in arms(c):
                    r=evaluate_one(b,store,c,arm);rows.append(r);stream.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n")
                stream.flush()
            print(f.name,len(rows),"rows completed",flush=True)
    return rows
def run(root,binary,cli,out):
    f,_=load(root);out.mkdir(parents=True,exist_ok=True)
    if (out/"rows.jsonl").exists():raise ValueError("preserve previous run")
    manifest={"source_sha256":sha(HERE/"faults.py"),"source_pins_sha256":PIN,
              "broker_sha256":sha(HERE.parent/"v33/durable_task.py"),"binary_sha256":binary_sha(binary),
              "cli_sha256":binary_sha(cli),"cases":100,"rows_expected":592,"completed":False,
              "timing":"serial loopback client wall, direct trusted host confirm, actual/fault Check; registration excluded"}
    path=out/"manifest.json";path.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    rows=evaluate(f,binary,cli,out);manifest.update(completed=True,rows=len(rows),rows_sha256=sha(out/"rows.jsonl"));path.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("upstream","engine","cli","output"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.upstream,a.engine,a.cli,a.output)
