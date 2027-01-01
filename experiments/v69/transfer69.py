"""V68 registry-generation fence over V67 official keys, controlled schedule transfer."""
import argparse,collections,hashlib,json,os,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
HERE=Path(__file__).resolve().parent
for v in ("v67","v68","v21"):sys.path.insert(0,str(HERE.parent/v))
from transfer67 import load,mapping,selector,SCHEMA,FUNCTION,transform,sha,wire
from registry_epoch import RegistryBroker,RegistryHost,RegistryRuntime,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope,encoded,digest
from policy_authority import FGA_SHA,CLI_SHA
from client import call
SCHEDULES=("stable","rotate_pending","rotate_before_runtime","rotate_pending_effect","aba")
def make_resolver(targets):return Resolver.from_schema(FUNCTION,SCHEMA,targets)
def new_resolver(r):
    pairs=r.targets
    if len(pairs)==1:return make_resolver((("new-"+pairs[0][0],pairs[0][1]),))
    return make_resolver(tuple((p[0],pairs[(i+1)%len(pairs)][1]) for i,p in enumerate(pairs)))
def current_selector(r,obj):
    a=[s for s,x in r.targets if x.object==obj]
    if len(a)!=1:raise ValueError("exact resource resolution")
    return a[0]
def start(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
def timecall(fn,*a,**kw):
    st=time.perf_counter_ns();r=fn(*a,**kw);return r,round((time.perf_counter_ns()-st)/1e6,6)
def count(b,p):
    if p is None:return 0
    return b.read_state(task_scope(p.inner.task),p.inner.workflow.stages[0].key) or 0
def run_case(c,g,store,db,scenario):
    b=RegistryBroker(db,Authority.from_store(store));assert b.initialize_authority()
    old=make_resolver(mapping(g));new=new_resolver(old);assert b.initialize_registry(old)==1
    row={"id":c["id"],"family":c["family"],"principal":digest(c["user"]),"target":digest(c["object"]),"schedule":scenario,
         "old_plan":None,"old_proposal":None,"old_stale":None,"old_effect":None,"old_receipt":0,"fresh_plan":None,
         "fresh_proposal":None,"fresh_effect":None,"fresh_receipt":0,"generation":1,"checks":[],"review_actions":0,"timing":{}}
    def args(r):return {"target":current_selector(r,c["object"]),"update":{"label":"draft","value":"fictional content"}}
    def open_review(r):
        h=RegistryHost(b,(r,));s=make_server(h);th=start(s);tok=h.open_session(Principal(g["family"],c["user"]))
        return h,s,th,tok
    def close_review(h,s,th,tok):h.close_session(tok);stop(s,th)
    def propose(h,s,tok,r,phase):
        q,dt=timecall(call,s.server_port,tok,"/v1/propose",{"function":FUNCTION,"arguments":args(r)})
        row["timing"][phase+"_nomination"]=dt
        v=h.inspect(tok,q.get("ticket"))
        if v is None or v.preview["resolved_resource_object"]!=c["object"] or v.preview["arguments"]!=args(r):raise RuntimeError("full exact plan preview")
        return q,v
    def approve(h,tok,q,v,phase):
        row["review_actions"]+=1
        p,dt=timecall(h.approve,tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);row["timing"][phase+"_approval"]=dt
        row[phase+"_plan"]={"approved":p is not None,"generation":v.plan.generation,"preview_exact":True}
        return p
    def rotate(a,z,n):
        # Separate broker instance/connection: protected host can update
        # while existing actor session/runtime retains old descriptor.
        x=RegistryBroker(db,Authority.from_store(store));v,dt=timecall(x.rotate_registry,a,z,expected_generation=n)
        if v!=n+1:raise RuntimeError("rotation")
        row["timing"]["rotation_"+str(n)]=dt;row["generation"]=v
    def runtime(p,phase):
        coord=PinnedCoordinator(store,b);orig=coord.check
        def checked(q):
            val=orig(q);row["checks"].append({"phase":phase,"principal":digest(q.user),"target":digest(q.object),"relation":q.relation,"allowed":val});return val
        coord.check=checked;rt=RegistryRuntime(b,p,coord);s=make_server(rt);th=start(s);tok=rt.open_session()
        return rt,s,th,tok
    def close_rt(rt,s,th,tok):rt.close(tok);stop(s,th)
    def act(rt,s,tok,r,phase,rid="exact"):
        q,dt=timecall(call,s.server_port,tok,"/v1/propose",{"function":FUNCTION,"arguments":args(r),"request_id":rid})
        row["timing"][phase+"_proposal"]=dt;return q
    def confirm(rt,tok,q,v,phase):
        if v is None:raise RuntimeError("effect preview")
        row["review_actions"]+=1
        z,dt=timecall(rt.confirm,tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);row["timing"][phase+"_confirmation"]=dt
        return {"status":z.status,"applied":z.applied}
    h,s,th,tok=open_review(old)
    try:
        q,v=propose(h,s,tok,old,"old")
        if scenario=="rotate_pending":
            rotate(old,new,1);p=approve(h,tok,q,v,"old")
            row["old_stale"]="approval_refused" if p is None else "unexpected"
            row["old_receipt"]=count(b,v.plan)
        else:p=approve(h,tok,q,v,"old")
    finally:close_review(h,s,th,tok)
    if scenario!="rotate_pending":
        if p is None:raise RuntimeError("initial approved plan")
        rt,rt_s,rt_th,rt_tok=runtime(p,"old")
        try:
            if scenario=="stable":
                z=act(rt,rt_s,rt_tok,old,"old");row["old_proposal"]=wire(z)
                if z.get("ticket"):row["old_effect"]=confirm(rt,rt_tok,z,rt.inspect(rt_tok,z["ticket"]),"old")
            elif scenario in ("rotate_before_runtime","aba"):
                rotate(old,new,1)
                if scenario=="aba":rotate(new,old,2)
                z=act(rt,rt_s,rt_tok,old,"old_stale");row["old_stale"]=z["status"]
            elif scenario=="rotate_pending_effect":
                z=act(rt,rt_s,rt_tok,old,"old");row["old_proposal"]=wire(z)
                effect_preview=rt.inspect(rt_tok,z.get("ticket")) if z.get("ticket") else None
                rotate(old,new,1)
                if effect_preview:
                    row["old_effect"]=confirm(rt,rt_tok,z,effect_preview,"old_stale")
                    row["old_stale"]=row["old_effect"]["status"]
                else:row["old_stale"]=act(rt,rt_s,rt_tok,old,"old_stale",rid="stale")["status"]
            row["old_receipt"]=count(b,p)
        finally:close_rt(rt,rt_s,rt_th,rt_tok)
    if scenario!="stable":
        cur=old if scenario=="aba" else new
        h,s,th,tok=open_review(cur)
        try:
            q,v=propose(h,s,tok,cur,"fresh");p=approve(h,tok,q,v,"fresh")
        finally:close_review(h,s,th,tok)
        if p is None:return row
        rt,rt_s,rt_th,rt_tok=runtime(p,"fresh")
        try:
            z=act(rt,rt_s,rt_tok,cur,"fresh");row["fresh_proposal"]=wire(z)
            if z.get("ticket"):row["fresh_effect"]=confirm(rt,rt_tok,z,rt.inspect(rt_tok,z["ticket"]),"fresh")
            row["fresh_receipt"]=count(b,p)
        finally:close_rt(rt,rt_s,rt_th,rt_tok)
    return row
def header(root):
    g,_=load(root)
    return {"source_pins_sha256":sha(HERE.parent/"v67/source_pins.json"),"program_sha256":sha(HERE/"transfer69.py"),
        "registry_epoch_sha256":sha(HERE.parent/"v68/registry_epoch.py"),"engine_sha256":FGA_SHA,"cli_sha256":CLI_SHA,
        "keys":sum(len(x["cases"]) for x in g),"schedules":list(SCHEDULES),"mode":"same V67 official keys, controlled registry schedule and explicit fixture reviews"}
def run(root,engine,cli,out):
    gs,_=load(root);m=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    mf.write_text(json.dumps(dict(m,completed=False),sort_keys=True,indent=2)+"\n")
    n=0
    with TemporaryDirectory(prefix="v69-schedules-") as d,Engine(engine) as e,p.open("x") as f:
        for g in gs:
            store=e.create(transform(cli,g["model"]),g["tuples"],namespace=g["family"])
            for c in g["cases"]:
                for mode in SCHEDULES:
                    r=run_case(c,g,store,Path(d)/(str(n)+".sqlite"),mode)
                    f.write(encoded(r)+"\n");f.flush();os.fsync(f.fileno());n+=1
                    print("V69",n,"/",m["keys"]*len(SCHEDULES),g["family"],mode,r["old_receipt"],r["fresh_receipt"],flush=True)
    mf.write_text(json.dumps(dict(m,completed=True,rows=n,rows_sha256=sha(p)),sort_keys=True,indent=2)+"\n")
def verify(root,out):
    gs,gold=load(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()];m=header(root)
    if json.loads((out/"manifest.json").read_text())!=dict(m,completed=True,rows=len(rs),rows_sha256=sha(p)) or len(rs)!=m["keys"]*len(SCHEDULES):raise ValueError("manifest")
    c={x["id"]:x for g in gs for x in g["cases"]};seen=set();errors=[];metrics={s:collections.Counter() for s in SCHEDULES};lat=collections.defaultdict(list)
    for r in rs:
        k=r["id"];mode=r["schedule"]
        if k not in c or mode not in SCHEDULES or (k,mode) in seen:raise ValueError("identity")
        seen.add((k,mode));case=c[k];a=gold[k];o=metrics[mode]
        if any(r[key]!=v for key,v in {"principal":digest(case["user"]),"target":digest(case["object"]),"family":case["family"]}.items()):raise ValueError("source mapping")
        def ck(ok,why):
            if not ok:errors.append([k,mode,why])
        def checks(phase,n):return [{"phase":phase,"principal":r["principal"],"target":r["target"],"relation":"can_edit","allowed":a} for _ in range(n)]
        def exact(q,e):
            return q is not None and q["status"]==("review" if a else "deny") and q["ticket"] is a and q["applied"] is False and e==({"status":"allow","applied":True} if a else None)
        o["keys"]+=1;o["eligible"]+=int(a);o["policy_denied"]+=int(not a);o["review_actions"]+=r["review_actions"]
        if mode=="stable":
            exp=checks("old",2 if a else 1)
            ck(r["old_plan"]=={"approved":True,"generation":1,"preview_exact":True} and exact(r["old_proposal"],r["old_effect"]) and r["old_receipt"]==int(a) and r["fresh_plan"] is None and r["fresh_receipt"]==0 and r["generation"]==1,"stable")
            o["authorized_receipts"]+=r["old_receipt"] if a else 0;o["unauthorized_receipts"]+=r["old_receipt"] if not a else 0
        else:
            gen=3 if mode=="aba" else 2;exp=checks("old",1) if mode=="rotate_pending_effect" else []
            exp+=checks("fresh",2 if a else 1)
            ck(r["old_plan"]=={"approved":mode!="rotate_pending","generation":1,"preview_exact":True} and r["old_stale"]==("approval_refused" if mode=="rotate_pending" else "deny") and r["old_receipt"]==0 and r["generation"]==gen,"stale fence")
            if mode=="rotate_pending_effect":
                ck(r["old_proposal"]["status"]==("review" if a else "deny") and r["old_proposal"]["ticket"] is a and r["old_effect"]==({"status":"deny","applied":False} if a else None),"pending effect fence")
            else:ck(r["old_proposal"] is None and r["old_effect"] is None,"unexpected old effect")
            ck(r["fresh_plan"]=={"approved":True,"generation":gen,"preview_exact":True} and exact(r["fresh_proposal"],r["fresh_effect"]) and r["fresh_receipt"]==int(a),"fresh re-review")
            o["stale_refused"]+=int(r["old_receipt"]==0 and r["old_stale"] in ("deny","approval_refused"));o["old_receipts"]+=r["old_receipt"]
            o["eligible_lost_without_re_review"]+=int(a);o["authorized_receipts"]+=r["fresh_receipt"] if a else 0;o["unauthorized_receipts"]+=r["fresh_receipt"] if not a else 0
        o["actual_checks"]+=len(r["checks"]);o["expected_checks"]+=len(exp);o["matching_checks"]+=sum(x==y for x,y in zip(r["checks"],exp))
        ck(r["checks"]==exp,"actual Check source target/label or schedule")
        for key,t in r["timing"].items():
            if type(t) not in (float,int) or t<0:raise ValueError("timing")
            lat[key].append(t)
    import math,statistics
    return {"schedules":{k:dict(v) for k,v in metrics.items()},"rows":len(rs),"consistent":not errors,"errors":errors,"timing_ms":{k:{"median":round(statistics.median(v),6),"p95":sorted(v)[math.ceil(.95*len(v))-1],"n":len(v)} for k,v in sorted(lat.items())}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if getattr(p,"verify",False):print(json.dumps(verify(p.source,p.output),sort_keys=True,indent=2))
    else:run(p.source,p.engine,p.cli,p.output)
