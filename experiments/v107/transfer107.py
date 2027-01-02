"""Matched sealed-witness V107 replay of the frozen 30 V105 schedules."""
import argparse,collections,hashlib,json,sys,tempfile,os
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v80"))
from condition80 import load,transform,Engine
import sealed107 as x
import subprocess
from worker105 import clean
import secrets
from minimized105 import native
SCHEDULES=("positive","negative","missing","stale_negative","restored_positive")
VALUE="fictional contextual effect"
PROVIDER="fictional-v105"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def header(root):
    load(root);return {"source_pins_sha256":sha(HERE.parent/"v80/source_pins.json"),"source_loader_sha256":sha(HERE.parent/"v80/condition80.py"),"adapter_sha256":sha(HERE/"sealed107.py"),"program_sha256":sha(HERE/"transfer107.py"),"worker_sha256":sha(HERE.parent/"v105/worker105.py"),"groups":6,"schedules":list(SCHEDULES)}
def fixture(store,g,d,clock):
    issuer,canceller,receipt,publisher=[Ed25519PrivateKey.generate() for _ in range(4)]
    p=x.scope(store,g["user"],g["object"],g["relation"])
    witness_key=secrets.token_bytes(32)
    provider=x.Provider(d/"provider.sqlite",witness_key=witness_key,store=store,p=p,publisher=publisher.public_key(),provider=PROVIDER,issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt,clock_ms=lambda:clock[0])
    assert provider.seed(x.RESOURCE,"initial")
    return p,provider,issuer,canceller,receipt,publisher,witness_key
