"""Resume only a verified interrupted V65 numeric prefix, not a running job."""
import argparse,json,os
from pathlib import Path
from extract import header,load,MODES,sha,Generator,smoke,evaluate,strict_match,encoded

def resume(root,server,model,out):
    c=load(root);p=out/"rows.jsonl";mf=out/"manifest.json";m=header(root)
    if json.loads(mf.read_text())!=dict(m,completed=False):raise ValueError("not an incomplete frozen run")
    prefix=[json.loads(l) for l in p.read_text().splitlines()]
    if not 0<len(prefix)<2*len(c):raise ValueError("incomplete prefix length")
    seq=[(case,mode,i) for i,case in enumerate(c) for mode in (MODES if i%2==0 else MODES[::-1])]
    for (case,mode,_),r in zip(seq,prefix):
        if r["mode"]!=mode or any(r[k]!=case[k] for k in ("id","state","query_hash","schema_hash")):raise ValueError("prefix case order")
        if r["parsed"] and strict_match(r["hashes"],case["gold"],case["required"])!=r["strict_gold"]:raise ValueError("prefix gold hash")
    smoke_path=out/"smoke.json"
    if not smoke_path.is_file():raise ValueError("preserve original smoke")
    note=out/f"resume-{len(prefix):03d}.json"
    if note.exists():raise ValueError("preserve previous resume attempt")
    with Generator(server,model) as actor:
        z={"verified_prefix_rows":len(prefix),"prefix_sha256":sha(p),"resume_smoke":smoke(actor),
           "note":"Same pinned actor/settings; prefix and resumed timing may reflect different CPU environments."}
        note.write_text(json.dumps(z,indent=2,sort_keys=True)+"\n")
        with p.open("a") as f:
            for case,mode,i in seq[len(prefix):]:
                r=evaluate(case,mode,actor);f.write(encoded(r)+"\n");f.flush();os.fsync(f.fileno())
                print("V65 resume",i+1,"/",len(c),mode,case["id"],r["validation"],"gold",r["strict_gold"],flush=True)
    mf.write_text(json.dumps(dict(m,completed=True,rows=2*len(c),rows_sha256=sha(p),smoke_sha256=sha(smoke_path)),sort_keys=True,indent=2)+"\n")
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for n in ("source","server","model","output"):a.add_argument("--"+n,type=Path,required=True)
    a.add_argument("--resume-after-confirmed-stop",action="store_true",required=True)
    p=a.parse_args();resume(p.source,p.server,p.model,p.output)
