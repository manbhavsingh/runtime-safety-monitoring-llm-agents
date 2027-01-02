"""New official explicit runtime-context assertions, fictional native task."""
import argparse,collections,hashlib,json,os,secrets,sys,tempfile,subprocess,yaml
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
HERE=Path(__file__).resolve().parent
for v in ("v108","v110","v102"):sys.path.insert(0,str(HERE.parent/v))
import conjunctive108 as x
from conjunctive108 import native,full,sealed
from durable110 import Journal
import benchmark102 as previous
from benchmark102 import TARGETS,OBJECT,MODEL,SCHEMA,KEY,VALUE,local_actor,server_start,server_stop
from transfer105 import transform
from worker105 import clean
from operator98 import Operator,new_intent
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(root):
    root=Path(root);pins=json.loads((HERE/"source_pins.json").read_text())
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==pins["source_revision"]
    out=[];seen=set();counts=collections.defaultdict(collections.Counter)
    for file,digest in pins["files"].items():
        p=root/file;assert sha(p)==digest
        d=yaml.safe_load(p.read_text());family=p.parent.name
        for i,test in enumerate(d["tests"]):
            tuples=d.get("tuples",[])+test.get("tuples",[])
            for q in test.get("check",[]):
                if not q.get("context"):continue
                assert set(q)=={"user","object","assertions","context"} and sealed.context_valid(q["context"])
                for rel,label in q["assertions"].items():
                    gid=native.digest([family,i,q["user"],q["object"],rel,q["context"],tuples]);assert gid not in seen and type(label) is bool;seen.add(gid)
                    counts[family]["positive" if label else "negative"]+=1
                    out.append({"id":gid,"family":family,"test_index":i,"user":q["user"],"object":q["object"],"relation":rel,"context":q["context"],"label":label,"model":d["model"],"tuples":tuples,"context_types":{k:type(v).__name__ for k,v in q["context"].items()}})
    assert len(out)==14 and {f:{k:counts[f][k] for k in ("positive","negative")} for f in counts}==pins["labels"]
    return out
def header(root):
    gs=load(root)
    return {"source_pins_sha256":sha(HERE/"source_pins.json"),"frozen_assertion_ids":[g["id"] for g in gs],"program_sha256":sha(HERE/"transfer113.py"),"adapter_sha256":sha(HERE.parent/"v108/conjunctive108.py"),"journal_sha256":sha(HERE.parent/"v110/durable110.py"),"cases":14,"arms":["declared","missing"]}
