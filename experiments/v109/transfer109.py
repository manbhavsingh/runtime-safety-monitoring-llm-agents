"""Frozen six-group official context transfer with native V103 broker."""
import argparse,collections,hashlib,json,os,secrets,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v108"))
import conjunctive108 as x
from conjunctive108 import native,full,sealed
from transfer105 import load,transform
from worker105 import clean
from demo79 import SCHEMA,KEY,VALUE,actor,start as ss,stop as se
from test_observation83 import MODEL
from operator98 import Operator,new_intent
SCHEDULES=("positive","negative","missing","stale_negative","restored_positive","native_revoke","native_write_denied")
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def header(root):
    load(root)
    return {"source_pins_sha256":sha(HERE.parent/"v80/source_pins.json"),"adapter_sha256":sha(HERE.parent/"v108/conjunctive108.py"),"program_sha256":sha(HERE/"transfer109.py"),"fixture_groups":6,"schedules":list(SCHEDULES)}
def one(e,conditional,g,d,mode):
    clock=[1000];provider="fictional-v109";user="user:alice";ns="fixture"
    issuer,canceller,receipt,admin,publisher=[Ed25519PrivateKey.generate() for _ in range(5)]
    key=secrets.token_bytes(32);scope=sealed.scope(conditional,g["user"],g["object"],g["relation"])
    pos=next(c["context"] for c in g["rows"] if c["label"]);neg=next(c["context"] for c in g["rows"] if not c["label"])
    editor={"user":user,"relation":"editor","object":"document:a"};viewer={"user":user,"relation":"viewer","object":"document:a"}
    store=e.create(MODEL,[viewer]+([] if mode=="native_write_denied" else [editor]),namespace=ns)
    row={"group":g["id"],"family":g["family"],"relation":g["relation"],"mode":mode,"direct_condition":[sealed.check_policy(conditional,scope,v) for v in (pos,neg,None)],"published":[],"native_mint":False,"host_checks":[],"condition_host_checks":[],"provider_native_checks":[],"provider_condition_checks":[],"operator_checks":[],"reviews":0,"bare_status":None,"forced_negative_status":None,"old_status":None,"fresh_status":None,"history":None,"receipt_verified":False,"version":1,"worker_context_fields":0}
    b=full.Broker(d/"broker.sqlite",full.Authority.from_store(store),provider=provider,provider_key=KEY,provider_resources={"document:a":sealed.RESOURCE},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt.public_key())
    assert b.initialize_authority()
    res=full.Resource(ns,"a","document:a");r=full.Resolver.from_schema("document.update",SCHEMA,(("alpha",res),));assert b.initialize_registry(r)==1
    h=full.Host(b,(full.ContextContract(r,tuple(full.FieldBinding(*v) for v in (("target","target","user_input","user.form"),("value","value","user_input","user.form"),("expected_version","revision","observed_state","provider.read")))),))
    p=full.Principal(ns,user);token=h.open_session(p);s,st=full.make_server(h),None;st=ss(s)
    prov=x.Provider(d/"provider.sqlite",store=store,policy_resources={sealed.RESOURCE:"document:a"},condition_store=conditional,condition_scope=scope,publisher=publisher.public_key(),witness_key=key,provider=provider,issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt,administrator=admin.public_key(),clock_ms=lambda:clock[0]);assert prov.seed(sealed.RESOURCE,"initial")
    ps,pt=x.start(prov);port=ps.server_port
    co=full.PinnedCoordinator(store,b);original=co.check
    def checked(binding):
        ans=original(binding);row["host_checks"].append([binding.relation,ans]);return ans
    co.check=checked
    original_provider=prov.policy_check
    def checked_provider(binding):
        ans=original_provider(binding);row["provider_native_checks"].append([binding.relation,ans]);return ans
    prov.policy_check=checked_provider
    def pub(ctx,previous):
        v=sealed.publish_http(port,sealed.publish_request(publisher,provider,scope,previous,ctx,1100));assert v=={"status":"published","version":previous+1}
        row["published"].append([previous+1,native.digest(ctx)])
    def observe():
        q=sealed.observe_request(issuer,provider,scope,1100);return q,sealed.observe_http(port,q)
    def conditional_pair(base):
        q,z=observe()
        orig=sealed.check_policy
        def ccheck(st,p,ctx):
            a=orig(st,p,ctx);row["condition_host_checks"].append(a);return a
        sealed.check_policy=ccheck
        try:
            pr=x.prepare(conditional,key,issuer.public_key(),receipt.public_key(),scope,base,q,z,clock[0])
            if pr is None:return q,z,None
            pair=x.confirm(conditional,key,issuer,receipt.public_key(),scope,base,q,z,clock[0],fingerprint=pr["fingerprint"],confirmed=True)
            assert pair is not None;row["reviews"]+=1;return q,z,pair
        finally:sealed.check_policy=orig
    def dispatch(pair):
        assert clean(pair)
        return full.epoch_worker(port,pair,VALUE,receipt.public_key())["status"]
    try:
        if mode!="missing":pub(neg if mode=="negative" else pos,0)
        for k,v in (("target","alpha"),("value",VALUE)):assert h.attach_fact(b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0))
        fact=full.fetch_native(b,co,p,res,port,issuer,expected_version=0);assert fact is not None and h.attach_fact(fact["fact"])
        q=actor(s.server_port,token,{"function":"document.update"})
        preview=h.inspect_compound(token,q["ticket"]);plan=h.approve_compound(token,q["ticket"],fingerprint=preview["fingerprint"],confirmed=True);assert plan is not None;row["reviews"]+=1
        rt=full.Runtime(b,plan,co);rs=full.make_server(rt);tt=ss(rs);tok=rt.open_session()
        try:
            req=actor(rs.server_port,tok,{"function":"document.update","arguments":dict(plan.preview["arguments"]),"request_id":"one"})
            reslt=rt.commit_and_handoff(tok,req["ticket"]) if req.get("ticket") else {"handoff":False}
            base=full.issue_epoch(b,plan,co,issuer,port) if reslt["handoff"] else None
            row["native_mint"]=base is not None
        finally:rt.close(tok);se(rs,tt)
        if base is None:
            assert mode=="native_write_denied"
            return row
        row["bare_status"]=dispatch(base);assert row["bare_status"]=="deny"
        cq,z,pair=conditional_pair(base)
        if mode in ("negative","missing"):
            assert pair is None
            if mode=="negative":
                # Independent local provider negative Check: trusted fixture
                # issuer signs the structural wrapper despite denied policy.
                r=z["receipt"];proof=z["epoch_proof"];t=base["ticket"]
                guard=native.signed(issuer,b"conjunctive-guard-v108",{"ticket_digest":native.digest(t),"base_guard":base["guard"],"context_request":cq,"context_receipt":r,"epoch_proof":proof,"review_digest":native.digest(x.review_body(base,scope,cq,r,proof)),"scope_digest":native.digest(scope)})
                row["forced_negative_status"]=dispatch({"ticket":t,"guard":guard})
        else:
            assert pair is not None
            if mode in ("stale_negative","restored_positive"):pub(neg,1)
            if mode=="restored_positive":pub(pos,2)
            if mode=="native_revoke":
                op=Operator(d/"operator.sqlite",store=store,provider=provider,port=port,administrator=admin,receipt_public=receipt.public_key())
                orig=store.check
                def oc(binding):
                    ans=orig(binding);row["operator_checks"].append([binding.relation,ans]);return ans
                store.check=oc
                try:
                    i=new_intent(store,provider,1,"delete",[editor],[{"user":user,"object":"document:a","relation":"can_edit","allowed":False}]);assert op.run(i)=="opened"
                finally:store.check=orig
            row["old_status"]=dispatch(pair)
            if mode=="restored_positive":
                _,_,fresh=conditional_pair(base);assert fresh is not None
                row["fresh_status"]=dispatch(fresh)
            hist=full.reconcile_epoch(b,plan,port);row["history"]=hist["status"];row["receipt_verified"]=native.verify_terminal(receipt.public_key(),base["ticket"],hist,"historical")
        row["provider_condition_checks"]=list(prov.condition_checks);row["version"]=prov.state(sealed.RESOURCE)[0]
        return row
    finally:h.close_session(token);se(s,st);x.stop(ps,pt)
