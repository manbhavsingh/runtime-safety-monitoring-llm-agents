"""Paired actual policy revocation transfer across V93 source cohort."""
import argparse,collections,hashlib,json,math,os,subprocess,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v92","v95"):sys.path.insert(0,str(HERE.parent/v))
from official_policy import transform
import native92 as unguarded
import guarded95 as guarded
from native92 import native,ContextPlan
from review_http import refusal
from policy_authority import Binding
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server
from demo79 import SCHEMA,KEY,VALUE,start,stop,actor
SCHEDULES=("unguarded_stable","guarded_stable","unguarded_revoked","guarded_revoked","guarded_postcheck_revoked","guarded_unavailable")
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(root):
    root=Path(root);pins=json.loads((HERE/"source_pins.json").read_text())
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
    d.mkdir(parents=True);clock=[1000];arm="unguarded" if mode.startswith("unguarded") else "guarded";m=unguarded if arm=="unguarded" else guarded
    issuer,canceller,receipt=[Ed25519PrivateKey.generate() for _ in range(3)]
    def reopen():return m.Broker(d/"broker.sqlite",Authority.from_store(store),provider="fictional-v96",provider_key=KEY,provider_resources={c["object"]:"doc-a"},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt.public_key())
    def reopen_provider():
        kw={"store":store,"policy_resources":{"doc-a":c["object"]}} if arm=="guarded" else {}
        return m.Provider(d/"provider.sqlite",provider="fictional-v96",issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt,clock_ms=lambda:clock[0],**kw)
    b=reopen();assert b.initialize_authority();res=Resource(g["family"],"r-"+digest(c["object"])[:22],c["object"])
    r=Resolver.from_schema("document.update",SCHEMA,(("alpha",res),));assert b.initialize_registry(r)==1
    row={"id":c["id"],"family":g["family"],"principal":digest(c["user"]),"target":digest(c["object"]),"schedule":mode,"arm":arm,"host_checks":[],"provider_checks":[],"revocation_diagnostics":[],"revoked":False,"reviews":0,"observations":0,"preflight_refused":False,"clarification":False,"plan":False,"exact_ticket":False,"source_review":False,"dispatch":None,"history":None,"verified_history":False,"provider_before":1,"provider_after":None,"raw_marker_absent":None,"elapsed_ms":None}
    def count(co):
        old=co.check
        def checked(binding):
            ans=old(binding);row["host_checks"].append({"principal":digest(binding.user),"target":digest(binding.object),"relation":binding.relation,"allowed":ans});return ans
        co.check=checked;return co
    co=count(PinnedCoordinator(store,b))
    class Host(m.Host):
        def _build(self,contract,p):
            v=super()._build(contract,p)
            if type(v) is not ContextPlan:return v
            if self.b.observation_metadata(v) is None:return refusal(403,"preflight_not_permitted")
            try:a=co.check(Binding(p.namespace,p.user,v.inner.tool.resource.object,"can_edit","write"))
            except Exception:a=None
            finally:self.b.clear_observation()
            if a is False:return refusal(403,"preflight_not_permitted")
            if a is not True:return refusal(503,"preflight_unavailable",None)
            if not self.b.context_current(v):return refusal(403,"preflight_not_permitted")
            return v
    h=Host(b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","provider.read"))),))
    p=Principal(g["family"],c["user"]);t=h.open_session(p);s=make_server(h);th=start(s)
    prov=reopen_provider();assert prov.seed("doc-a","initial");ps,pt=m.start(prov)
    start_ns=time.perf_counter_ns();rt=rs=tt=rtok=None
    def q(relation,op):return Binding(g["family"],c["user"],c["object"],relation,op)
    def revoke():
        store.delete(g["tuples"]);row["revoked"]=True
        for rel,op in (("can_view","read"),("can_edit","write")):
            row["revocation_diagnostics"].append({"relation":rel,"allowed":store.check(q(rel,op))})
    try:
        for k,v in (("target","alpha"),("value",VALUE)):
            f=b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0);assert h.attach_fact(f)
        x=m.fetch_native(b,co,p,res,ps.server_port,issuer,expected_version=0);row["observations"]=prov.observation_count
        if x is not None:assert h.attach_fact(x["fact"])
        q0=actor(s.server_port,t,{"function":"document.update"})
        if x is None:row["clarification"]=q0.get("missing")==["/expected_version"] and not q0.get("ticket")
        elif not q0.get("ticket"):row["preflight_refused"]=q0.get("reason")=="preflight_not_permitted"
        else:
            v=h.inspect(t,q0["ticket"]);row["source_review"]=v.preview["provider_observation"]["receipt_digest"]==native.digest(x["receipt"])
            plan=h.approve(t,q0["ticket"],fingerprint=v.fingerprint,confirmed=True);row["reviews"]+=1;row["plan"]=plan is not None;assert plan
            rt=m.Runtime(b,plan,co);rs=make_server(rt);tt=start(rs);rtok=rt.open_session();q0=actor(rs.server_port,rtok,{"function":"document.update","arguments":plan.preview["arguments"],"request_id":"one"})
            v=rt.inspect(rtok,q0["ticket"]);row["reviews"]+=1;assert rt.confirm(rtok,q0["ticket"],fingerprint=v.fingerprint,confirmed=True).applied
            hv=b.preview_handoff(plan);row["reviews"]+=1;assert b.confirm_handoff(plan,fingerprint=hv["fingerprint"],confirmed=True);rt.close(rtok)
            b2=reopen();co2=count(PinnedCoordinator(store,b2))
            cap=m.issue_native(b2,plan,co2,issuer) if arm=="unguarded" else m.issue_guarded(b2,plan,co2,issuer)
            row["exact_ticket"]=cap is not None;assert cap
            ticket=cap if arm=="unguarded" else cap["ticket"]
            if mode in ("unguarded_revoked","guarded_revoked"):revoke()
            if arm=="guarded":
                original=prov.policy_check
                def provider_check(binding):
                    actual=mode!="guarded_unavailable"
                    result=original(binding) if actual else None
                    row["provider_checks"].append({"principal":digest(binding.user),"target":digest(binding.object),"relation":binding.relation,"allowed":result,"actual":actual});return result
                prov.policy_check=provider_check
                if mode=="guarded_postcheck_revoked":prov.before_commit=revoke
            y=m.native_worker(ps.server_port,cap,VALUE,receipt.public_key()) if arm=="unguarded" else m.guarded_worker(ps.server_port,cap,VALUE,receipt.public_key());row["dispatch"]=y["status"]
            z=m.reconcile_native(b2,plan,ps.server_port) if arm=="unguarded" else m.reconcile_guarded(b2,plan,ps.server_port);row["history"]=z["status"]
            row["verified_history"]=native.verify_terminal(receipt.public_key(),ticket,z,"historical")
        row["provider_after"]=prov.state("doc-a")[0]
        row["raw_marker_absent"]=all(VALUE.encode() not in f.read_bytes() for f in d.glob("broker.sqlite*"));row["elapsed_ms"]=round((time.perf_counter_ns()-start_ns)/1e6,6)
        return row
    finally:
        if row["revoked"]:store.write(g["tuples"])
        if rt is not None and rtok is not None:rt.close(rtok)
        if rs is not None:stop(rs,tt)
        h.close_session(t);stop(s,th);m.stop(ps,pt)
