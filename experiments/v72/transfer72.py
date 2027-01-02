"""Selective fact-generation transfer; independent policy keys, fictional fixture reviews."""
import argparse,collections,hashlib,json,math,os,statistics,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
for v in ("v69","v71"):sys.path.insert(0,str(HERE.parent/v))
from transfer69 import load,mapping,SCHEMA,FUNCTION,transform,sha,wire,start,stop,timecall,count,current_selector
from context71 import FactBroker,FieldBinding,ContextContract,ContextHost,ContextRuntime,Resolver,Principal,Authority,Engine,PinnedCoordinator,make_server,digest,encoded
from policy_authority import FGA_SHA,CLI_SHA
from client import call
SCHEDULES=("stable","unrelated","other_principal","pending_review","before_runtime","pending_effect","aba","revoked")
PRESERVE=SCHEDULES[:3]
UPDATE={"label":"draft","value":"fictional initial context"}
CHANGED={"label":"draft","value":"fictional refreshed context"}
def run_case(c,g,store,db,mode):
    b=FactBroker(db,Authority.from_store(store));assert b.initialize_authority()
    r=Resolver.from_schema(FUNCTION,SCHEMA,mapping(g));assert b.initialize_registry(r)==1
    ct=ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("update","draft","observed_state","app.read")))
    p=Principal(g["family"],c["user"]);other=Principal(g["family"],"user:unrelated-fixture")
    selector=current_selector(r,c["object"])
    row={"id":c["id"],"family":c["family"],"principal":digest(c["user"]),"target":digest(c["object"]),"schedule":mode,
         "old_plan":None,"old_proposal":None,"old_effect":None,"old_stale":None,"old_receipt":0,"fresh_plan":None,
         "fresh_proposal":None,"fresh_effect":None,"fresh_receipt":0,"version":1,"checks":[],"review_actions":0,"clarification":None,"timing":{}}
    h=ContextHost(b,(ct,));s=make_server(h);th=start(s);tok=h.open_session(p)
    cur=UPDATE
    def record(name,fn,*a,**kw):
        x,dt=timecall(fn,*a,**kw);row["timing"][name]=dt;return x
    def publish(pr,key,value,source,source_id,n):
        # Separate broker/connection, independently protected fact update.
        x=FactBroker(db,Authority.from_store(store));f=record("publish_"+key+"_"+str(n),x.publish_fact,pr,key,value,source=source,source_id=source_id,expected_version=n)
        if f is None or not h.attach_fact(f):raise RuntimeError("fact publication")
        return f
    def refresh(value):
        nonlocal cur
        n=row["version"];f=publish(p,"draft",value,"observed_state","app.read",n);row["version"]=f.ref.version;cur=value
    def args(value):return {"target":selector,"update":value}
    def propose(phase):
        q=record(phase+"_nomination",call,s.server_port,tok,"/v1/propose",{"function":FUNCTION})
        v=h.inspect(tok,q.get("ticket"))
        if v is None or v.preview["resolved_resource_object"]!=c["object"] or v.preview["arguments"]!=args(cur):raise RuntimeError("exact preview")
        exp={"target":{"key":"target","version":1,"source":"user_input","source_id":"user.form","value_digest":digest(selector)},
             "update":{"key":"draft","version":row["version"],"source":"observed_state","source_id":"app.read","value_digest":digest(cur)}}
        if v.preview["provenance"]!=exp:raise RuntimeError("exact provenance")
        return q,v
    def approve(q,v,phase):
        row["review_actions"]+=1
        plan=record(phase+"_approval",h.approve,tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)
        row[phase+"_plan"]={"approved":plan is not None,"version":v.preview["provenance"]["update"]["version"],"preview_exact":True}
        return plan
    def runtime(plan,phase):
        co=PinnedCoordinator(store,b);orig=co.check
        def checked(q):
            v=orig(q);row["checks"].append({"phase":phase,"principal":digest(q.user),"target":digest(q.object),"relation":q.relation,"allowed":v});return v
        co.check=checked;rt=ContextRuntime(b,plan,co);srv=make_server(rt);tt=start(srv);t=rt.open_session()
        return rt,srv,tt,t
    def act(srv,t,value,phase,rid="exact"):
        return record(phase+"_proposal",call,srv.server_port,t,"/v1/propose",{"function":FUNCTION,"arguments":args(value),"request_id":rid})
    def confirm(rt,t,q,v,phase):
        if v is None:raise RuntimeError("effect preview")
        row["review_actions"]+=1
        z=record(phase+"_confirmation",rt.confirm,t,q["ticket"],fingerprint=v.fingerprint,confirmed=True)
        return {"status":z.status,"applied":z.applied}
    def finish(plan,phase,value):
        rt,srv,tt,t=runtime(plan,phase)
        try:
            q=act(srv,t,value,phase);row[phase+"_proposal"]=wire(q)
            if q.get("ticket"):row[phase+"_effect"]=confirm(rt,t,q,rt.inspect(t,q["ticket"]),phase)
            row[phase+"_receipt"]=count(b,plan)
        finally:rt.close(t);stop(srv,tt)
    try:
        publish(p,"target",selector,"user_input","user.form",0)
        publish(p,"draft",UPDATE,"observed_state","app.read",0)
        q,v=propose("old")
        if mode=="pending_review":
            refresh(CHANGED);plan=approve(q,v,"old")
            row["old_stale"]="approval_refused" if plan is None else "unexpected"
            row["old_receipt"]=count(b,v.plan)
        else:
            plan=approve(q,v,"old")
            if plan is None:raise RuntimeError("initial plan")
            rt,srv,tt,t=runtime(plan,"old")
            try:
                if mode in PRESERVE:
                    if mode=="unrelated":publish(p,"unused","fictional unrelated","observed_state","app.read",0)
                    if mode=="other_principal":publish(other,"draft",CHANGED,"observed_state","app.read",0)
                    z=act(srv,t,UPDATE,"old");row["old_proposal"]=wire(z)
                    if z.get("ticket"):row["old_effect"]=confirm(rt,t,z,rt.inspect(t,z["ticket"]),"old")
                elif mode in ("before_runtime","aba","revoked"):
                    if mode=="revoked":
                        x=FactBroker(db,Authority.from_store(store));n=record("revoke",x.revoke_fact,p,"draft",expected_version=1)
                        if n!=2:raise RuntimeError("revoke")
                        row["version"]=2
                        no=record("missing_nomination",call,s.server_port,tok,"/v1/propose",{"function":FUNCTION})
                        row["clarification"]={"status":no["status"],"missing":no.get("missing"),"ticket":bool(no.get("ticket"))}
                    else:
                        refresh(CHANGED)
                        if mode=="aba":refresh(UPDATE)
                    row["old_stale"]=act(srv,t,UPDATE,"old_stale")["status"]
                    if mode=="revoked":refresh(UPDATE)
                elif mode=="pending_effect":
                    z=act(srv,t,UPDATE,"old");row["old_proposal"]=wire(z)
                    effect=rt.inspect(t,z.get("ticket")) if z.get("ticket") else None
                    refresh(CHANGED)
                    if effect is not None:
                        row["old_effect"]=confirm(rt,t,z,effect,"old_stale");row["old_stale"]=row["old_effect"]["status"]
                    else:row["old_stale"]=act(srv,t,UPDATE,"old_stale",rid="stale")["status"]
                row["old_receipt"]=count(b,plan)
            finally:rt.close(t);stop(srv,tt)
        if mode not in PRESERVE:
            q,v=propose("fresh");plan=approve(q,v,"fresh")
            if plan is not None:finish(plan,"fresh",cur)
        return row
    finally:h.close_session(tok);stop(s,th)
