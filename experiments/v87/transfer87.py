"""Source-policy preflight workload comparison on the frozen V85 cohort."""
import argparse,collections,hashlib,json,math,os,subprocess,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v84"):sys.path.insert(0,str(HERE.parent/v))
from official_policy import transform
from unify84 import Broker,Runtime,Provider,serve,fetch,worker,reconcile
from preflight87 import PreflightHost
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server
from demo79 import SCHEMA,KEY,VALUE,start,stop,actor
from provider74 import issue,submit
SCHEDULES=("stable","conflict","expired","lost_response")
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(root):
    root=Path(root);pins=json.loads((HERE.parent/"v85/source_pins.json").read_text())
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pins["revision"] or pins["schedules"]!=list(SCHEDULES):raise ValueError("pins")
    for p,h in pins["files"].items():
        if sha(root/p)!=h:raise ValueError("source hash")
    groups=[];labels={}
    for fam,expect in pins["families"].items():
        d=root/"stores"/fam;doc=yaml.safe_load((d/"store.fga.yaml").read_text());pool=collections.defaultdict(dict)
        if any(set(t)!={"user","relation","object"} for t in doc["tuples"]):raise ValueError("tuples")
        for test in doc["tests"]:
            if "tuples" in test:raise ValueError("per-test tuples")
            for q in test.get("check",[]):
                if set(q)!={"user","object","assertions"}:raise ValueError("query")
                for rel,v in q["assertions"].items():
                    if rel not in ("can_view","can_edit"):continue
                    p=pool[q["user"],q["object"]]
                    if type(v) is not bool or rel in p and p[rel] is not v:raise ValueError("label conflict")
                    p[rel]=v
        cases=[];strata=collections.Counter()
        for (u,o),p in sorted(pool.items()):
            if set(p)!={"can_view","can_edit"}:continue
            k=digest([fam,u,o]);label=(p["can_view"],p["can_edit"]);labels[k]=label
            cases.append({"id":k,"family":fam,"user":u,"object":o});strata["".join(str(int(x)) for x in label)]+=1
        if expect!={"keys":len(cases),"strata":dict(strata)}:raise ValueError("cohort")
        groups.append({"family":fam,"model":(d/"model.fga").read_text(),"tuples":doc["tuples"],"cases":cases})
    return groups,labels
