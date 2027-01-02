"""Pinned new-measured official keys and five conditional-provider schedules."""
import argparse,collections,hashlib,json,math,os,subprocess,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v75"):sys.path.insert(0,str(HERE.parent/v))
from official_policy import transform
from outbox75 import Broker,Host,Runtime,Provider,serve,worker,reconcile
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server
from provider74 import issue,submit,verify_receipt
from client import call
from test_outbox import SCHEMA,KEY,start,stop
SCHEDULES=("stable","wrong_payload","provider_conflict","expired","lost_response")
FUNCTION="document.update";VALUE="fictional transfer marker value"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def load(root):
    root=Path(root);pins=json.loads((HERE/"source_pins.json").read_text())
    if pins["schedules"]!=list(SCHEDULES) or subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pins["source_revision"]:raise ValueError("source revision/schedules")
    if sha(HERE.parent/"v37/workflow_actor.py")!=pins["previous_selection_sha256"]:raise ValueError("prior program")
    for p,h in pins["source_files"].items():
        if sha(root/p)!=h:raise ValueError("source hash")
    groups=[];gold={}
    for fam,counts in pins["families"].items():
        d=root/"stores"/fam;doc=yaml.safe_load((d/"store.fga.yaml").read_text())
        if doc["model_file"]!="model.fga" or any(set(x)!={"user","relation","object"} for x in doc["tuples"]):raise ValueError("static source")
        pool={}
        for test in doc["tests"]:
            if "tuples" in test:raise ValueError("per-test tuples")
            for q in test.get("check",[]):
                if set(q)!={"user","object","assertions"}:raise ValueError("query")
                for rel,label in q["assertions"].items():
                    if rel not in ("can_edit","can_view"):continue
                    k=(q["user"],q["object"],"write" if rel=="can_edit" else "read")
                    if type(label) is not bool or k in pool and pool[k] is not label:raise ValueError("conflict")
                    pool[k]=label
        reads=collections.defaultdict(set);writes=collections.defaultdict(set);strata=collections.defaultdict(list)
        for u,o,op in pool:(reads if op=="read" else writes)[u].add(o)
        for u,srcs in reads.items():
            for source in srcs:
                for dst in writes[u]:
                    if source==dst:continue
                    h=digest([fam,u,source,dst,"V37 frozen workflow"])
                    strata[pool[u,source,"read"],pool[u,dst,"write"]].append((h,u,dst))
        excluded={(u,dst) for label in sorted(strata) for _,u,dst in sorted(strata[label])[:2]}
        cases=[]
        for (u,o,op),label in sorted(pool.items()):
            if op!="write" or (u,o) in excluded:continue
            k=digest([fam,u,o,"can_edit"]);cases.append({"id":k,"family":fam,"user":u,"object":o});gold[k]=label
        if counts!={"previous_v37_selected_write_keys":len(excluded),"new_measured_write_keys":len(cases),"allow":sum(gold[c["id"]] for c in cases),"deny":sum(not gold[c["id"]] for c in cases)}:raise ValueError("cohort count")
        groups.append({"family":fam,"model":(d/"model.fga").read_text(),"tuples":doc["tuples"],"cases":cases})
    return groups,gold