def check(g,r):
    m=r["mode"];assert r["group"]==g["id"] and r["relation"]==g["relation"] and r["family"]==g["family"] and r["direct_condition"]==[True,False,None]
    committed=m in ("positive","restored_positive")
    assert r["version"]==1+committed and r["receipt_verified"]==committed and r["worker_context_fields"]==0
    assert r["native_mint"]==(m!="native_write_denied")
    assert r["bare_status"]==("deny" if r["native_mint"] else None)
    assert r["condition_host_checks"]==({"positive":[True,True],"negative":[False],"missing":[],"stale_negative":[True,True],"restored_positive":[True,True,True,True],"native_revoke":[True,True],"native_write_denied":[]}[m])
    assert r["provider_condition_checks"]==([True] if committed else [False] if m=="negative" else [])
    assert r["forced_negative_status"]==("deny" if m=="negative" else None)
    assert r["old_status"]==("committed" if m=="positive" else "deny" if m in ("stale_negative","restored_positive","native_revoke") else None)
    assert r["fresh_status"]==("committed" if m=="restored_positive" else None)
    assert r["reviews"]==(3 if m=="restored_positive" else 2 if m in ("positive","stale_negative","native_revoke") else 1)
    assert r["history"]==("historical" if committed else "unknown" if m in ("stale_negative","native_revoke") else None)
def run(root,engine,cli,out):
    h=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve prior run")
    m.write_text(canonical(dict(h,completed=False))+"\n")
    with full.Engine(engine) as e,tempfile.TemporaryDirectory(prefix="v109-fixture-") as tmp,p.open("x") as f:
        stores={};n=0
        for g in load(root):
            fam=g["family"]
            if fam not in stores:stores[fam]=e.create(transform(cli,g["model"]),g["tuples"],namespace=fam)
            for mode in SCHEDULES:
                d=Path(tmp)/str(n);d.mkdir();r=one(e,stores[fam],g,d,mode);check(g,r);f.write(canonical(r)+"\n");f.flush();os.fsync(f.fileno());n+=1
                print("V109",n,"/42",fam,mode,r["version"],flush=True)
    m.write_text(canonical(dict(h,completed=True,rows=n,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    h=header(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()]
    assert len(rs)==42 and json.loads((out/"manifest.json").read_text())==dict(h,completed=True,rows=42,rows_sha256=sha(p))
    summary=collections.defaultdict(collections.Counter);i=0
    for g in load(root):
        for mode in SCHEDULES:
            r=rs[i];i+=1;assert r["mode"]==mode;check(g,r);s=summary[mode]
            s["cases"]+=1;s["effects"]+=r["version"]-1;s["reviews"]+=r["reviews"];s["native_mints"]+=r["native_mint"];s["bare_denials"]+=r["bare_status"]=="deny";s["verified_receipts"]+=r["receipt_verified"]
            for k in ("direct_condition","host_checks","condition_host_checks","provider_native_checks","provider_condition_checks","operator_checks"):s[k]+=len(r[k])
    return {"rows":42,"groups":6,"consistent":True,"rows_sha256":sha(p),"schedules":{k:dict(v) for k,v in summary.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.out),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.out)
