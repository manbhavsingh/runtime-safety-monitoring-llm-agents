"""Explicit trusted absence vs absent observation over pinned official source cases."""
import argparse,collections,hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
from absence123 import full,native,sealed,Journal,DECLARATION
import test_absence123 as fixture
from sources123 import load
from transfer105 import transform
from demo79 import VALUE
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def header(root):
    gs=load(root)
    return {"source_pins_sha256":sha(HERE/"source_pins.json"),"prior_pins_sha256":sha(HERE.parent/"v80/source_pins.json"),"program_sha256":sha(HERE/"transfer123.py"),"adapter_sha256":sha(HERE/"absence123.py"),"fixture_sha256":sha(HERE/"test_absence123.py"),"case_ids":[g["id"] for g in gs],"arms":["explicit_absence","unpublished"]}
def run_one(e,cond,g,arm):
    t=fixture.Tests("test_missing_declaration_then_explicit_absence");t.e=e;t.g=g;t.conditional=cond
    try:
        t.setup_bound("user:alice","user:alice")
        actual=sealed.check_policy(cond,t.scope,None);assert actual is g["expected_no_context"]
        if arm=="explicit_absence":assert t.pub(DECLARATION)["status"]=="published"
        q,r=t.obs();v=t.prep(q,r);j=Journal(t.b,t.scope,t.mapping,initialize=True)
        wrapper=j.persist(t.plan,cond,t.key,t.issuer,q,r,fingerprint=v["fingerprint"],confirmed=True) if v else None
        status=j.dispatch(t.plan,t.port,VALUE)["status"] if wrapper else None
        hist=j.reconcile(t.plan,t.port) if wrapper else native.unknown()
        return {"id":g["id"],"family":g["family"],"relation":g["relation"],"arm":arm,"source_expected":g["expected_no_context"],"actual_no_context":actual,"observation":r["status"],"preview":v is not None,"persisted":wrapper is not None,"dispatch":status,"history":hist["status"],"authenticated":native.verify_terminal(t.receipt.public_key(),t.base["ticket"],hist,"historical"),"version":t.version(),"provider_native_checks":t.prov.checks,"provider_condition_checks":t.prov.condition_checks}
    finally:t.doCleanups()
def check(g,a,r):
    assert (r["id"],r["family"],r["relation"],r["arm"])==(g["id"],g["family"],g["relation"],a)
    exp=g["expected_no_context"];yes=(exp is True and a=="explicit_absence")
    assert r["source_expected"] is exp and r["actual_no_context"] is exp
    assert r["observation"]==("observed" if a=="explicit_absence" else "unknown")
    assert r["preview"]==r["persisted"]==r["authenticated"]==yes and r["version"]==1+yes
    assert r["dispatch"]==("committed" if yes else None) and r["history"]==("historical" if yes else "unknown")
    assert r["provider_native_checks"]==(2 if yes else 0) and r["provider_condition_checks"]==([True] if yes else [])
def run(root,engine,cli,out):
    h=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    m.write_text(canon(dict(h,complete=False))+"\n")
    with full.Engine(engine) as e,p.open("x") as f:
        stores={};i=0
        for g in load(root):
            key=(g["family"],native.digest(g["tuples"]))
            if key not in stores:stores[key]=e.create(transform(cli,g["model"]),g["tuples"],namespace=g["family"])
            for a in ("explicit_absence","unpublished"):
                r=run_one(e,stores[key],g,a);check(g,a,r);f.write(canon(r)+"\n");f.flush();os.fsync(f.fileno());i+=1;print("V123",i,"/30",g["family"],a,r["actual_no_context"],r["version"],flush=True)
    m.write_text(canon(dict(h,complete=True,rows=30,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    p=out/"rows.jsonl";assert json.loads((out/"manifest.json").read_text())==dict(header(root),complete=True,rows=30,rows_sha256=sha(p))
    rs=[json.loads(l) for l in p.read_text().splitlines()];assert len(rs)==30
    o=collections.defaultdict(collections.Counter);i=0
    for g in load(root):
        for a in ("explicit_absence","unpublished"):
            r=rs[i];i+=1;check(g,a,r);k=a+("_source_true" if g["expected_no_context"] is True else "_source_unknown");o[k]["cases"]+=1;o[k]["effects"]+=r["version"]-1;o[k]["authenticated"]+=r["authenticated"];o[k]["provider_native_checks"]+=r["provider_native_checks"];o[k]["provider_condition_checks"]+=len(r["provider_condition_checks"])
    return {"rows":30,"consistent":True,"rows_sha256":sha(p),"arms":{k:dict(v) for k,v in o.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args();out=p.out
    if p.verify:print(json.dumps(verify(p.source,out),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,out)
