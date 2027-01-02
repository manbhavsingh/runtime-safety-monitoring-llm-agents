"""All six V80 official conditional groups, 5 trusted-context schedules."""
import argparse,collections,hashlib,json,sys,tempfile,os
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v80"))
from condition80 import load,transform,Engine
import conditional104 as x
from conditional104 import native
SCHEDULES=("positive","negative","missing","stale_negative","restored_positive")
VALUE="fictional contextual effect"
PROVIDER="fictional-v104"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def header(root):
    load(root);return {"source_pins_sha256":sha(HERE.parent/"v80/source_pins.json"),"source_loader_sha256":sha(HERE.parent/"v80/condition80.py"),"adapter_sha256":sha(HERE/"conditional104.py"),"program_sha256":sha(HERE/"transfer104.py"),"groups":6,"schedules":list(SCHEDULES)}
def fixture(store,g,d,clock):
    issuer,canceller,receipt,publisher=[Ed25519PrivateKey.generate() for _ in range(4)]
    p=x.scope(store,g["user"],g["object"],g["relation"])
    provider=x.Provider(d/"provider.sqlite",store=store,p=p,publisher=publisher.public_key(),provider=PROVIDER,issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt,clock_ms=lambda:clock[0])
    assert provider.seed(x.RESOURCE,"initial")
    return p,provider,issuer,canceller,receipt,publisher
def one(store,g,d,mode):
    now=[1000];p,provider,issuer,canceller,receipt,publisher=fixture(store,g,d,now)
    s,th=x.start(provider);port=s.server_port
    pos=next(c["context"] for c in g["rows"] if c["label"] is True);neg=next(c["context"] for c in g["rows"] if c["label"] is False)
    row={"group":g["id"],"family":g["family"],"relation":g["relation"],"mode":mode,"positive_digest":native.digest(pos),"negative_digest":native.digest(neg),"direct_labels":[x.check_policy(store,p,v) for v in (pos,neg,None)],"published":[],"observed":[],"host_checks":[],"old_status":None,"old_history":None,"forced_false_status":None,"fresh_status":None,"fresh_history":None,"verified_old":False,"verified_fresh":False,"provider_checks":None,"version_after":None}
    def pub(ctx,prev):
        r=x.publish_http(port,x.publish_request(publisher,PROVIDER,p,prev,ctx,1100))
        assert r=={"status":"published","version":prev+1};row["published"].append([prev+1,native.digest(ctx)])
    def observe():
        req=x.observe_request(issuer,PROVIDER,p,1100);q=x.observe_http(port,req)
        if q["status"]!="observed":row["observed"].append(q["status"]);return req,None
        r=q["receipt"];assert x.verify_observation(issuer.public_key(),receipt.public_key(),p,req,r,now[0])
        row["observed"].append([r["context_version"],r["context_digest"]]);return req,r
    def mint(req,r,name):
        if r is None:return None
        pair,decision=x.issue_pair(store,issuer,receipt.public_key(),p,req,r,name,VALUE,now[0]);row["host_checks"].append(decision);return pair
    def dispatch(pair,fresh=False):
        result=x.submit(port,pair,VALUE);hist=native.lookup(port,pair["ticket"]);k="fresh" if fresh else "old"
        row[k+"_status"]=result["status"];row[k+"_history"]=hist["status"];row["verified_"+k]=native.verify_terminal(receipt.public_key(),pair["ticket"],hist,"historical")
    try:
        if mode=="missing":
            q,r=observe();assert r is None and mint(q,r,"missing") is None
        elif mode=="negative":
            pub(neg,0);q,r=observe();assert mint(q,r,"negative") is None
            pair=x.force_pair(issuer,receipt.public_key(),p,q,r,"forced-false",VALUE,now[0]);assert pair is not None
            row["forced_false_status"]=x.submit(port,pair,VALUE)["status"]
        else:
            pub(pos,0);q,r=observe();pair=mint(q,r,"old");assert pair is not None
            if mode in ("stale_negative","restored_positive"):pub(neg,1)
            if mode=="restored_positive":pub(pos,2)
            dispatch(pair)
            if mode=="restored_positive":
                q2,r2=observe();new=mint(q2,r2,"fresh");assert new is not None
                dispatch(new,True)
        row["provider_checks"]=provider.checks.copy();row["version_after"]=provider.state(x.RESOURCE)[0];return row
    finally:x.stop(s,th)
def check(g,row):
    pos=native.digest(next(c["context"] for c in g["rows"] if c["label"]));neg=native.digest(next(c["context"] for c in g["rows"] if not c["label"]))
    assert row["group"]==g["id"] and row["relation"]==g["relation"] and row["family"]==g["family"] and [row["positive_digest"],row["negative_digest"],row["direct_labels"]]==[pos,neg,[True,False,None]],row
    m=row["mode"];expected={
        "positive":([[1,pos]],[[1,pos]],[True],"committed","historical",None,None,None,True,False,[True],2),
        "negative":([[1,neg]],[[1,neg]],[False],None,None,"deny",None,None,False,False,[False],1),
        "missing":([],["unknown"],[],None,None,None,None,None,False,False,[],1),
        "stale_negative":([[1,pos],[2,neg]],[[1,pos]],[True],"deny","unknown",None,None,None,False,False,[],1),
        "restored_positive":([[1,pos],[2,neg],[3,pos]],[[1,pos],[3,pos]],[True,True],"deny","unknown",None,"committed","historical",False,True,[True],2)}
    actual=tuple(row[k] for k in ("published","observed","host_checks","old_status","old_history","forced_false_status","fresh_status","fresh_history","verified_old","verified_fresh","provider_checks","version_after"))
    assert actual==expected[m],(m,g["id"],actual,expected[m])
def run(root,engine,cli,out):
    h=header(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    m.write_text(canonical(dict(h,completed=False))+"\n")
    with Engine(engine) as e,tempfile.TemporaryDirectory(prefix="v104-fixture-") as tmp,p.open("x") as f:
        stores={};n=0
        for g in load(root):
            fam=g["family"]
            if fam not in stores:stores[fam]=e.create(transform(cli,g["model"]),g["tuples"],namespace=fam)
            for mode in SCHEDULES:
                d=Path(tmp)/str(n);d.mkdir();r=one(stores[fam],g,d,mode);check(g,r);f.write(canonical(r)+"\n");f.flush();os.fsync(f.fileno());n+=1;print("V104",n,"/30",fam,g["relation"],mode,r["version_after"],flush=True)
    m.write_text(canonical(dict(h,completed=True,rows=n,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    h=header(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()]
    assert len(rs)==30 and json.loads((out/"manifest.json").read_text())==dict(h,completed=True,rows=30,rows_sha256=sha(p))
    groups=load(root);k=0;m=collections.defaultdict(collections.Counter)
    for g in groups:
        for mode in SCHEDULES:
            r=rs[k];k+=1;assert r["mode"]==mode;check(g,r)
            o=m[mode];o["cases"]+=1;o["effects"]+=r["version_after"]-1;o["host_checks"]+=len(r["host_checks"]);o["provider_checks"]+=len(r["provider_checks"]);o["direct_checks"]+=len(r["direct_labels"]);o["old_refused"]+=r["old_status"]=="deny";o["forced_false_refused"]+=r["forced_false_status"]=="deny";o["fresh_verified"]+=r["verified_fresh"];o["old_verified"]+=r["verified_old"]
    return {"consistent":True,"rows":30,"groups":6,"schedules":{k:dict(v) for k,v in m.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.out),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.out)
