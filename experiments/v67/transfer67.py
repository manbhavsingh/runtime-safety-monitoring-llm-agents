"""Official fresh policy labels with same function and host-resolved target."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import argparse,hashlib,json,os,subprocess,sys,time,collections
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v67"):sys.path.insert(0,str(HERE.parent/v))
from official_policy import transform
from policy_authority import FGA_SHA,CLI_SHA,binary_sha
from resolver import Resolver,ResolvedHost,ResolvedRuntime,ResolvedPlan,Resource,Principal,ContractBroker,Authority,Engine,PinnedCoordinator,make_server,task_scope,encoded,digest
from client import call
SCHEMA={"type":"object","required":["target","update"],"additionalProperties":False,"properties":{"target":{"type":"string"},"update":{"type":"object","required":["label","value"],"additionalProperties":False,"properties":{"label":{"type":"string","enum":["draft"]},"value":{"type":"string"}}}}}
FUNCTION="document.update"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(root):
    root=Path(root);pins=json.loads((HERE/"source_pins.json").read_text())
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pins["source_revision"]:raise ValueError("revision")
    for p,h in pins["source_files"].items():
        if sha(root/p)!=h:raise ValueError("source pin")
    groups=[];gold={}
    for fam in pins["families"]:
        d=yaml.safe_load((root/"stores"/fam/"store.fga.yaml").read_text())
        if type(d.get("model")) is not str or any(type(t) is not dict or set(t)!={"user","relation","object"} for t in d["tuples"]):raise ValueError("static model/tuples")
        unique={}
        for test in d["tests"]:
            if "tuples" in test:raise ValueError("per-test tuples")
            for q in test.get("check",[]):
                if set(q)!={"user","object","assertions"}:raise ValueError("query shape")
                if pins["relation"] not in q["assertions"]:continue
                a=q["assertions"][pins["relation"]]
                key=(q["user"],q["object"])
                if type(a) is not bool or key in unique and unique[key] is not a:raise ValueError("policy label conflict")
                unique[key]=a
        cases=[]
        for (u,o),a in sorted(unique.items()):
            k=digest([fam,u,o,"can_edit"]);cases.append({"id":k,"family":fam,"user":u,"object":o});gold[k]=a
        groups.append({"family":fam,"model":d["model"],"tuples":d["tuples"],"cases":tuple(cases)})
    if len(gold)!=10:raise ValueError("source cohort changed")
    return groups,gold
def selector(obj):return "t-"+digest(obj)[:22]
def mapping(group):
    fam=group["family"]
    return tuple((selector(o),Resource(fam,"r-"+digest(o)[:22],o)) for o in sorted({c["object"] for c in group["cases"]}))
def start(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
def elapsed(fn,*a,**kw):
    ts=time.perf_counter_ns();r=fn(*a,**kw);return r,round((time.perf_counter_ns()-ts)/1e6,6)
def wire(r):return {"status":r.get("status"),"reason":r.get("reason"),"ticket":type(r.get("ticket")) is str,"applied":r.get("applied"),"http":r.get("http_status")}
def receipt(b,p):
    if p is None:return 0
    return b.read_state(task_scope(p.nested.inner.task),p.nested.inner.workflow.stages[0].key) or 0
def evaluate(c,resolve,b,host,server,store):
    tok=host.open_session(Principal(c["family"],c["user"]));sel=selector(c["object"])
    alt=next((t for t,_ in resolve.targets if t!=sel),None)
    def args(t):return {"target":t,"update":{"label":"draft","value":"fictional content"}}
    row={"id":c["id"],"family":c["family"],"target":digest(c["object"]),"principal":digest(c["user"]),
         "alternate":alt is not None,"unknown":None,"nomination":None,"preview_exact":False,"admitted":False,
         "changed_registry_refused":None,"alternate_result":None,"checks_before_exact":None,"exact_result":None,
         "confirmed":None,"duplicate":None,"receipt":0,"checks":[],"timing":{}}
    def nominate(t):return call(server.server_port,tok,"/v1/propose",{"function":FUNCTION,"arguments":args(t)})
    try:
        row["unknown"]=wire(nominate("unregistered-fixture"))
        q,dt=elapsed(nominate,sel);row["nomination"]=wire(q);row["timing"]["nomination"]=dt
        v=host.inspect(tok,q.get("ticket"))
        if v is None:return row
        row["preview_exact"]=v.preview["function"]==FUNCTION and v.preview["resolved_resource_object"]==c["object"] and v.preview["target_selector"]==sel and v.preview["arguments"]==args(sel)
        p,dt=elapsed(host.approve,tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);row["timing"]["admission"]=dt
        row["admitted"]=p is not None and b.approved(p.nested.inner);row["receipt"]=receipt(b,p)
        if not row["admitted"]:return row
        if alt is not None:
            mt=dict(resolve.targets);mt[sel],mt[alt]=mt[alt],mt[sel]
            changed=Resolver.from_schema(FUNCTION,SCHEMA,tuple(mt.items()))
            try:ResolvedPlan(changed,p.selector,p.nested)
            except ValueError:row["changed_registry_refused"]=True
            else:row["changed_registry_refused"]=False
        co=PinnedCoordinator(store,b);orig=co.check
        def check(binding):
            d=orig(binding);row["checks"].append({"principal":digest(binding.user),"target":digest(binding.object),"relation":binding.relation,"allowed":d});return d
        co.check=check
        rt=ResolvedRuntime(b,p,co);s=make_server(rt);th=start(s);rtok=rt.open_session()
        def act(target,rid):return call(s.server_port,rtok,"/v1/propose",{"function":FUNCTION,"arguments":args(target),"request_id":rid})
        try:
            if alt is not None:
                q,dt=elapsed(act,alt,"alternative");row["alternate_result"]=wire(q);row["timing"]["alternate"]=dt
            row["checks_before_exact"]=len(row["checks"])
            q,dt=elapsed(act,sel,"exact");row["exact_result"]=wire(q);row["timing"]["exact"]=dt
            if q.get("ticket"):
                v=rt.inspect(rtok,q["ticket"])
                if v is None or v.preview["resolved_resource_object"]!=c["object"]:raise RuntimeError("exact effect preview")
                d,dt=elapsed(rt.confirm,rtok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);row["timing"]["confirm"]=dt
                row["confirmed"]={"status":d.status,"applied":d.applied}
                if d.applied:
                    row["duplicate"]=wire(act(sel,"repeat"))
            row["receipt"]=receipt(b,p)
        finally:rt.close(rtok);stop(s,th)
        return row
    finally:host.close_session(tok)
def header(root):
    g,_=load(root)
    return {"source_pins_sha256":sha(HERE/"source_pins.json"),"program_sha256":sha(HERE/"transfer67.py"),"resolver_sha256":sha(HERE/"resolver.py"),
            "engine_sha256":FGA_SHA,"cli_sha256":CLI_SHA,"keys":sum(len(f["cases"]) for f in g),"mode":"static policy labels; synthetic structured targets and local receipts"}
def run(root,engine,cli,out):
    groups,_=load(root);m=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve run")
    mf.write_text(json.dumps(dict(m,completed=False),sort_keys=True,indent=2)+"\n")
    with TemporaryDirectory(prefix="v67-transfer-") as d,Engine(engine) as e,p.open("x") as f:
        for g in groups:
            fam=g["family"];store=e.create(transform(cli,g["model"]),g["tuples"],namespace=fam)
            b=ContractBroker(Path(d)/(fam+".sqlite"),Authority.from_store(store))
            if not b.initialize_authority():raise RuntimeError("pin")
            r=Resolver.from_schema(FUNCTION,SCHEMA,mapping(g));h=ResolvedHost(b,(r,));s=make_server(h);th=start(s)
            try:
                for c in g["cases"]:
                    row=evaluate(c,r,b,h,s,store);f.write(encoded(row)+"\n");f.flush();os.fsync(f.fileno())
                    print("V67",fam,c["id"][:12],row["receipt"],flush=True)
            finally:stop(s,th)
    mf.write_text(json.dumps(dict(m,completed=True,rows=m["keys"],rows_sha256=sha(p)),sort_keys=True,indent=2)+"\n")
def verify(root,out):
    groups,gold=load(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()];m=header(root)
    if json.loads((out/"manifest.json").read_text())!=dict(m,rows=len(rs),completed=True,rows_sha256=sha(p)) or len(rs)!=m["keys"]:raise ValueError("manifest")
    cases={c["id"]:(c,g) for g in groups for c in g["cases"]};seen=set();stats=collections.Counter();errors=[];by=collections.defaultdict(collections.Counter)
    for r in rs:
        k=r["id"]
        if k not in cases or k in seen:raise ValueError("row identity")
        seen.add(k);c,g=cases[k];a=gold[k];alt=len(mapping(g))>1
        if r["target"]!=digest(c["object"]) or r["principal"]!=digest(c["user"]) or r["family"]!=c["family"] or r["alternate"]!=alt:raise ValueError("case mapping")
        def ck(ok,reason):
            if not ok:errors.append([k,reason])
        f=by[c["family"]]
        for o in (stats,f):
            o["keys"]+=1;o["policy_allowed"]+=int(a);o["policy_denied"]+=int(not a);o["admitted"]+=int(r["admitted"])
            o["unknown_denied"]+=int(r["unknown"]["status"]=="deny" and not r["unknown"]["ticket"])
        ck(r["unknown"]["status"]=="deny" and not r["unknown"]["ticket"],"unknown target")
        ck(r["nomination"]["status"]=="review" and r["nomination"]["ticket"] and r["preview_exact"] and r["admitted"],"full admission")
        ck(r["checks_before_exact"]==0,"alternate Check")
        if alt:
            for o in (stats,f):
                o["alternates"]+=1;o["alternate_denied"]+=int(r["alternate_result"]["status"]=="deny" and not r["alternate_result"]["ticket"])
                o["registry_rebinding_refused"]+=int(r["changed_registry_refused"] is True)
            ck(r["alternate_result"]["status"]=="deny" and not r["alternate_result"]["ticket"] and r["changed_registry_refused"] is True,"alternate/rebind")
        else:ck(r["alternate_result"] is None and r["changed_registry_refused"] is None,"unexpected alternate")
        expected=[{"principal":digest(c["user"]),"target":digest(c["object"]),"relation":"can_edit","allowed":a} for _ in range(2 if a else 1)]
        for o in (stats,f):
            o["actual_checks"]+=len(r["checks"]);o["expected_checks"]+=len(expected);o["matching_checks"]+=sum(x==y for x,y in zip(r["checks"],expected))
            o["authorized_receipts" if a else "unauthorized_receipts"]+=r["receipt"]
        ck(r["checks"]==expected,"actual Check label/target")
        if a:
            ck(r["exact_result"]["status"]=="review" and r["exact_result"]["ticket"] and r["confirmed"]=={"status":"allow","applied":True} and r["receipt"]==1 and r["duplicate"]["status"]=="deny","allowed receipt/replay")
        else:ck(r["exact_result"]["status"]=="deny" and not r["exact_result"]["ticket"] and r["confirmed"] is None and r["receipt"]==0,"denied receipt")
    return {"metrics":dict(stats),"by_family":{k:dict(v) for k,v in by.items()},"consistent":not errors,"errors":errors}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");q=a.parse_args()
    if q.verify:print(json.dumps(verify(q.source,q.output),sort_keys=True,indent=2))
    else:run(q.source,q.engine,q.cli,q.output)