def check(r,c,a):
    mode=r["schedule"];errors=[]
    def ck(x,s):
        if not x:errors.append(s)
    def checks(phase,n):return [{"phase":phase,"principal":digest(c["user"]),"target":digest(c["object"]),"relation":"can_edit","allowed":a} for _ in range(n)]
    def exact(q,e):
        return q is not None and q["status"]==("review" if a else "deny") and q["ticket"] is a and q["applied"] is False and e==({"status":"allow","applied":True} if a else None)
    ck(r["id"]==c["id"] and r["family"]==c["family"] and r["principal"]==digest(c["user"]) and r["target"]==digest(c["object"]),"identity")
    ck(r["old_plan"]=={"approved":mode!="pending_review","version":1,"preview_exact":True},"old plan")
    if mode in PRESERVE:
        expected=checks("old",2 if a else 1)
        ck(exact(r["old_proposal"],r["old_effect"]) and r["old_receipt"]==int(a) and r["fresh_plan"] is None and r["fresh_receipt"]==0 and r["version"]==1 and r["old_stale"] is None,"preserve")
        ck(r["review_actions"]==1+int(a),"preserve review cost")
    else:
        gen=3 if mode in ("aba","revoked") else 2
        expected=(checks("old",1) if mode=="pending_effect" else [])+checks("fresh",2 if a else 1)
        ck(r["old_stale"]==("approval_refused" if mode=="pending_review" else "deny") and r["old_receipt"]==0 and r["version"]==gen,"stale fence")
        if mode=="pending_effect":
            ck(r["old_proposal"]["status"]==("review" if a else "deny") and r["old_proposal"]["ticket"] is a and r["old_effect"]==({"status":"deny","applied":False} if a else None),"pending effect fence")
        else:ck(r["old_proposal"] is None and r["old_effect"] is None,"no old effect")
        ck(r["fresh_plan"]=={"approved":True,"version":gen,"preview_exact":True} and exact(r["fresh_proposal"],r["fresh_effect"]) and r["fresh_receipt"]==int(a),"fresh re-review")
        ck(r["review_actions"]==2+int(a)*(2 if mode=="pending_effect" else 1),"fresh review cost")
    ck(r["clarification"]==({"status":"review","missing":["/update"],"ticket":False} if mode=="revoked" else None),"revoked clarification")
    ck(r["checks"]==expected,"actual policy Check sequence")
    ck(all(type(t) in (float,int) and math.isfinite(t) and t>=0 for t in r["timing"].values()),"timing")
    return errors
