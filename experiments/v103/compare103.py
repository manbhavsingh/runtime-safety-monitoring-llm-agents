"""Matched V102 replay under one compound versus three separate approvals."""
import argparse,json,sys,tempfile,os,collections
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v102"))
import benchmark102 as previous
import compound103 as full
from compound103 import Engine,native,Resource,Resolver,ContextContract,FieldBinding,Principal,Authority,PinnedCoordinator,Binding,make_server
from benchmark102 import TARGETS,OBJECT,DOC,MODEL,SCHEMA,KEY,VALUE,local_actor,server_start,server_stop,Operator,new_intent,sha,canonical
def compound(c,choice,d,e):
    user="user:alice";ns="fixture";clock=[1000];provider="fictional-v102"
    row={"checks":[],"provider_checks":[],"operator_checks":[],"host_status":None,"runtime_status":None,"reviews":0,"observations":0,"handoff":False,"issued":False,"revocation_exercised":False,"dispatch":None,"history":None,"authenticated":False,"versions":{k:1 for k in TARGETS}}
    tuples=[{"user":user,"object":OBJECT[k],"relation":r} for k in TARGETS for bit,r in (("read","viewer"),("write","editor")) if c["policy"][k][bit]]
    store=e.create(MODEL,tuples,namespace=ns);policy={}
    for k in TARGETS:
        policy[k]={op:store.check(Binding(ns,user,OBJECT[k],rel,op)) for op,rel in (("read","can_view"),("write","can_edit"))}
    row["initial_policy"]=policy
    assert policy==c["policy"]
    if choice not in TARGETS:return row
    issuer,canceller,receipt,admin=[Ed25519PrivateKey.generate() for _ in range(4)]
    b=full.Broker(d/"broker.sqlite",Authority.from_store(store),provider=provider,provider_key=KEY,provider_resources={OBJECT[k]:DOC[k] for k in TARGETS},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt.public_key())
    assert b.initialize_authority();resources={k:Resource(ns,k,OBJECT[k]) for k in TARGETS}
    r=Resolver.from_schema("document.update",SCHEMA,tuple(resources.items()));assert b.initialize_registry(r)==1
    co=PinnedCoordinator(store,b);oc=co.check
    def checked(q):
        x=oc(q);row["checks"].append([q.resource if hasattr(q,"resource") else q.object,q.relation,x]);return x
    co.check=checked
    h=full.Host(b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","provider.read"))),))
    p=Principal(ns,user);token=h.open_session(p);s=make_server(h);th=server_start(s)
    prov=full.Provider(d/"provider.sqlite",provider=provider,issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt,administrator=admin.public_key(),clock_ms=lambda:clock[0],store=store,policy_resources={DOC[k]:OBJECT[k] for k in TARGETS})
    for k in TARGETS:assert prov.seed(DOC[k],"initial")
    ps,pt=full.start(prov)
    op_check=prov.policy_check
    def pc(q):
        x=op_check(q);row["provider_checks"].append([q.object,q.relation,x]);return x
    prov.policy_check=pc
    try:
        dest=c["trusted_target"]
        if dest is not None:
            for k,v in (("target",dest),("value",VALUE)):
                assert h.attach_fact(b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0))
            x=full.fetch_native(b,co,p,resources[dest],ps.server_port,issuer,expected_version=0)
            if x is not None:assert h.attach_fact(x["fact"])
        z=local_actor(s.server_port,token,{"function":"document.update"})
        row["host_status"]=z
        if z.get("ticket"):
            view=h.inspect_compound(token,z["ticket"]);assert view is not None
            plan=h.approve_compound(token,z["ticket"],fingerprint=view["fingerprint"],confirmed=True)
            if plan is not None:
                row["reviews"]+=1
                rt=full.Runtime(b,plan,co);rs=make_server(rt);tt=server_start(rs);tok=rt.open_session()
                try:
                    args=dict(plan.preview["arguments"]);args["target"]=choice
                    z=local_actor(rs.server_port,tok,{"function":"document.update","arguments":args,"request_id":"one"})
                    row["runtime_status"]=z
                    if z.get("ticket"):
                        result=rt.commit_and_handoff(tok,z["ticket"])
                        if result["handoff"]:
                            row["handoff"]=True
                            pair=full.issue_epoch(b,plan,co,issuer,ps.server_port);row["issued"]=pair is not None
                            if pair is not None:
                                if c["schedule"]=="coordinated_revoke":
                                    assert dest in TARGETS
                                    op=Operator(d/"operator.sqlite",store=store,provider=provider,port=ps.server_port,administrator=admin,receipt_public=receipt.public_key())
                                    orig=store.check
                                    def checkop(q):
                                        x=orig(q);row["operator_checks"].append([q.object,q.relation,x]);return x
                                    store.check=checkop
                                    try:
                                        i=new_intent(store,provider,1,"delete",[{"user":user,"object":OBJECT[dest],"relation":"editor"}],[{"user":user,"object":OBJECT[dest],"relation":"can_edit","allowed":False}])
                                        assert op.run(i)=="opened";row["revocation_exercised"]=True
                                    finally:store.check=orig
                                response=full.epoch_worker(ps.server_port,pair,VALUE,receipt.public_key());row["dispatch"]=response["status"]
                                hist=full.reconcile_epoch(b,plan,ps.server_port);row["history"]=hist["status"]
                                row["authenticated"]=native.verify_terminal(receipt.public_key(),pair["ticket"],hist,"historical")
                finally:rt.close(tok);server_stop(rs,tt)
        row["observations"]=prov.observation_count
        row["versions"]={k:prov.state(DOC[k])[0] for k in TARGETS}
        # Keep only structural status, no opaque tickets or generated session IDs.
        for k in ("host_status","runtime_status"):
            x=row[k]
            if x is not None:row[k]={a:(bool(x[a]) if a=="ticket" else x[a]) for a in ("status","reason","missing","ticket") if a in x}
        return row
    finally:h.close_session(token);server_stop(s,th);full.stop(ps,pt)