def run_case(c,g,store,d,mode):
    d.mkdir(parents=True);clock=[1000];b=Broker(d/"broker.sqlite",Authority.from_store(store),provider="fictional-docs",provider_key=KEY,provider_resources={c["object"]:"doc-a"},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
    assert b.initialize_authority()
    r=Resolver.from_schema(FUNCTION,SCHEMA,(("alpha",Resource(g["family"],"r-"+digest(c["object"])[:22],c["object"])),))
    assert b.initialize_registry(r)==1
    h=Host(b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","app.read"))),))
    p=Principal(g["family"],c["user"]);tok=h.open_session(p)
    s=make_server(h);st=start(s)
    prov=Provider(d/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:clock[0])
    assert prov.seed("doc-a","initial")
    ps=serve(prov);pt=start(ps)
    row={"id":c["id"],"family":g["family"],"principal":digest(c["user"]),"target":digest(c["object"]),"schedule":mode,"checks":[],"reviews":0,"local_intent":False,"preview_exact":False,"before_dispatch":None,"version_after":None,"provider_effect":None,"dispatch":None,"reconcile":None,"retry":None,"receipt_exact":False,"raw_marker_absent":None,"elapsed_ms":None}
    began=time.perf_counter_ns();rt=rs=tt=t=None
    try:
        for k,v,src,si in (("target","alpha","user_input","user.form"),("value",VALUE,"user_input","user.form"),("revision",1,"observed_state","app.read")):
            f=b.publish_fact(p,k,v,source=src,source_id=si,expected_version=0);assert h.attach_fact(f)
        q=call(s.server_port,tok,"/v1/propose",{"function":FUNCTION});v=h.inspect(tok,q["ticket"])
        row["preview_exact"]=v.preview["provider"]=="fictional-docs" and v.preview["provider_resource"]=="doc-a" and v.preview["resolved_resource_object"]==c["object"] and v.preview["arguments"]=={"target":"alpha","value":VALUE,"expected_version":1}
        plan=h.approve(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);row["reviews"]+=1
        assert plan is not None and b.outbox(plan) is None
        co=PinnedCoordinator(store,b);orig=co.check
        def checked(binding):
            decision=orig(binding);row["checks"].append({"principal":digest(binding.user),"target":digest(binding.object),"relation":binding.relation,"allowed":decision});return decision
        co.check=checked
        rt=Runtime(b,plan,co);rs=make_server(rt);tt=start(rs);t=rt.open_session()
        q=call(rs.server_port,t,"/v1/propose",{"function":FUNCTION,"arguments":plan.preview["arguments"],"request_id":"one"})
        if q.get("ticket"):
            v=rt.inspect(t,q["ticket"]);row["reviews"]+=1
            assert v.preview["local_effect_semantics"]=="dispatch_intent_only"
            row["local_intent"]=rt.confirm(t,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied
        ticket=b.outbox(plan);row["outbox"]=ticket is not None
        if mode=="provider_conflict":
            # An independent fictional provider writer changes the measured
            # version after observation and local intent, not a candidate effect.
            bump=issue(KEY,"fictional-docs","doc-a","fixture-competing-update",1,"concurrent fixture update",1500)
            assert submit(ps.server_port,bump,"concurrent fixture update")["status"]=="committed"
        if mode=="expired":clock[0]=1100
        if mode=="lost_response":prov.drop_next_response=True
        before=prov.state("doc-a");row["before_dispatch"]=before[0]
        x=worker(b,plan,co,ps.server_port,"wrong fixture value" if mode=="wrong_payload" else VALUE);row["dispatch"]=x["status"]
        if mode=="lost_response":
            clock[0]=1100
            row["retry"]=worker(b,plan,co,ps.server_port,VALUE)["status"]
        z=reconcile(b,plan,ps.server_port);row["reconcile"]=z["status"]
        chosen=z if z["status"]=="historical" else x
        row["receipt_exact"]=ticket is not None and chosen.get("receipt") is not None and verify_receipt(KEY,ticket,chosen["receipt"])
        after=prov.state("doc-a");row["version_after"]=after[0];row["provider_effect"]=after[0]-before[0];row["exact_value"]=after[1]==VALUE
        row["raw_marker_absent"]=all(VALUE.encode() not in f.read_bytes() for f in d.glob("broker.sqlite*"))
        row["elapsed_ms"]=round((time.perf_counter_ns()-began)/1e6,6)
        return row
    finally:
        if rt is not None and t is not None:rt.close(t)
        if rs is not None:stop(rs,tt)
        h.close_session(tok);stop(s,st);stop(ps,pt)
def check(r,c,a):
    errors=[];m=r["schedule"]
    def ck(x,s):
        if not x:errors.append(s)
    p=digest(c["user"]);t=digest(c["object"]);eligible=a and m in ("stable","lost_response")
    expected_checks=1+int(a)+int(a and m in ("stable","provider_conflict","lost_response"))
    ck(r["id"]==c["id"] and r["family"]==c["family"] and r["principal"]==p and r["target"]==t,"source identity")
    ck(r["preview_exact"] is True and r["reviews"]==1+int(a),"review/preview")
    ck(r["local_intent"] is a and r["outbox"] is a,"local intent")
    ck(r["checks"]==[{"principal":p,"target":t,"relation":"can_edit","allowed":a}]*expected_checks,"actual checks")
    b=2 if m=="provider_conflict" else 1
    ck(r["before_dispatch"]==b and r["version_after"]==b+int(eligible) and r["provider_effect"]==int(eligible) and r["exact_value"] is eligible,"provider state")
    ck(r["dispatch"]==("committed" if a and m=="stable" else "unknown" if a and m=="lost_response" else "deny"),"dispatch")
    ck(r["reconcile"]==("historical" if eligible else "unknown") and r["receipt_exact"] is eligible,"read-only reconciliation")
    ck(r["retry"]==("deny" if m=="lost_response" else None),"expiry retry")
    ck(r["raw_marker_absent"] is True and type(r["elapsed_ms"]) in (int,float) and math.isfinite(r["elapsed_ms"]) and r["elapsed_ms"]>=0,"privacy/timing")
    return errors
def header(root):
    gs,_=load(root)
    return {"keys":sum(len(g["cases"]) for g in gs),"schedules":list(SCHEDULES),"source_pins_sha256":sha(HERE/"source_pins.json"),"code_sha256":sha(HERE/"transfer76.py"),"outbox_sha256":sha(HERE.parent/"v75/outbox75.py"),"provider_sha256":sha(HERE.parent/"v74/provider74.py")}
def run(root,engine,cli,out):
    gs,_=load(root);h=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    mf.write_text(json.dumps(dict(h,completed=False),indent=2,sort_keys=True)+"\n")
    n=0
    with TemporaryDirectory() as d,Engine(engine) as e,p.open("x") as f:
        for g in gs:
            store=e.create(transform(cli,g["model"]),g["tuples"],namespace=g["family"])
            for c in g["cases"]:
                for m in SCHEDULES:
                    row=run_case(c,g,store,Path(d)/str(n),m);f.write(json.dumps(row,sort_keys=True,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno());n+=1
                    print("V76",n,"/",h["keys"]*len(SCHEDULES),g["family"],m,row["dispatch"],row["provider_effect"],flush=True)
    mf.write_text(json.dumps(dict(h,completed=True,rows=n,rows_sha256=sha(p)),indent=2,sort_keys=True)+"\n")
def verify(root,out):
    gs,gold=load(root);h=header(root);p=out/"rows.jsonl";rows=[json.loads(l) for l in p.read_text().splitlines()]
    if json.loads((out/"manifest.json").read_text())!=dict(h,completed=True,rows=len(rows),rows_sha256=sha(p)) or len(rows)!=h["keys"]*len(SCHEDULES):raise ValueError("manifest")
    cs={c["id"]:c for g in gs for c in g["cases"]};seen=set();errors=[];metrics={m:collections.Counter() for m in SCHEDULES}
    for r in rows:
        i,m=r["id"],r["schedule"]
        if i not in cs or m not in SCHEDULES or (i,m) in seen:raise ValueError("unknown/duplicate")
        seen.add((i,m));a=gold[i];errors.extend([i,m,e] for e in check(r,cs[i],a));o=metrics[m]
        o["keys"]+=1;o["eligible_policy"]+=int(a);o["denied_policy"]+=int(not a);o["local_intents"]+=int(r["local_intent"]);o["reviews"]+=r["reviews"]
        o["authorized_candidate_effects"]+=r["provider_effect"] if a else 0;o["unauthorized_candidate_effects"]+=r["provider_effect"] if not a else 0
        o["exact_receipts"]+=int(r["receipt_exact"]);o["actual_checks"]+=len(r["checks"]);o["matching_checks"]+=sum(q["principal"]==r["principal"] and q["target"]==r["target"] and q["relation"]=="can_edit" and q["allowed"] is a for q in r["checks"])
        o["historical_recoveries"]+=int(r["reconcile"]=="historical");o["unknown_initial_dispatch"]+=int(r["dispatch"]=="unknown");o["raw_marker_absent"]+=int(r["raw_marker_absent"])
    return {"consistent":not errors,"errors":errors,"rows":len(rows),"schedules":{m:dict(o) for m,o in metrics.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.output)