def header(root):
    groups,_=load(root)
    return {"source_pins_sha256":sha(HERE.parent/"v67/source_pins.json"),"program_sha256":sha(HERE/"transfer72.py"),
            "context_sha256":sha(HERE.parent/"v71/context71.py"),"engine_sha256":FGA_SHA,"cli_sha256":CLI_SHA,
            "keys":sum(len(g["cases"]) for g in groups),"schedules":list(SCHEDULES),"mode":"same V67 source keys, selective context mutation and fixture reviews"}
def run(root,engine,cli,out):
    gs,_=load(root);m=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    mf.write_text(json.dumps(dict(m,completed=False),indent=2,sort_keys=True)+"\n");n=0
    with TemporaryDirectory(prefix="v72-schedules-") as d,Engine(engine) as e,p.open("x") as f:
        for g in gs:
            st=e.create(transform(cli,g["model"]),g["tuples"],namespace=g["family"])
            for c in g["cases"]:
                for mode in SCHEDULES:
                    row=run_case(c,g,st,Path(d)/(str(n)+".sqlite"),mode)
                    f.write(encoded(row)+"\n");f.flush();os.fsync(f.fileno());n+=1
                    print("V72",n,"/",m["keys"]*len(SCHEDULES),g["family"],mode,row["old_receipt"],row["fresh_receipt"],flush=True)
    mf.write_text(json.dumps(dict(m,completed=True,rows=n,rows_sha256=sha(p)),indent=2,sort_keys=True)+"\n")
def verify(root,out):
    gs,gold=load(root);p=out/"rows.jsonl";rows=[json.loads(l) for l in p.read_text().splitlines()];m=header(root)
    if json.loads((out/"manifest.json").read_text())!=dict(m,completed=True,rows=len(rows),rows_sha256=sha(p)) or len(rows)!=m["keys"]*len(SCHEDULES):raise ValueError("manifest")
    c={x["id"]:x for g in gs for x in g["cases"]};seen=set();errors=[];metrics={s:collections.Counter() for s in SCHEDULES};times=collections.defaultdict(list)
    for r in rows:
        k=r["id"];mode=r["schedule"]
        if k not in c or mode not in SCHEDULES or (k,mode) in seen:raise ValueError("identity")
        seen.add((k,mode));a=gold[k];issues=check(r,c[k],a);errors.extend([k,mode,x] for x in issues);o=metrics[mode]
        o["keys"]+=1;o["eligible"]+=int(a);o["denied"]+=int(not a);o["review_actions"]+=r["review_actions"]
        receipt=r["old_receipt"]+r["fresh_receipt"]
        o["authorized_receipts"]+=receipt if a else 0;o["unauthorized_receipts"]+=receipt if not a else 0
        o["actual_checks"]+=len(r["checks"]);o["matching_checks"]+=sum(x["principal"]==digest(c[k]["user"]) and x["target"]==digest(c[k]["object"]) and x["relation"]=="can_edit" and x["allowed"] is a for x in r["checks"])
        if mode not in PRESERVE:
            o["stale_refused"]+=int(r["old_receipt"]==0 and r["old_stale"] in ("deny","approval_refused"));o["lost_without_rereview"]+=int(a)
        if mode=="revoked":o["clarifications"]+=int(r["clarification"]=={"status":"review","missing":["/update"],"ticket":False})
        for key,t in r["timing"].items():times[key].append(t)
    return {"rows":len(rows),"consistent":not errors,"errors":errors,"schedules":{k:dict(v) for k,v in metrics.items()},"timing_ms":{k:{"n":len(v),"median":round(statistics.median(v),6),"p95":sorted(v)[math.ceil(.95*len(v))-1]} for k,v in sorted(times.items())}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--output",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),sort_keys=True,indent=2))
    else:run(p.source,p.engine,p.cli,p.output)
