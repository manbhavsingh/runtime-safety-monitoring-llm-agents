"""Paired worker wire-size/data-minimization diagnostic; no dispatch."""
import sys,json,tempfile,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v104"))
from transfer104 import fixture as old_fixture
from transfer105 import fixture as new_fixture,load,transform,Engine
import conditional104 as old
import minimized105 as new
from worker105 import clean
from transfer105 import VALUE
def one(mod,ff,store,g,d,ctx):
    d.mkdir();p,prov,issuer,_,receipt,publisher=ff(store,g,d,[1000]);s,t=mod.start(prov)
    try:
        provider=prov.provider
        assert mod.publish_http(s.server_port,mod.publish_request(publisher,provider,p,0,ctx,1100))["status"]=="published"
        req=mod.observe_request(issuer,provider,p,1100);response=mod.observe_http(s.server_port,req);assert response["status"]=="observed"
        if mod is new:assert mod.verify_witness(response["receipt"],response["witness"])
        pair=mod.force_pair(issuer,receipt.public_key(),p,req,response["receipt"],"size-only",VALUE,1000);assert pair
        assert ("context" in pair["guard"]["receipt"]) == (mod is old)
        assert clean(pair)==(mod is new)
        assert prov.state(mod.RESOURCE)[0]==1
        return len(mod.native.enc(pair))
    finally:mod.stop(s,t)
def run(root,engine,cli):
    rows=[]
    with Engine(engine) as e,tempfile.TemporaryDirectory(prefix="size-fixture-") as tmp:
        stores={}
        for g in load(root):
            fam=g["family"]
            if fam not in stores:stores[fam]=e.create(transform(cli,g["model"]),g["tuples"],namespace=fam)
            for i,c in enumerate(g["rows"]):
                d=Path(tmp)/ (g["id"]+str(i));d.mkdir()
                a=one(old,old_fixture,stores[fam],g,d/"old",c["context"]);b=one(new,new_fixture,stores[fam],g,d/"new",c["context"])
                rows.append({"group":g["id"],"context_digest":old.native.digest(c["context"]),"source_label":c["label"],"old_bytes":a,"new_bytes":b,"old_worker_context_fields":1,"new_worker_context_fields":0})
    return {"pairs":len(rows),"old_total_bytes":sum(r["old_bytes"] for r in rows),"new_total_bytes":sum(r["new_bytes"] for r in rows),"old_context_fields":len(rows),"new_context_fields":0,"effects":0,"rows":rows}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path,required=True);a.add_argument("--cli",type=Path,required=True);p=a.parse_args();print(json.dumps(run(p.source,p.engine,p.cli),sort_keys=True,indent=2))