def check(r,c,label):
    a,w=label;m=r["schedule"];both=a and w;arm="unguarded" if m.startswith("unguarded") else "guarded"
    commits=both and m in ("unguarded_stable","guarded_stable","unguarded_revoked","guarded_postcheck_revoked")
    revokes=both and m in ("unguarded_revoked","guarded_revoked","guarded_postcheck_revoked");errors=[]
    def ck(ok,msg):
        if not ok:errors.append(msg)
    p=digest(c["user"]);t=digest(c["object"])
    def q(rel,ans):return {"principal":p,"target":t,"relation":rel,"allowed":ans}
    h=[q("can_view",a)]
    if a:h.append(q("can_edit",w))
    if both:h.extend([q("can_edit",True),q("can_edit",True),q("can_view",True),q("can_edit",True)])
    provider=[]
    if both and arm=="guarded":
        if m=="guarded_revoked":provider=[{**q("can_view",False),"actual":True}]
        elif m=="guarded_unavailable":provider=[{**q("can_view",None),"actual":False}]
        else:provider=[{**q("can_view",True),"actual":True},{**q("can_edit",True),"actual":True}]
    ck(r["id"]==c["id"] and r["family"]==c["family"] and r["principal"]==p and r["target"]==t and r["arm"]==arm,"source")
    ck(r["host_checks"]==h and r["provider_checks"]==provider,"actual checks")
    ck(r["revoked"] is revokes and r["revocation_diagnostics"]==([{"relation":"can_view","allowed":False},{"relation":"can_edit","allowed":False}] if revokes else []),"actual revocation")
    ck(r["observations"]==int(a) and r["clarification"] is (not a) and r["preflight_refused"] is (a and not w) and r["plan"] is both and r["source_review"] is both and r["reviews"]==3*int(both) and r["exact_ticket"] is both,"reviews/issue")
    ck(r["provider_before"]==1 and r["provider_after"]==1+int(commits),"provider state")
    ck(r["dispatch"]==("committed" if commits else "deny" if both and m=="guarded_revoked" else "unknown" if both and m=="guarded_unavailable" else None),"dispatch")
    ck(r["history"]==("historical" if commits else "unknown" if both else None) and r["verified_history"] is commits,"verified history")
    ck(r["raw_marker_absent"] is True and type(r["elapsed_ms"]) in (float,int) and math.isfinite(r["elapsed_ms"]) and r["elapsed_ms"]>=0,"privacy/timing")
    return errors
