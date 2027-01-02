"""Compound epoch-bound consent: paired V100 official-policy schedules."""
import argparse,collections,hashlib,json,math,os,subprocess,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
import yaml
HERE=Path(__file__).resolve().parent
for v in ("v21","v99","v98"):sys.path.insert(0,str(HERE.parent/v))
from official_policy import transform
import compound103 as full
from integrated99 import native,epoch,ContextPlan
from operator98 import Operator,new_intent
from review_http import refusal
from policy_authority import Binding
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server
from demo79 import SCHEMA,KEY,VALUE,start,stop,actor
SCHEDULES=("stable","coordinated_revoke_restore","lost_mutation_restore","out_of_band_residual")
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
    d.mkdir(parents=True);clock=[1000]
    issuer,canceller,receipt,admin=[Ed25519PrivateKey.generate() for _ in range(4)]
    def reopen():return full.Broker(d/"broker.sqlite",Authority.from_store(store),provider="fictional-v103",provider_key=KEY,provider_resources={c["object"]:"doc-a"},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt.public_key())
    b=reopen();assert b.initialize_authority();res=Resource(g["family"],"r-"+digest(c["object"])[:22],c["object"])
    r=Resolver.from_schema("document.update",SCHEMA,(("alpha",res),));assert b.initialize_registry(r)==1
    row={"id":c["id"],"family":g["family"],"principal":digest(c["user"]),"target":digest(c["object"]),"schedule":mode,"host_checks":[],"provider_checks":[],"operator_checks":[],"residual_diagnostics":[],"reviews":0,"observations":0,"preflight_refused":False,"clarification":False,"plan":False,"old_mint_refused":False,"old_dispatch":None,"old_after_restore":None,"fresh_dispatch":None,"old_history":None,"fresh_history":None,"verified_old":False,"verified_fresh":False,"provider_before":1,"old_after":None,"provider_after":None,"old_epoch":None,"fresh_epoch":None,"mutation_unknown":False,"resume_blocked":False,"restored":False,"raw_marker_absent":None,"elapsed_ms":None}
    def q(rel,op):return Binding(g["family"],c["user"],c["object"],rel,op)
    def item(binding,result):return {"principal":digest(binding.user),"target":digest(binding.object),"relation":binding.relation,"allowed":result}
    def count(co):
        old=co.check
        def checked(binding):
            ans=old(binding);row["host_checks"].append(item(binding,ans));return ans
        co.check=checked;return co
    co=count(PinnedCoordinator(store,b))
    class Host(full.Host):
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
    p=Principal(g["family"],c["user"]);token=h.open_session(p);s=make_server(h);th=start(s)
    prov=full.Provider(d/"provider.sqlite",provider="fictional-v103",issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt,administrator=admin.public_key(),clock_ms=lambda:clock[0],store=store,policy_resources={"doc-a":c["object"]})
    assert prov.seed("doc-a","initial");ps,pt=full.start(prov)
    original=prov.policy_check
    def provider_check(binding):
        ans=original(binding);row["provider_checks"].append(item(binding,ans));return ans
    prov.policy_check=provider_check
    deleted=False;start_ns=time.perf_counter_ns()
    def prepared(expected):
        x=full.fetch_native(b,co,p,res,ps.server_port,issuer,expected_version=expected);row["observations"]=prov.observation_count
        if x is not None:assert h.attach_fact(x["fact"])
        z=actor(s.server_port,token,{"function":"document.update"})
        if x is None:
            row["clarification"]=z.get("missing")==["/expected_version"] and not z.get("ticket");return None,None
        if not z.get("ticket"):
            row["preflight_refused"]=z.get("reason")=="preflight_not_permitted";return None,None
        v=h.inspect_compound(token,z["ticket"]);assert v["provider_observation"]["receipt_digest"]==native.digest(x["receipt"])
        assert v["provider_observation"]["provider_epoch"]==x["receipt"]["provider_epoch"]
        plan=h.approve_compound(token,z["ticket"],fingerprint=v["fingerprint"],confirmed=True);row["reviews"]+=1;assert plan
        rt=full.Runtime(b,plan,co);rs=make_server(rt);tt=start(rs);tok=rt.open_session()
        try:
            z=actor(rs.server_port,tok,{"function":"document.update","arguments":plan.preview["arguments"],"request_id":"one"})
            assert rt.commit_and_handoff(tok,z["ticket"])=={"local":"intent_committed","handoff":True}
        finally:rt.close(tok);stop(rs,tt)
        return plan,x["receipt"]["provider_epoch"]
    def dispatch(pair):return full.epoch_worker(ps.server_port,pair,VALUE,receipt.public_key())["status"]
    def history(plan,pair):
        y=full.reconcile_epoch(b,plan,ps.server_port)
        return y["status"],native.verify_terminal(receipt.public_key(),pair["ticket"],y,"historical")
    def current(e,o):
        x=epoch.status_http(ps.server_port);return epoch.verify_status(receipt.public_key(),"fictional-v103",x,e,o)
    def operator_intent(method,n):
        expected=method=="write"
        return new_intent(store,"fictional-v103",n,method,g["tuples"],[{"user":c["user"],"object":c["object"],"relation":rel,"allowed":expected} for rel in ("can_view","can_edit")])
    orig_store_check=store.check;orig_delete=store.delete
    def operator_check(binding):
        ans=orig_store_check(binding);row["operator_checks"].append(item(binding,ans));return ans
    def mutate(op,i,quiescent=False):
        store.check=operator_check
        try:return op.run(i,quiescent=quiescent)
        finally:store.check=orig_store_check
    try:
        for k,v in (("target","alpha"),("value",VALUE)):assert h.attach_fact(b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0))
        plan,oe=prepared(0);row["plan"]=plan is not None;row["old_epoch"]=oe
        if plan is not None:
            pair=full.issue_epoch(b,plan,co,issuer,ps.server_port);assert pair
            if mode in ("coordinated_revoke_restore","lost_mutation_restore"):
                op=Operator(d/"operator.sqlite",store=store,provider="fictional-v103",port=ps.server_port,administrator=admin,receipt_public=receipt.public_key())
                i=operator_intent("delete",1)
                if mode=="lost_mutation_restore":
                    def lost(tuples):
                        nonlocal deleted
                        orig_delete(tuples);deleted=True;raise RuntimeError("fictional lost mutation response")
                    store.delete=lost
                    try:row["mutation_unknown"]=mutate(op,i)=="unknown"
                    finally:store.delete=orig_delete
                    assert current(2,False)
                    row["old_dispatch"]=dispatch(pair);row["resume_blocked"]=mutate(op,i)=="blocked";assert current(2,False)
                    assert mutate(op,i,quiescent=True)=="opened"
                else:
                    assert mutate(op,i)=="opened";deleted=True
                    row["old_dispatch"]=dispatch(pair)
                assert current(2,True)
                row["old_after"]=prov.state("doc-a")[0];row["old_history"],row["verified_old"]=history(plan,pair)
                j=operator_intent("write",2);assert mutate(op,j)=="opened";deleted=False;row["restored"]=True;assert current(3,True)
                row["old_after_restore"]=dispatch(pair);row["old_mint_refused"]=full.issue_epoch(b,plan,co,issuer,ps.server_port) is None
                new,ne=prepared(1);assert new;row["fresh_epoch"]=ne
                pair2=full.issue_epoch(b,new,co,issuer,ps.server_port);assert pair2
                row["fresh_dispatch"]=dispatch(pair2);row["fresh_history"],row["verified_fresh"]=history(new,pair2)
            else:
                if mode=="out_of_band_residual":
                    def residual():
                        nonlocal deleted
                        orig_delete(g["tuples"]);deleted=True
                        for rel,op in (("can_view","read"),("can_edit","write")):row["residual_diagnostics"].append(item(q(rel,op),orig_store_check(q(rel,op))))
                    prov.before_commit=residual
                row["old_dispatch"]=dispatch(pair);row["old_after"]=prov.state("doc-a")[0];row["old_history"],row["verified_old"]=history(plan,pair)
        if row["old_after"] is None:row["old_after"]=1
        row["provider_after"]=prov.state("doc-a")[0];row["raw_marker_absent"]=all(VALUE.encode() not in f.read_bytes() for f in d.glob("broker.sqlite*"));row["elapsed_ms"]=round((time.perf_counter_ns()-start_ns)/1e6,6)
        return row
    finally:
        store.check=orig_store_check;store.delete=orig_delete
        if deleted:store.write(g["tuples"])
        h.close_session(token);stop(s,th);full.stop(ps,pt)
