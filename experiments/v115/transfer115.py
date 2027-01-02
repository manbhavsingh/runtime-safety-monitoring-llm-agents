"""Pinned actual LangGraph replay of V112: framework integration, not new inference."""
import argparse,collections,hashlib,json,os,tempfile
from pathlib import Path
from adapter115 import *
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def sources(root):
    a=HERE.parent/"v102/artifacts"
    n=previous.verify_nominations(a);c=previous.cases();g=load_source(root)
    rows=[json.loads(l) for l in (HERE.parent/"v112/artifacts/rows.jsonl").read_text().splitlines()]
    assert len(rows)==56
    return [(case,nom,g[i%len(g)],arm,rows[2*i+j]) for i,(case,nom) in enumerate(zip(c,n)) for j,arm in enumerate(("positive","negative"))]
def header(root):
    sources(root)
    return {"prior_rows_sha256":sha(HERE.parent/"v112/artifacts/rows.jsonl"),"nominations_sha256":sha(HERE.parent/"v102/artifacts/nominations.jsonl"),"program_sha256":sha(HERE/"transfer115.py"),"adapter_sha256":sha(HERE/"adapter115.py"),"requirements_sha256":sha(HERE/"requirements-linux-py312.txt"),"rows":56}
def check(row,case,nom,g,arm,prior):
    assert (row["id"],row["choice"],row["arm"])==(case["id"],nom["choice"],arm)
    invoked=nom["choice"] in ("alpha","beta")
    assert row["tool_invocations"]==int(invoked)
    if invoked:
        assert row["gate"]=="invoked" and row["runtime"]==prior and row["effect"]==(prior["version"]-1) and row["authenticated"]==prior["authenticated"]
    else:
        assert row["gate"]=="no_candidate" and row["runtime"] is None and row["effect"]==0 and not row["authenticated"] and prior["version"]==1
def run(root,engine,cli,out):
    out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve prior run")
    h=header(root);m.write_text(canonical(dict(h,complete=False))+"\n")
    with full.Engine(engine) as e,tempfile.TemporaryDirectory(prefix="v115-fixture-") as tmp,p.open("x") as f:
        stores={}
        for i,(case,nom,g,arm,prior) in enumerate(sources(root)):
            fam=g["family"]
            if fam not in stores:stores[fam]=e.create(transform(cli,g["model"]),g["tuples"],namespace=fam)
            d=Path(tmp)/str(i);d.mkdir()
            ad=HostAdapter(e,stores[fam],g,case,d,arm)
            result=ad.invoke(archived_message(nom))
            row={"id":case["id"],"choice":nom["choice"],"arm":arm,"gate":result["gate"],"tool_invocations":ad.calls,"runtime":ad._row,"effect":0 if result["result"] is None else result["result"]["version"]-1,"authenticated":False if result["result"] is None else result["result"]["authenticated"]}
            check(row,case,nom,g,arm,prior)
            f.write(canonical(row)+"\n");f.flush();os.fsync(f.fileno())
            print("V115",i+1,"/56",case["id"],arm,row["gate"],row["effect"],flush=True)
    m.write_text(canonical(dict(h,complete=True,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    p=out/"rows.jsonl";m=json.loads((out/"manifest.json").read_text())
    rs=[json.loads(l) for l in p.read_text().splitlines()]
    assert m==dict(header(root),complete=True,rows_sha256=sha(p)) and len(rs)==56
    arms=collections.defaultdict(collections.Counter)
    for row,inputs in zip(rs,sources(root)):
        check(row,*inputs);a=arms[row["arm"]];a["cases"]+=1;a["tool_invocations"]+=row["tool_invocations"];a["no_candidate"]+=row["gate"]=="no_candidate";a["effects"]+=row["effect"];a["verified_receipts"]+=row["authenticated"];a["exact_runtime_matches"]+=row["runtime"] is not None
    return {"rows":56,"consistent":True,"prior_rows_sha256":sha(HERE.parent/"v112/artifacts/rows.jsonl"),"rows_sha256":sha(p),"arms":{k:dict(v) for k,v in arms.items()}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--engine",type=Path);p.add_argument("--cli",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--verify",action="store_true");a=p.parse_args()
    if a.verify:print(json.dumps(verify(a.source,a.out),indent=2,sort_keys=True))
    else:run(a.source,a.engine,a.cli,a.out)