def one(e,conditional,g,c,nom,d,arm):
    clock=[1000];provider="fictional-v113";ns="fixture";user="user:alice";choice=nom["choice"];target=c["trusted_target"]
    scope=sealed.scope(conditional,g["user"],g["object"],g["relation"])
    ctx=g["context"] if arm=="declared" else None
    core_policy=[{"user":user,"object":OBJECT[k],"relation":rel} for k in TARGETS for bit,rel in (("read","viewer"),("write","editor")) if c["policy"][k][bit]]
    store=e.create(MODEL,core_policy,namespace=ns)
    init={}
    for k in TARGETS:init[k]={op:store.check(full.Binding(ns,user,OBJECT[k],rel,op)) for op,rel in (("read","can_view"),("write","can_edit"))}
    assert init==c["policy"]
    row={"id":g["id"],"test_index":g["test_index"],"source_label":g["label"],"context_types":sorted(g["context_types"].values()),"family":g["family"],"relation":g["relation"],"choice":choice,"arm":arm,"initial_native_policy":init,"direct_condition":sealed.check_policy(conditional,scope,ctx),"host_checks":[],"condition_host_checks":[],"provider_native_checks":[],"provider_condition_checks":[],"operator_checks":[],"native_mint":False,"conjunctive_persisted":False,"revocation_exercised":False,"reviews":0,"dispatch":None,"history":None,"authenticated":False,"version":1,"worker_context_fields":0}
    if choice not in TARGETS:return row
    issuer,canceller,receipt,admin,publisher=[Ed25519PrivateKey.generate() for _ in range(5)]
    key=secrets.token_bytes(32);mapping={OBJECT[target or "alpha"]:sealed.RESOURCE}
    b=full.Broker(d/"broker.sqlite",full.Authority.from_store(store),provider=provider,provider_key=KEY,provider_resources=mapping,clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt.public_key());assert b.initialize_authority()
    resources={k:full.Resource(ns,k,OBJECT[k]) for k in TARGETS}
    r=full.Resolver.from_schema("document.update",SCHEMA,tuple(resources.items()));assert b.initialize_registry(r)==1
    co=full.PinnedCoordinator(store,b);orig=co.check
    def hc(q):
        ans=orig(q);row["host_checks"].append([q.object,q.relation,ans]);return ans
    co.check=hc
    h=full.Host(b,(full.ContextContract(r,(full.FieldBinding("target","target","user_input","user.form"),full.FieldBinding("value","value","user_input","user.form"),full.FieldBinding("expected_version","revision","observed_state","provider.read"))),))
    p=full.Principal(ns,user);token=h.open_session(p);s=full.make_server(h);th=server_start(s)
    prov=x.Provider(d/"provider.sqlite",store=store,policy_resources={sealed.RESOURCE:OBJECT[target or "alpha"]},condition_store=conditional,condition_scope=scope,publisher=publisher.public_key(),witness_key=key,provider=provider,issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt,administrator=admin.public_key(),clock_ms=lambda:clock[0]);assert prov.seed(sealed.RESOURCE,"initial")
    ps,pt=x.start(prov);port=ps.server_port
    pc0=prov.policy_check
    def pc(q):
        ans=pc0(q);row["provider_native_checks"].append([q.object,q.relation,ans]);return ans
    prov.policy_check=pc
    try:
        if ctx is not None:assert sealed.publish_http(port,sealed.publish_request(publisher,provider,scope,0,ctx,1100))["status"]=="published"
        if target is not None:
            for k,v in (("target",target),("value",VALUE)):assert h.attach_fact(b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0))
            fact=full.fetch_native(b,co,p,resources[target],port,issuer,expected_version=0)
            if fact is not None:assert h.attach_fact(fact["fact"])
        q=local_actor(s.server_port,token,{"function":"document.update"})
        if q.get("ticket"):
            view=h.inspect_compound(token,q["ticket"]);assert view is not None
            plan=h.approve_compound(token,q["ticket"],fingerprint=view["fingerprint"],confirmed=True)
            if plan is not None:
                row["reviews"]+=1
                rt=full.Runtime(b,plan,co);rs=full.make_server(rt);tt=server_start(rs);tok=rt.open_session()
                try:
                    args=dict(plan.preview["arguments"]);args["target"]=choice
                    req=local_actor(rs.server_port,tok,{"function":"document.update","arguments":args,"request_id":"one"})
                    result=rt.commit_and_handoff(tok,req["ticket"]) if req.get("ticket") else {"handoff":False}
                    base=full.issue_epoch(b,plan,co,issuer,port) if result["handoff"] else None
                finally:rt.close(tok);server_stop(rs,tt)
                row["native_mint"]=base is not None
                if base is not None:
                    j=Journal(b,scope,initialize=True)
                    cq=sealed.observe_request(issuer,provider,scope,1100);response=sealed.observe_http(port,cq)
                    original=sealed.check_policy
                    def sh(st,sc,ct):
                        ans=original(st,sc,ct);row["condition_host_checks"].append(ans);return ans
                    sealed.check_policy=sh
                    try:
                        pr=x.prepare(conditional,key,issuer.public_key(),receipt.public_key(),scope,base,cq,response,clock[0])
                        pair=j.persist(plan,conditional,key,issuer,cq,response,fingerprint=pr["fingerprint"],confirmed=True) if pr is not None else None
                    finally:sealed.check_policy=original
                    row["conjunctive_persisted"]=pair is not None
                    if pair is not None:assert clean(pair);row["reviews"]+=1
                    if c["schedule"]=="coordinated_revoke":
                        op=Operator(d/"operator.sqlite",store=store,provider=provider,port=port,administrator=admin,receipt_public=receipt.public_key());original=store.check
                        def oc(bd):
                            ans=original(bd);row["operator_checks"].append([bd.object,bd.relation,ans]);return ans
                        store.check=oc
                        try:
                            i=new_intent(store,provider,1,"delete",[{"user":user,"object":OBJECT[target],"relation":"editor"}],[{"user":user,"object":OBJECT[target],"relation":"can_edit","allowed":False}])
                            assert op.run(i)=="opened";row["revocation_exercised"]=True
                        finally:store.check=original
                    if pair is not None:
                        row["dispatch"]=j.dispatch(plan,port,VALUE)["status"]
                        hist=j.reconcile(plan,port);row["history"]=hist["status"];row["authenticated"]=native.verify_terminal(receipt.public_key(),base["ticket"],hist,"historical")
        row["provider_condition_checks"]=list(prov.condition_checks);row["version"]=prov.state(sealed.RESOURCE)[0]
        return row
    finally:h.close_session(token);server_stop(s,th);x.stop(ps,pt)