def check(r,c,label):
    a,w=label;m=r["schedule"];both=a and w;coord=both and m in ("coordinated_revoke_restore","lost_mutation_restore");residual=both and m=="out_of_band_residual";old=both and not coord;errors=[]
    def ck(ok,msg):
        if not ok:errors.append(msg)
    p=digest(c["user"]);t=digest(c["object"])
    def q(rel,ans):return {"principal":p,"target":t,"relation":rel,"allowed":ans}
    h=[q("can_view",a)]
    if a:h.append(q("can_edit",w))
    full_h=[q("can_view",True),q("can_edit",True),q("can_edit",True),q("can_edit",True),q("can_view",True),q("can_edit",True)]
    if both:h.extend(full_h[2:])
    if coord:h.extend([q("can_view",True),q("can_edit",True)]+full_h) # failed stale mint performs actual checks, then fresh workflow
    provider=[q("can_view",True),q("can_edit",True)] if both else []
    # Operator assertion list is sorted by canonical JSON, can_edit before can_view.
    operator=[q("can_edit",False),q("can_view",False),q("can_edit",True),q("can_view",True)] if coord else []
    ck(r["id"]==c["id"] and r["family"]==c["family"] and r["principal"]==p and r["target"]==t,"source")
    ck(r["host_checks"]==h and r["provider_checks"]==provider and r["operator_checks"]==operator and r["residual_diagnostics"]==([q("can_view",False),q("can_edit",False)] if residual else []),"actual checks")
    ck(r["observations"]==int(a)+int(coord) and r["clarification"] is (not a) and r["preflight_refused"] is (a and not w) and r["plan"] is both and r["reviews"]==int(both)+int(coord) and r["old_epoch"]==(1 if both else None) and r["fresh_epoch"]==(3 if coord else None),"exact review/epoch")
    ck(r["provider_before"]==1 and r["old_after"]==1+int(old) and r["provider_after"]==1+int(both),"actual effects")
    ck(r["old_dispatch"]==("committed" if old else "deny" if coord else None) and r["old_after_restore"]==("deny" if coord else None) and r["old_mint_refused"] is coord and r["fresh_dispatch"]==("committed" if coord else None),"dispatch")
    ck(r["old_history"]==("historical" if old else "unknown" if coord else None) and r["verified_old"] is old and r["fresh_history"]==("historical" if coord else None) and r["verified_fresh"] is coord,"history")
    ck(r["mutation_unknown"] is (both and m=="lost_mutation_restore") and r["resume_blocked"] is (both and m=="lost_mutation_restore") and r["restored"] is coord,"mutation recovery")
    ck(r["raw_marker_absent"] is True and type(r["elapsed_ms"]) in (float,int) and math.isfinite(r["elapsed_ms"]) and r["elapsed_ms"]>=0,"privacy/timing")
    return errors