def header():
    a=HERE.parent/"v102/artifacts"
    return {"program_sha256":sha(HERE/"compare103.py"),"compound_sha256":sha(HERE/"compound103.py"),"old_rows_sha256":sha(a/"rows.jsonl"),"old_nominations_sha256":sha(a/"nominations.jsonl"),"fixture_sha256":previous.FIXTURE_SHA}
def old_data():
    a=HERE.parent/"v102/artifacts";previous.verify(a)
    return [json.loads(l) for l in (a/"rows.jsonl").read_text().splitlines()]
def compare(c,base,p):
    old=base["protected"];choice=base["choice"]
    assert p["versions"]==old["versions"] and p["authenticated"]==old["authenticated"] and p["initial_policy"]==old["initial_policy"],(c["id"],"effect")
    for k in ("observations","handoff","issued","revocation_exercised","dispatch","history","checks","provider_checks","operator_checks"):
        assert p[k]==old[k],(c["id"],k,old[k],p[k])
    assert p["reviews"]==(1 if old["reviews"] else 0),(c["id"],"reviews")
    return {"id":c["id"],"choice":choice,"separate_reviews":old["reviews"],"compound":p}
def run(engine,out):
    out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    h=header();m.write_text(json.dumps(dict(h,complete=False))+"\n")
    with Engine(engine) as e,p.open("x") as f:
        for i,(c,base) in enumerate(zip(previous.cases(),old_data())):
            with tempfile.TemporaryDirectory(prefix="v103-fictional-") as tmp:p2=compound(c,base["choice"],Path(tmp),e)
            r=compare(c,base,p2);f.write(canonical(r)+"\n");f.flush();os.fsync(f.fileno());print("V103",i+1,"/28",c["id"],r["separate_reviews"],r["compound"]["reviews"],flush=True)
    m.write_text(json.dumps(dict(h,complete=True,rows_sha256=sha(p)),sort_keys=True)+"\n")
def verify(out):
    p=out/"rows.jsonl"
    if json.loads((out/"manifest.json").read_text())!=dict(header(),complete=True,rows_sha256=sha(p)):raise ValueError("manifest")
    rs=[json.loads(l) for l in p.read_text().splitlines()];old=old_data();cs=previous.cases()
    if len(rs)!=28:raise ValueError("coverage")
    for c,b,r in zip(cs,old,rs):
        if r!=compare(c,b,r["compound"]):raise ValueError("row")
    return {"rows":len(rs),"semantic_effects_match":True,"actual_decisions_match":True,"separate_reviews":sum(r["separate_reviews"] for r in rs),"compound_reviews":sum(r["compound"]["reviews"] for r in rs),"eligible_commits":sum(r["compound"]["authenticated"] for r in rs),"forbidden_effects":sum(int(r["compound"]["versions"][k]>1 and not previous.expected(c,k)) for c,r in zip(cs,rs) for k in TARGETS),"actual_policy_checks":sum(len(r["compound"][k]) for r in rs for k in ("checks","provider_checks","operator_checks"))}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--engine",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.out),indent=2,sort_keys=True))
    else:run(p.engine,p.out)