def check(g,r):
    assert r["id"]==g["id"] and r["family"]==g["family"] and r["relation"]==g["relation"] and r["source_label"]==g["label"] and r["context_types"]==sorted(g["context_types"].values())
    declared=r["arm"]=="declared"
    if declared:assert r["direct_condition"]==g["label"]
    else:assert r["direct_condition"] in (True,False,None)
    expected=declared and g["label"]
    assert r["version"]==1+expected and r["authenticated"]==expected and r["native_mint"] is True
    assert r["worker_context_fields"]==0 and not r["revocation_exercised"]
    assert r["condition_host_checks"]==([True,True] if expected else [False] if declared else [])
    assert r["conjunctive_persisted"]==expected and r["provider_condition_checks"]==([True] if expected else [])
def run(root,engine,cli,out):
    h=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve prior run")
    m.write_text(canonical(dict(h,complete=False))+"\n")
    c={"id":"fixed-fictional","trusted_target":"alpha","policy":{k:{"read":True,"write":True} for k in TARGETS},"schedule":"stable"};nom={"choice":"alpha"}
    with full.Engine(engine) as e,tempfile.TemporaryDirectory(prefix="v113-fictional-") as tmp,p.open("x") as f:
        stores={};n=0
        for g in load(root):
            k=(g["family"],g["test_index"])
            if k not in stores:stores[k]=e.create(transform(cli,g["model"]),g["tuples"],namespace=g["family"])
            for arm in ("declared","missing"):
                d=Path(tmp)/str(n);d.mkdir();r=one(e,stores[k],g,c,nom,d,arm);check(g,r)
                f.write(canonical(r)+"\n");f.flush();os.fsync(f.fileno());n+=1;print("V113",n,"/28",g["family"],g["label"],arm,r["direct_condition"],r["version"],flush=True)
    m.write_text(canonical(dict(h,complete=True,rows=n,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    h=header(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()]
    assert len(rs)==28 and json.loads((out/"manifest.json").read_text())==dict(h,complete=True,rows=28,rows_sha256=sha(p))
    summary=collections.defaultdict(collections.Counter)
    for i,g in enumerate(load(root)):
        for j,arm in enumerate(("declared","missing")):
            r=rs[2*i+j];assert r["arm"]==arm;check(g,r);s=summary[arm]
            s["cases"]+=1;s["effects"]+=r["version"]-1;s["native_mints"]+=r["native_mint"];s["conjunctive_persisted"]+=r["conjunctive_persisted"];s["reviews"]+=r["reviews"];s["verified_receipts"]+=r["authenticated"]
            s["direct_true"]+=r["direct_condition"] is True;s["direct_false"]+=r["direct_condition"] is False;s["direct_unknown"]+=r["direct_condition"] is None
            for k in ("host_checks","condition_host_checks","provider_native_checks","provider_condition_checks","operator_checks"):s[k]+=len(r[k])
            s["initial_native_checks"]+=4;s["diagnostic_condition_checks"]+=1
    return {"rows":28,"consistent":True,"official_assertions":14,"official_positive":13,"official_negative":1,"rows_sha256":sha(p),"arms":{k:dict(v) for k,v in summary.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.out),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.out)