def header(root):
    gs,_=load(root);return {"keys":sum(len(g["cases"]) for g in gs),"schedules":list(SCHEDULES),"source_pins_sha256":sha(HERE/"source_pins.json"),"code_sha256":sha(HERE/"transfer103.py"),"integrated_sha256":sha(HERE.parent/"v99/integrated99.py"),"compound_sha256":sha(HERE/"compound103.py"),"provider_sha256":sha(HERE.parent/"v97/epoch97.py"),"operator_sha256":sha(HERE.parent/"v98/operator98.py")}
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
                    print("V103-transfer",n,"/",h["keys"]*len(SCHEDULES),g["family"],m,row["observations"],row["old_dispatch"],row["fresh_dispatch"],row["provider_after"]-row["provider_before"],flush=True)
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
        o["old_effects"]+=r["old_after"]-1;o["fresh_effects"]+=r["provider_after"]-r["old_after"];o["actual_host_checks"]+=len(r["host_checks"]);o["actual_provider_checks"]+=len(r["provider_checks"]);o["actual_operator_checks"]+=len(r["operator_checks"]);o["actual_residual_diagnostics"]+=len(r["residual_diagnostics"])
        o["reviews"]+=r["reviews"];o["preflight_refusals"]+=int(r["preflight_refused"]);o["verified_old_commits"]+=int(r["verified_old"]);o["verified_fresh_commits"]+=int(r["verified_fresh"]);o["old_after_restore_denied"]+=int(r["old_after_restore"]=="deny");o["old_mint_refused"]+=int(r["old_mint_refused"]);o["lost_mutation_blocked"]+=int(r["mutation_unknown"] and r["resume_blocked"])
    import gzip
    old_path=HERE.parent/"v100/artifacts/rows.jsonl.gz"
    old_rows=[json.loads(l) for l in gzip.decompress(old_path.read_bytes()).splitlines()]
    if sha(old_path)!="c77084bf634ccf3567eeb7e95de74a8ce4d19b52d752aba0335e7865832d7e68" or len(old_rows)!=len(rs):raise ValueError("paired frozen V100")
    def semantic(r):return {k:v for k,v in r.items() if k not in ("reviews","elapsed_ms")}
    same=sum(semantic(a)==semantic(b) for a,b in zip(rs,old_rows))
    if same!=len(rs):errors.append(["paired_semantic_mismatch",same])
    return {"consistent":not errors,"errors":errors,"rows":len(rs),"paired_semantic_identical":same,"prior_reviews":sum(r["reviews"] for r in old_rows),"new_reviews":sum(r["reviews"] for r in rs),"schedules":{k:dict(v) for k,v in metrics.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.output)