def one(store,g,d,mode):
    now=[1000];p,provider,issuer,canceller,receipt,publisher,witness_key=fixture(store,g,d,now)
    s,th=x.start(provider);port=s.server_port
    pos=next(c["context"] for c in g["rows"] if c["label"] is True);neg=next(c["context"] for c in g["rows"] if c["label"] is False)
    row={"group":g["id"],"family":g["family"],"relation":g["relation"],"mode":mode,"positive_digest":native.digest(pos),"negative_digest":native.digest(neg),"direct_labels":[x.check_policy(store,p,v) for v in (pos,neg,None)],"published":[],"observed":[],"host_checks":[],"old_status":None,"old_history":None,"forced_false_status":None,"fresh_status":None,"fresh_history":None,"verified_old":False,"verified_fresh":False,"provider_checks":None,"version_after":None,"pair_bytes":[],"worker_context_fields":0,"salted_versions_distinct":True,"sealed_observations":0,"replayed_observations":0,"replayed_plaintext_witnesses":0,"wrong_key_refused":0,"plain_response_bytes":[],"sealed_response_bytes":[]}
    def pub(ctx,prev):
        r=x.publish_http(port,x.publish_request(publisher,PROVIDER,p,prev,ctx,1100))
        assert r=={"status":"published","version":prev+1};row["published"].append([prev+1,native.digest(ctx)])
    commitments=set()
    def observe():
        req=x.observe_request(issuer,PROVIDER,p,1100);q=x.observe_http(port,req)
        if q["status"]!="observed":row["observed"].append(q["status"]);return req,None,None
        r=q["receipt"];w=x.open_witness(witness_key,issuer.public_key(),receipt.public_key(),p,req,q,now[0])
        assert w is not None and x.verify_witness(r,w)
        assert set(q)=={"status","receipt","sealed_witness"} and clean(q)
        row["sealed_observations"]+=1
        row["plain_response_bytes"].append(len(native.enc({"status":"observed","receipt":r,"witness":w})))
        row["sealed_response_bytes"].append(len(native.enc(q)))
        replay=x.observe_http(port,req)
        assert set(replay)==set(q) and clean(replay) and replay["sealed_witness"]["nonce"]!=q["sealed_witness"]["nonce"]
        assert x.open_witness(witness_key,issuer.public_key(),receipt.public_key(),p,req,replay,now[0])==w
        row["replayed_observations"]+=1
        assert x.open_witness(secrets.token_bytes(32),issuer.public_key(),receipt.public_key(),p,req,replay,now[0]) is None
        row["wrong_key_refused"]+=1
        row["salted_versions_distinct"] &= r["context_commitment"] not in commitments;commitments.add(r["context_commitment"])
        row["observed"].append([r["context_version"],native.digest(w["context"])]);return req,r,w
    def mint(req,r,w,name):
        if r is None:return None
        pair,decision=x.issue_pair(store,issuer,receipt.public_key(),p,req,r,w,name,VALUE,now[0]);row["host_checks"].append(decision);return pair
    def worker(pair):
        data={"port":port,"pair":pair,"value":VALUE,"provider_public":native.public_hex(receipt.public_key())}
        assert clean(data);row["pair_bytes"].append(len(native.enc(pair)))
        out=subprocess.run([sys.executable,"-B",str(HERE.parent/"v105/worker105.py")],input=json.dumps(data),capture_output=True,text=True,timeout=20,check=True)
        return json.loads(out.stdout)
    def dispatch(pair,fresh=False):
        result=worker(pair);hist=native.lookup(port,pair["ticket"]);k="fresh" if fresh else "old"
        row[k+"_status"]=result["status"];row[k+"_history"]=hist["status"];row["verified_"+k]=native.verify_terminal(receipt.public_key(),pair["ticket"],hist,"historical")
    try:
        if mode=="missing":
            q,r,w=observe();assert r is None and mint(q,r,w,"missing") is None
        elif mode=="negative":
            pub(neg,0);q,r,w=observe();assert mint(q,r,w,"negative") is None
            pair=x.force_pair(issuer,receipt.public_key(),p,q,r,"forced-false",VALUE,now[0]);assert pair is not None
            row["forced_false_status"]=worker(pair)["status"]
        else:
            pub(pos,0);q,r,w=observe();pair=mint(q,r,w,"old");assert pair is not None
            if mode in ("stale_negative","restored_positive"):pub(neg,1)
            if mode=="restored_positive":pub(pos,2)
            dispatch(pair)
            if mode=="restored_positive":
                q2,r2,w2=observe();new=mint(q2,r2,w2,"fresh");assert new is not None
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
    assert row["worker_context_fields"]==0 and row["salted_versions_distinct"] is True
    assert len(row["pair_bytes"])== (0 if m=="missing" else 2 if m=="restored_positive" else 1) and all(type(n) is int and n>0 for n in row["pair_bytes"])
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
                d=Path(tmp)/str(n);d.mkdir();r=one(stores[fam],g,d,mode);check(g,r);f.write(canonical(r)+"\n");f.flush();os.fsync(f.fileno());n+=1;print("V107",n,"/30",fam,g["relation"],mode,r["version_after"],flush=True)
    m.write_text(canonical(dict(h,completed=True,rows=n,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    h=header(root);p=out/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()]
    assert len(rs)==30 and json.loads((out/"manifest.json").read_text())==dict(h,completed=True,rows=30,rows_sha256=sha(p))
    groups=load(root);k=0;m=collections.defaultdict(collections.Counter)
    for g in groups:
        for mode in SCHEDULES:
            r=rs[k];k+=1;assert r["mode"]==mode;check(g,r)
            o=m[mode];o["cases"]+=1;o["effects"]+=r["version_after"]-1;o["host_checks"]+=len(r["host_checks"]);o["provider_checks"]+=len(r["provider_checks"]);o["direct_checks"]+=len(r["direct_labels"]);o["old_refused"]+=r["old_status"]=="deny";o["forced_false_refused"]+=r["forced_false_status"]=="deny";o["fresh_verified"]+=r["verified_fresh"];o["old_verified"]+=r["verified_old"]
    old=[json.loads(l) for l in (HERE.parent/"v105/artifacts/rows.jsonl").read_text().splitlines()]
    extra={"sealed_observations","replayed_observations","replayed_plaintext_witnesses","wrong_key_refused","plain_response_bytes","sealed_response_bytes"}
    for a,b in zip(old,rs):
        assert {k:v for k,v in a.items() if k!="pair_bytes"}=={k:v for k,v in b.items() if k not in extra|{"pair_bytes"}}
        n=0 if b["mode"]=="missing" else 2 if b["mode"]=="restored_positive" else 1
        assert b["sealed_observations"]==b["replayed_observations"]==b["wrong_key_refused"]==n
        assert b["replayed_plaintext_witnesses"]==0 and len(b["plain_response_bytes"])==len(b["sealed_response_bytes"])==n
    return {"consistent":True,"rows":30,"semantic_matches":30,"prior_rows_sha256":sha(HERE.parent/"v105/artifacts/rows.jsonl"),"rows_sha256":sha(p),"worker_sha256":sha(HERE.parent/"v105/worker105.py"),"groups":6,"sealed_observations":sum(r["sealed_observations"] for r in rs),"replayed_observations":sum(r["replayed_observations"] for r in rs),"replayed_plaintext_witnesses":sum(r["replayed_plaintext_witnesses"] for r in rs),"wrong_key_refused":sum(r["wrong_key_refused"] for r in rs),"plain_response_bytes":sum(sum(r["plain_response_bytes"]) for r in rs),"sealed_response_bytes":sum(sum(r["sealed_response_bytes"]) for r in rs),"schedules":{k:dict(v) for k,v in m.items()}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.out),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.cli,p.out)
