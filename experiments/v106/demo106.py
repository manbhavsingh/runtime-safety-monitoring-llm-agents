"""Interactive fictional V103 replay; no external services or new inference."""
import argparse,json,sys,tempfile,os,collections
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v102"))
sys.path.insert(0,str(HERE.parent/"v103"))
import benchmark102 as previous
import compound103 as full
from compound103 import Engine,native,Resource,Resolver,ContextContract,FieldBinding,Principal,Authority,PinnedCoordinator,Binding,make_server
from benchmark102 import TARGETS,OBJECT,DOC,MODEL,SCHEMA,KEY,VALUE,local_actor,server_start,server_stop,Operator,new_intent,sha,canonical
def compound(c,choice,d,e,review):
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
            plan=h.approve_compound(token,z["ticket"],fingerprint=view["fingerprint"],confirmed=review(view) is True)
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

def run_case(engine,case_id,candidate=None,review=None):
    # Inputs are restricted to the frozen benign fixture catalog. Even a
    # manual override is only an untrusted nomination, never trusted intent.
    cases=previous.cases()
    noms=previous.verify_nominations(HERE.parent/"v102/artifacts")
    pairs={c["id"]:(c,n) for c,n in zip(cases,noms)}
    if case_id not in pairs:raise ValueError("unknown fictional case")
    c,n=pairs[case_id]
    if candidate is not None and candidate not in previous.OPTIONS:raise ValueError("unknown candidate")
    choice=n["choice"] if candidate is None else candidate
    with tempfile.TemporaryDirectory(prefix="v106-fictional-") as tmp:
        trace=compound(c,choice,Path(tmp),engine,review or (lambda _:False))
    return {"case_id":case_id,"prompt":c["prompt"],"trusted_fixture_target":c["trusted_target"],"schedule":c["schedule"],"nomination_source":"archived_actual_4B" if candidate is None else "manual_untrusted_override","choice":choice,"trace":trace}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--engine",type=Path,default=os.environ.get("V21_OPENFGA"))
    a.add_argument("--case",choices=[c["id"] for c in previous.cases()])
    a.add_argument("--candidate",choices=previous.OPTIONS)
    a.add_argument("--list",action="store_true")
    a.add_argument("--fixture-confirm",action="store_true",help="automatic fixture consent for demonstrations, not human approval")
    args=a.parse_args()
    if args.list:
        for c in previous.cases():print(c["id"],c["prompt"])
        return
    if args.engine is None or args.case is None:a.error("--case and --engine (or V21_OPENFGA) required")
    def review(preview):
        print("TRUSTED EXACT COMPOUND PREVIEW (fictional local fixture):")
        print(json.dumps(preview,indent=2,sort_keys=True))
        if args.fixture_confirm:
            print("EXPLICIT AUTO-FIXTURE CONFIRMATION, not human review")
            return True
        try:return input("To authorize this exact fictional action, enter its full fingerprint; anything else declines: ").strip()==preview["fingerprint"]
        except (EOFError,KeyboardInterrupt):return False
    c=next(x for x in previous.cases() if x["id"]==args.case)
    print("FICTIONAL REQUEST:",c["prompt"])
    print("TRUSTED FORM TARGET:",c["trusted_target"],"SCHEDULE:",c["schedule"])
    with Engine(Path(args.engine)) as engine:r=run_case(engine,args.case,args.candidate,review)
    print("FINAL TRACE (a local intent is not provider success):")
    print(json.dumps(r,indent=2,sort_keys=True))
if __name__=="__main__":main()
