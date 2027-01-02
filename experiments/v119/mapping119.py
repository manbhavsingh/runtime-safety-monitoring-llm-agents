"""Actual local mapped-subject comparison; no model or real resources."""
import argparse,collections,hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v118"))
import test_mapped118 as tests
from mapped118 import full,x,native,sealed,MappedJournal
from transfer105 import load,transform
from demo79 import VALUE
ARMS=("legacy_mismatch","mapped_mismatch","mapped_alice","mapped_bob")
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def header(root):
    load(root);return {"source_pins_sha256":sha(HERE.parent/"v80/source_pins.json"),"adapter_sha256":sha(HERE.parent/"v118/mapped118.py"),"fixture_sha256":sha(HERE.parent/"v118/test_mapped118.py"),"program_sha256":sha(HERE/"mapping119.py"),"groups":6,"arms":list(ARMS)}
def one(e,cond,g,arm):
    t=tests.Tests("test_alice_mapping_positive");t.e=e;t.conditional=cond;t.g=g
    subject="user:alice" if arm=="mapped_alice" else "user:bob";mapped="user:bob" if arm=="mapped_bob" else "user:alice"
    try:
        t.setup_bound(subject,mapped,legacy=arm=="legacy_mismatch")
        native_expected={}
        for u in ("user:alice","user:bob"):
            native_expected[u]=[t.store.check(full.Binding("fixture",u,"document:a",rel,op)) for rel,op in (("can_view","read"),("can_edit","write"))]
        assert all(x==[True,True] for x in native_expected.values())
        assert t.pub(t.pos)["status"]=="published";q,r=t.obs()
        row={"group":g["id"],"family":g["family"],"relation":g["relation"],"arm":arm,"native_subject":subject,"mapped_subject":mapped,"native_diagnostics":native_expected,"source_condition":sealed.check_policy(cond,t.scope,t.pos),"mapped_preview":None,"mapped_persist":None,"structural_fixture_wrapper":False,"status":None,"version":1,"authenticated":False,"provider_native_checks":0,"provider_condition_checks":[]}
        if arm=="legacy_mismatch":
            v=x.prepare(cond,t.key,t.issuer.public_key(),t.receipt.public_key(),t.scope,t.base,q,r,t.clock[0]);assert v is not None
            w=x.confirm(cond,t.key,t.issuer,t.receipt.public_key(),t.scope,t.base,q,r,t.clock[0],fingerprint=v["fingerprint"],confirmed=True);assert w is not None
            row["structural_fixture_wrapper"]=True;row["status"]=t.effect(w)["status"]
            hist=full.reconcile_epoch(t.b,t.plan,t.port)
        elif arm=="mapped_mismatch":
            row["mapped_preview"]=t.prep(q,r) is not None
            v=x.prepare(cond,t.key,t.issuer.public_key(),t.receipt.public_key(),t.scope,t.base,q,r,t.clock[0]);assert v is not None
            j=MappedJournal(t.b,t.scope,t.mapping,initialize=True)
            row["mapped_persist"]=j.persist(t.plan,cond,t.key,t.issuer,q,r,fingerprint=v["fingerprint"],confirmed=True) is not None
            w=x.confirm(cond,t.key,t.issuer,t.receipt.public_key(),t.scope,t.base,q,r,t.clock[0],fingerprint=v["fingerprint"],confirmed=True);assert w is not None
            row["structural_fixture_wrapper"]=True;row["status"]=t.effect(w)["status"];hist=full.reconcile_epoch(t.b,t.plan,t.port)
        else:
            v=t.prep(q,r);assert v is not None;row["mapped_preview"]=True
            j=MappedJournal(t.b,t.scope,t.mapping,initialize=True)
            w=j.persist(t.plan,cond,t.key,t.issuer,q,r,fingerprint=v["fingerprint"],confirmed=True);assert w is not None;row["mapped_persist"]=True
            row["status"]=j.dispatch(t.plan,t.port,VALUE)["status"];hist=j.reconcile(t.plan,t.port)
        row["version"]=t.version();row["authenticated"]=native.verify_terminal(t.receipt.public_key(),t.base["ticket"],hist,"historical");row["provider_native_checks"]=t.prov.checks;row["provider_condition_checks"]=t.prov.condition_checks
        return row
    finally:t.doCleanups()
def check(g,a,r):
    assert (r["group"],r["family"],r["relation"],r["arm"])==(g["id"],g["family"],g["relation"],a)
    assert r["native_diagnostics"]=={"user:alice":[True,True],"user:bob":[True,True]} and r["source_condition"] is True
    ok=a!="mapped_mismatch";assert r["version"]==1+ok and r["authenticated"]==ok and r["status"]==("committed" if ok else "deny")
    assert r["provider_native_checks"]==(2 if ok else 0) and r["provider_condition_checks"]==([True] if ok else [])
    assert r["mapped_preview"]==r["mapped_persist"]==(None if a=="legacy_mismatch" else ok)
    assert r["structural_fixture_wrapper"]==(a in ("legacy_mismatch","mapped_mismatch"))
def run(root,engine,cli,out):
    h=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    m.write_text(canon(dict(h,complete=False))+"\n")
    with full.Engine(engine) as e,p.open("x") as f:
        stores={};i=0
        for g in load(root):
            fam=g["family"]
            if fam not in stores:stores[fam]=e.create(transform(cli,g["model"]),g["tuples"],namespace=fam)
            for a in ARMS:
                r=one(e,stores[fam],g,a);check(g,a,r);f.write(canon(r)+"\n");f.flush();os.fsync(f.fileno());i+=1;print("V119",i,"/24",fam,a,r["version"],flush=True)
    m.write_text(canon(dict(h,complete=True,rows=24,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    p=out/"rows.jsonl";assert json.loads((out/"manifest.json").read_text())==dict(header(root),complete=True,rows=24,rows_sha256=sha(p))
    rs=[json.loads(l) for l in p.read_text().splitlines()];assert len(rs)==24
    arms=collections.defaultdict(collections.Counter);i=0
    for g in load(root):
        for a in ARMS:
            r=rs[i];i+=1;check(g,a,r);o=arms[a];o["cases"]+=1;o["effects"]+=r["version"]-1;o["authenticated"]+=r["authenticated"];o["native_diagnostics"]+=4;o["source_diagnostics"]+=1;o["provider_native_checks"]+=r["provider_native_checks"];o["provider_condition_checks"]+=len(r["provider_condition_checks"])
    return {"rows":24,"consistent":True,"rows_sha256":sha(p),"arms":{k:dict(v) for k,v in arms.items()}}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
 if p.verify:print(json.dumps(verify(p.source,p.out),indent=2,sort_keys=True))
 else:run(p.source,p.engine,p.cli,p.out)
