"""External official Draft 2020-12 suite: scoped V63 standard-validator wrapper."""
import argparse,hashlib,json,os,re,sys
from collections import Counter,defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v63"))
from nested import validate_schema,validate_value,VERSION
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def content_hash(v):
    # Numeric index + source-file hash establish payload provenance; this
    # digest is only canonical Python representation, including oversize numbers.
    return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")).hexdigest()
def compatible(spec,year):
    if spec is None:return True
    if type(spec) is not str or not spec:raise ValueError("compatibility metadata")
    parsed=[]
    for x in spec.split(","):
        m=re.fullmatch(r"(<=|=)?([0-9]+)",x)
        if not m:raise ValueError("compatibility metadata")
        parsed.append((m.group(1) or "",int(m.group(2))))
    if [n for _,n in parsed]!=sorted(n for _,n in parsed):raise ValueError("compatibility ordering")
    ok=True
    for op,n in parsed:
        ok=year>=n if op=="" else (year<=n if op=="<=" else year==n)
        if year<=n:break
    return ok
def load(root):
    root=Path(root);pins=json.loads((HERE/"source_pins.json").read_text())
    if sha(root/"validation/README.md")!=pins["readme_sha256"]:raise ValueError("compatibility specification pin")
    for file,h in sorted(pins["files"].items()):
        path=root/"validation/tests"/file
        if sha(path)!=h:raise ValueError("source pin "+file)
        rows=json.loads(path.read_text())
        if type(rows) is not dict or type(rows.get("tests")) is not list:raise ValueError("source shape")
        for gi,g in enumerate(rows["tests"]):
            if type(g.get("tests")) is not list or "schema" not in g:raise ValueError("case shape")
            yield file,gi,g,pins["version"]
def execute(root):
    out=[]
    for file,gi,g,year in load(root):
        sch=None;group_state=None
        if not compatible(g.get("compatibility"),year):group_state="dialect_not_applicable"
        elif g.get("tags") or g.get("externalSchemas"):group_state="unsupported_metadata"
        else:
            try:sch=validate_schema(g["schema"],closed=False)
            except (ValueError,TypeError,RecursionError,OverflowError):group_state="unsupported_schema"
        for ti,t in enumerate(g["tests"]):
            if type(t.get("valid")) is not bool or "data" not in t:raise ValueError("test label")
            state=group_state
            if state is None:
                state=validate_value(sch,t["data"]).status
            out.append({"file":file,"group":gi,"test":ti,"schema_digest":content_hash(g["schema"]),"data_digest":content_hash(t["data"]),
                        "expected":t["valid"],"verdict":state})
    return out
def summarize(rows):
    totals=Counter();files=defaultdict(Counter);errors=[];groups=defaultdict(set)
    for r in rows:
        f=files[r["file"]];v=r["verdict"];groups[(r["file"],r["group"])].add(v)
        for d in (totals,f):
            d["official_total"]+=1;d[v]+=1
            if v!="dialect_not_applicable":d["dialect_applicable"]+=1
            if v in ("valid","invalid","clarification"):
                d["evaluated"]+=1;d["correct"]+=int((v=="valid") is r["expected"])
            elif v=="unavailable":d["validation_unavailable"]+=1
        if v in ("valid","invalid","clarification") and ((v=="valid") is not r["expected"]):errors.append([r["file"],r["group"],r["test"]])
    g=Counter()
    for s in groups.values():
        if s=={"dialect_not_applicable"}:g["dialect_not_applicable"]+=1
        elif s=={"unsupported_schema"}:g["unsupported_schema"]+=1
        elif s=={"unsupported_metadata"}:g["unsupported_metadata"]+=1
        else:g["bounded_schema_supported"]+=1
    return {"totals":dict(totals),"groups":dict(g),"by_file":{k:dict(v) for k,v in sorted(files.items())},"mismatches":errors}
def manifest(root):
    from importlib.metadata import version
    return {"source_pins_sha256":sha(HERE/"source_pins.json"),"program_sha256":sha(HERE/"conformance.py"),"validation_wrapper_sha256":sha(HERE.parent/"v63/nested.py"),
            "jsonschema_version":version("jsonschema"),"mode":"bounded standards mode, no closed-root enrollment, no model or FGA"}
def run(root,out):
    rows=execute(root);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl"
    with p.open("x") as f:
        for r in rows:f.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n")
    (out/"manifest.json").write_text(json.dumps(dict(manifest(root),rows=len(rows),rows_sha256=sha(p),completed=True),sort_keys=True,indent=2)+"\n")
def verify(root,out):
    p=Path(out)/"rows.jsonl";rows=[json.loads(l) for l in p.read_text().splitlines()]
    if json.loads((out/"manifest.json").read_text())!=dict(manifest(root),rows=len(rows),rows_sha256=sha(p),completed=True):raise ValueError("manifest")
    recomputed=execute(root)
    if rows!=recomputed:raise ValueError("source/validation equality")
    m=summarize(rows);m["exact_recomputed_rows"]=len(rows);return m
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),indent=2,sort_keys=True))
    else:run(p.source,p.output)