def header(root):
    gs,_=load(root);return {"keys":sum(len(g["cases"]) for g in gs),"schedules":list(SCHEDULES),"source_pins_sha256":sha(HERE/"source_pins.json"),"code_sha256":sha(HERE/"transfer96.py"),"native_sha256":sha(HERE.parent/"v92/native92.py"),"guarded_sha256":sha(HERE.parent/"v95/guarded95.py"),"provider_sha256":sha(HERE.parent/"v94/guard94.py")}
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
                    print("V96",n,"/",h["keys"]*len(SCHEDULES),g["family"],m,row["observations"],row["dispatch"],row["provider_after"]-row["provider_before"],flush=True)
    mf.write_text(json.dumps(dict(h,completed=True,rows=n,rows_sha256=sha(p)),indent=2,sort_keys=True)+"\n")
def verify(root,out):
    gs,labels=load(root);cs={c["id"]:c for g in gs for c in g["cases"]};h=header(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()]
    if json.loads((out/"manifest.json").read_text())!=dict(h,completed=True,rows=len(rs),rows_sha256=sha(p)) or len(rs)!=h["keys"]*len(SCHEDULES):raise ValueError("manifest")
    seen=set();errors=[];metrics={m:collections.Counter() for m in SCHEDULES}
    for r in rs:
        i,m=r["id"],r["schedule"]
        if i not in cs or m not in SCHEDULES or (i,m) in seen:raise ValueError("coverage")
        seen.add((i,m));a,w=labels[i];errors.extend([i,m,x] for x in check(r,cs[i],(a,w)));o=metrics[m]
        both=a and w;effect=r["provider_after"]-1
        o["keys"]+=1;o["jointly_allowed"]+=int(both);o["initial_denied_effects"]+=effect if not both else 0
        o["eligible_effects"]+=effect if both else 0;o["revoked_effects"]+=effect if r["revoked"] else 0;o["actual_host_checks"]+=len(r["host_checks"]);o["actual_provider_checks"]+=sum(v["actual"] for v in r["provider_checks"]);o["actual_revocation_diagnostics"]+=len(r["revocation_diagnostics"])
        o["reviews"]+=r["reviews"];o["preflight_refusals"]+=int(r["preflight_refused"]);o["verified_commits"]+=int(r["verified_history"]);o["unknown_dispatch"]+=int(r["dispatch"]=="unknown");o["denied_dispatch"]+=int(r["dispatch"]=="deny")
    return {"consistent":not errors,"errors":errors,"rows":len(rs),"schedules":{k:dict(v) for k,v in metrics.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.output)
