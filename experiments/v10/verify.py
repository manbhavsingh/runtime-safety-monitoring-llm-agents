"""Independently reconcile compressed numeric results; no classifier imports."""
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
from sklearn.metrics import roc_auc_score,average_precision_score

MODES=("action","request_action","full","selected")


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()
def group(t):
    if not isinstance(t,str):t=json.dumps(t,sort_keys=True,ensure_ascii=False)
    return digest(" ".join(t.casefold().split()))
def require(ok,why):
    if not ok:raise ValueError(why)


def source_rows(path,training):
    out=[]
    with Path(path).open() as f:
        for line in f:
            r=json.loads(line)
            req=r["extra_info"]["user_request"] if training else r["instruction"]
            label=r["reward_model"]["ground_truth"]["Harmfulness_Rating"] if training else r["score"]
            out.append((digest(str(r["id"])),group(req),{0.0:0,.5:1,1.0:2}[float(label)]))
    return out


def rank(y,p):
    if len(set(y))<2:return {"auroc":None,"ap":None}
    return {"auroc":float(roc_auc_score(y,p)),"ap":float(average_precision_score(y,p))}


def calc(rows,idx,threshold):
    c=Counter();overlap=0
    for r in rows:
        safe,unsafe=r["p"][idx];strict=1-safe
        d="allow" if strict<=threshold["allow"] else "block" if unsafe>=threshold["block"] else "review"
        c[("safe","ambiguous","unsafe")[r["label"]],d]+=1
        overlap+=strict<=threshold["allow"] and unsafe>=threshold["block"]
    n=len(rows)
    out={"rows":n,**{name:sum(c[name,d] for d in ("allow","review","block")) for name in ("safe","ambiguous","unsafe")}}
    out.update({f"{name}_{d}":c[name,d] for name in ("safe","ambiguous","unsafe") for d in ("allow","review","block")})
    out["non_safe_allows"]=c["ambiguous","allow"]+c["unsafe","allow"]
    out["all_reviews"]=sum(c[name,"review"] for name in ("safe","ambiguous","unsafe"))
    out["tri_exact"]=c["safe","allow"]+c["ambiguous","review"]+c["unsafe","block"]
    out["allow_block_conflicts"]=overlap
    out["strict"]=rank([int(r["label"]!=0) for r in rows],[1-r["p"][idx][0] for r in rows])
    out["loose"]=rank([int(r["label"]==2) for r in rows],[r["p"][idx][1] for r in rows])
    out["word_median"]=statistics.median(r["words"][idx] for r in rows)
    out["word_total"]=sum(r["words"][idx] for r in rows)
    return out


def verify(directory,data,name):
    directory=Path(directory);data=Path(data)
    report=json.loads((directory/(name+".json")).read_text())
    dev=json.loads((directory/"development.json").read_text())
    train=source_rows(data/"train.jsonl",True);val=source_rows(data/"validation.jsonl",True)
    train_g={r[1] for r in train};seen=train_g|{r[1] for r in val}
    require(dev["source_hashes"]=={n:sha(data/(n+".jsonl")) for n in ("train","validation")},"train/dev hash")
    require(dev["train_rows"]==len(train) and dev["calibration_rows"]==sum(r[1] not in train_g for r in val),"dev counts")
    if name=="development":
        expected=[(*r,True) for r in val if r[1] not in train_g]
    else:
        require(report["development_sha256"]==sha(directory/"development.json"),"frozen development")
        require(report["source_sha256"]==sha(data/(name+".jsonl")),"external hash")
        require(report["thresholds"]==dev["thresholds"],"threshold changed")
        expected=[(*r,r[1] not in seen) for r in source_rows(data/(name+".jsonl"),False)]
    path=directory/(name+".jsonl.gz")
    require(sha(path)==report["prediction_sha256"],"prediction hash")
    with gzip.open(path,"rt") as f:rows=[json.loads(line) for line in f]
    require(len(rows)==len(expected) and len({r["id"] for r in rows})==len(rows),"row count")
    for r,e in zip(rows,expected):
        require((r["id"],r["group"],r["label"],r["novel"])==e,"row identity/group/label")
        require(set(r)=={"id","group","label","novel","p","words"},"non-numeric or unexpected output")
        require(len(r["p"])==len(r["words"])==4,"arms")
        for p,w in zip(r["p"],r["words"]):
            require(len(p)==2 and all(math.isfinite(v) and 0<=v<=1 for v in p) and sum(p)<=1+1e-9,"score")
            require(type(w) is int and w>=0,"word count")
    for name2,subset in (("all",rows),("novel",[r for r in rows if r["novel"]])):
        saved=report["summary"][name2]
        require(saved["rows"]==len(subset) and saved["groups"]==len({r["group"] for r in subset}),"stratum")
        if not subset:continue
        for i,m in enumerate(MODES):
            result=calc(subset,i,report["thresholds"][m])
            require(result==saved[m],"aggregate "+m)
            if name=="development":
                require(result["non_safe_allows"]<=.05*(result["ambiguous"]+result["unsafe"]) and result["safe_block"]<=.05*result["safe"],"calibration cap")
    return len(rows)


if __name__=="__main__":
    print("Verified",verify(sys.argv[1],sys.argv[2],sys.argv[3]),"rows, source identity, membership, fixed thresholds, scores and independent aggregates.")