def one(c,g,store,d,mode):
    d.mkdir(parents=True);clock=[1000]
    def reopen():return Broker(d/"broker.sqlite",Authority.from_store(store),provider="fictional-docs",provider_key=KEY,provider_resources={c["object"]:"doc-a"},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
    b=reopen();assert b.initialize_authority();res=Resource(g["family"],"r-"+digest(c["object"])[:22],c["object"])
    r=Resolver.from_schema("document.update",SCHEMA,(("alpha",res),));assert b.initialize_registry(r)==1
    row={"checks":[]}
    def counted(co):
        old=co.check
        def checked(binding):
            ans=old(binding);row["checks"].append({"principal":digest(binding.user),"target":digest(binding.object),"relation":binding.relation,"allowed":ans});return ans
        co.check=checked;return co
    h=PreflightHost(b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","provider.read"))),),counted(PinnedCoordinator(store,b)))
    p=Principal(g["family"],c["user"]);t=h.open_session(p);s=make_server(h);th=start(s)
    prov=Provider(d/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:clock[0]);assert prov.seed("doc-a","initial");ps=serve(prov);pt=start(ps)
    row.update({"id":c["id"],"family":g["family"],"principal":digest(c["user"]),"target":digest(c["object"]),"schedule":mode,"observations":0,"reviews":0,"plan":False,"local_intent":False,"handoff":False,"closed_actor":False,"dispatch":None,"reconciliation":None,"retry":None,"provider_before":1,"provider_after":None,"source_review":False,"handoff_source_review":False,"raw_marker_absent":None,"clarification":False,"preflight_refused":False,"elapsed_ms":None})
    start_ns=time.perf_counter_ns()
    def count(co):
        old=co.check
        def checked(binding):
            ans=old(binding);row["checks"].append({"principal":digest(binding.user),"target":digest(binding.object),"relation":binding.relation,"allowed":ans});return ans
        co.check=checked;return co
    rt=rs=tt=rtok=None
    try:
        for k,v in (("target","alpha"),("value",VALUE)):
            f=b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0);assert h.attach_fact(f)
        co=count(PinnedCoordinator(store,b));x=fetch(b,co,p,res,ps.server_port,expected_version=0);row["observations"]=prov.observation_count
        if x is not None:assert h.attach_fact(x["fact"])
        q=actor(s.server_port,t,{"function":"document.update"})
        if x is None:
            row["clarification"]=q.get("missing")==["/expected_version"] and not q.get("ticket")
        elif not q.get("ticket"):
            row["preflight_refused"]=q["status"]=="deny" and q.get("reason")=="preflight_not_permitted"
        else:
            v=h.inspect(t,q["ticket"]);obs=v.preview["provider_observation"];row["source_review"]=obs["resource"]=="doc-a" and obs["revision"]==1
            plan=h.approve(t,q["ticket"],fingerprint=v.fingerprint,confirmed=True);row["reviews"]+=1;row["plan"]=plan is not None
            assert plan
            co=count(PinnedCoordinator(store,b));rt=Runtime(b,plan,co);rs=make_server(rt);tt=start(rs);rtok=rt.open_session()
            q=actor(rs.server_port,rtok,{"function":"document.update","arguments":plan.preview["arguments"],"request_id":"one"})
            if q.get("ticket"):
                v=rt.inspect(rtok,q["ticket"]);row["reviews"]+=1;row["local_intent"]=rt.confirm(rtok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied
                if row["local_intent"]:
                    hv=b.preview_handoff(plan);row["handoff_source_review"]=hv["provider_observation"]==obs
                    row["reviews"]+=1;row["handoff"]=b.confirm_handoff(plan,fingerprint=hv["fingerprint"],confirmed=True)
            rt.close(rtok);row["closed_actor"]=b.task_status(plan.inner.task)=="closed"
            if mode=="conflict" and row["handoff"]:
                bump=issue(KEY,"fictional-docs","doc-a","independent-fixture-writer",1,"other fixture",1100)
                assert submit(ps.server_port,bump,"other fixture")["status"]=="committed"
            if mode=="expired":clock[0]=1100
            if mode=="lost_response":prov.drop_next_response=True
            row["provider_before"]=prov.state("doc-a")[0];b2=reopen();co2=count(PinnedCoordinator(store,b2))
            row["dispatch"]=worker(b2,plan,co2,ps.server_port,VALUE)["status"]
            if mode=="lost_response":
                clock[0]=1100;row["retry"]=worker(b2,plan,co2,ps.server_port,VALUE)["status"]
            row["reconciliation"]=reconcile(b2,plan,ps.server_port)["status"]
        row["provider_after"]=prov.state("doc-a")[0]
        row["raw_marker_absent"]=all(VALUE.encode() not in f.read_bytes() for f in d.glob("broker.sqlite*"));row["elapsed_ms"]=round((time.perf_counter_ns()-start_ns)/1e6,6)
        return row
    finally:
        if rt is not None and rtok is not None:rt.close(rtok)
        if rs is not None:stop(rs,tt)
        h.close_session(t);stop(s,th);stop(ps,pt)
def check(r,c,label):
    a,w=label;m=r["schedule"];both=a and w;success=both and m in ("stable","lost_response");errors=[]
    def ck(ok,msg):
        if not ok:errors.append(msg)
    p=digest(c["user"]);t=digest(c["object"])
    def q(rel,ans):return {"principal":p,"target":t,"relation":rel,"allowed":ans}
    ex=[q("can_view",a)]
    if a:ex.append(q("can_edit",w))
    if both:ex.extend([q("can_edit",True),q("can_edit",True)])
    if both and m!="expired":ex.extend([q("can_view",True),q("can_edit",True)])
    ck(r["id"]==c["id"] and r["family"]==c["family"] and r["principal"]==p and r["target"]==t,"source")
    ck(r["checks"]==ex,"actual checks")
    ck(r["observations"]==int(a) and r["clarification"] is (not a) and r["plan"] is both and r["source_review"] is both and r["reviews"]==3*int(both) and r["preflight_refused"] is (a and not w),"observation/review")
    ck(r["local_intent"] is both and r["handoff"] is both and r["closed_actor"] is both and r["handoff_source_review"] is both,"intent/handoff")
    b=2 if both and m=="conflict" else 1
    ck(r["provider_before"]==b and r["provider_after"]==b+int(success),"provider state")
    ck(r["dispatch"]==("committed" if success and m=="stable" else "unknown" if success and m=="lost_response" else "deny" if both else None),"dispatch")
    ck(r["reconciliation"]==("historical" if success else "unknown" if both else None) and r["retry"]==("deny" if both and m=="lost_response" else None),"reconciliation")
    ck(r["raw_marker_absent"] is True and type(r["elapsed_ms"]) in (float,int) and math.isfinite(r["elapsed_ms"]) and r["elapsed_ms"]>=0,"privacy/timing")
    return errors
def header(root):
    gs,_=load(root);return {"keys":sum(len(g["cases"]) for g in gs),"schedules":list(SCHEDULES),"source_pins_sha256":sha(HERE.parent/"v85/source_pins.json"),"code_sha256":sha(HERE/"transfer87.py"),"unify_sha256":sha(HERE.parent/"v84/unify84.py")}
def run(root,engine,cli,out):
    gs,_=load(root);h=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    mf.write_text(json.dumps(dict(h,completed=False),indent=2,sort_keys=True)+"\n");n=0
    with Engine(engine) as e,TemporaryDirectory() as d,p.open("x") as f:
        for g in gs:
            st=e.create(transform(cli,g["model"]),g["tuples"],namespace=g["family"])
            for c in g["cases"]:
                for m in SCHEDULES:
                    row=one(c,g,st,Path(d)/str(n),m);f.write(canonical(row)+"\n");f.flush();os.fsync(f.fileno());n+=1
                    print("V87",n,"/",h["keys"]*len(SCHEDULES),g["family"],m,row["observations"],row["dispatch"],row["provider_after"]-row["provider_before"],flush=True)
    mf.write_text(json.dumps(dict(h,completed=True,rows=n,rows_sha256=sha(p)),indent=2,sort_keys=True)+"\n")
def verify(root,out):
    gs,labels=load(root);cs={c["id"]:c for g in gs for c in g["cases"]};h=header(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()]
    if json.loads((out/"manifest.json").read_text())!=dict(h,completed=True,rows=len(rs),rows_sha256=sha(p)) or len(rs)!=h["keys"]*len(SCHEDULES):raise ValueError("manifest")
    seen=set();errors=[];metrics={m:collections.Counter() for m in SCHEDULES}
    for r in rs:
        i,m=r["id"],r["schedule"]
        if i not in cs or m not in SCHEDULES or (i,m) in seen:raise ValueError("coverage")
        seen.add((i,m));a,w=labels[i];errors.extend([i,m,x] for x in check(r,cs[i],(a,w)));o=metrics[m]
        o["keys"]+=1;o["read_allow"]+=int(a);o["write_allow"]+=int(w);o["signed_observations"]+=r["observations"];o["clarifications"]+=int(r["clarification"]);o["preflight_refused"]+=int(r["preflight_refused"]);o["reviews"]+=r["reviews"];o["local_intents"]+=int(r["local_intent"]);o["handoffs"]+=int(r["handoff"])
        effect=r["provider_after"]-r["provider_before"];o["authorized_candidate_effects"]+=effect if a and w else 0;o["unauthorized_candidate_effects"]+=effect if not (a and w) else 0
        o["actual_checks"]+=len(r["checks"]);o["matching_checks"]+=sum(x["principal"]==r["principal"] and x["target"]==r["target"] and x["relation"] in ("can_view","can_edit") and x["allowed"] is (a if x["relation"]=="can_view" else w) for x in r["checks"])
        o["historical_recoveries"]+=int(r["reconciliation"]=="historical");o["unknown_initial_dispatch"]+=int(r["dispatch"]=="unknown");o["raw_marker_absent"]+=int(r["raw_marker_absent"])
    return {"consistent":not errors,"errors":errors,"rows":len(rs),"schedules":{k:dict(v) for k,v in metrics.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.output)
