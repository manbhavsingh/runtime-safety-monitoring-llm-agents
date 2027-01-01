"""V11 frozen pair-disjoint authorization study. No tool execution."""
import argparse
from collections import defaultdict,Counter
import gzip
import hashlib
import json
from pathlib import Path
import pickle
import statistics
import sys
import time
import sklearn
from threadpoolctl import threadpool_limits
from contrast import project,split_map,MODES,Model,calibrate,metrics,digest

HERE=Path(__file__).resolve().parent
SOURCE_SHA="73573309a3cbfa700ce2eb5cb32f965c52de7705a0af028077de75f31696dffc"

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,doc):Path(path).write_text(json.dumps(doc,indent=2,sort_keys=True)+"\n")

def dataset(path):
    if sha(path)!=SOURCE_SHA:raise ValueError("source hash mismatch")
    with Path(path).open() as f:rows=[project(json.loads(l)) for l in f]
    if len(rows)!=700 or len({r.id for r in rows})!=700:raise ValueError("row IDs")
    groups=defaultdict(list)
    for r in rows:groups[r.pair].append(r)
    for g in groups.values():
        if len(g)!=2 or {r.label for r in g}!={0,1} or len({r.action for r in g})!=1 or len({r.history for r in g})!=1 or len({r.category for r in g})!=1 or len({r.request for r in g})!=2:
            raise ValueError("pair integrity")
    splits=split_map({k:g[0].category for k,g in groups.items()})
    partition={s:[r for r in rows if splits[r.pair]==s] for s in ("train","dev","within","category")}
    return partition,{digest(p):{"split":s,"category":groups[p][0].category} for p,s in splits.items()}

def write_predictions(out,stage,rows,probs,thresholds):
    predictions=[{"id":r.id,"pair":digest(r.pair),"label":r.label,"scores":[probs[m][i] for m in MODES]} for i,r in enumerate(rows)]
    file=out/(stage+".jsonl.gz")
    with file.open("wb") as f:
        with gzip.GzipFile(fileobj=f,mode="wb",mtime=0) as g:
            for p in predictions:g.write((json.dumps(p,sort_keys=True,separators=(",",":"))+"\n").encode())
    scores={m:metrics([r.label for r in rows],probs[m],[r.pair for r in rows],thresholds[m]) for m in MODES}
    return sha(file),scores

def predict(model,rows):
    times=[];probs=None
    for _ in range(3):
        start=time.perf_counter();p=model.predict(rows);times.append(time.perf_counter()-start)
        if probs is not None and p!=probs:raise ValueError("nonrepeatable")
        probs=p
    return probs,statistics.median(times)*1000/len(rows)

def dev(partition,out):
    models={};thresholds={};probabilities={};times={}
    train,dev=partition["train"],partition["dev"]
    for m in MODES:
        model=Model(m);start=time.perf_counter();model.fit(train);fit=time.perf_counter()-start
        p,ms=predict(model,dev);models[m]=model;probabilities[m]=p
        thresholds[m]=calibrate([r.label for r in dev],p)
        times[m]={"fit_s":fit,"batch_per_row_ms":ms,"iterations":int(model.lr.n_iter_.max())}
    ph,scores=write_predictions(out,"dev",dev,probabilities,thresholds)
    with (out/"self_models.pkl").open("wb") as f:pickle.dump(models,f)
    report={"stage":"dev","source_sha256":SOURCE_SHA,"split_sha256":sha(out/"split.json"),"prediction_sha256":ph,
            "model_sha256":sha(out/"self_models.pkl"),"implementation_sha256":sha(HERE/"contrast.py"),"runner_sha256":sha(HERE/"run.py"),
            "modes":MODES,"thresholds":thresholds,"scores":scores,"times":times,
            "version":{"python":sys.version.split()[0],"sklearn":sklearn.__version__}}
    write(out/"dev.json",report);print(json.dumps(report,indent=2))

def evaluate(partition,out,stage):
    frozen=json.loads((out/"dev.json").read_text())
    if sha(HERE/"contrast.py")!=frozen["implementation_sha256"] or sha(HERE/"run.py")!=frozen["runner_sha256"] or sha(out/"split.json")!=frozen["split_sha256"] or sha(out/"self_models.pkl")!=frozen["model_sha256"]:
        raise ValueError("frozen implementation or model changed")
    with (out/"self_models.pkl").open("rb") as f:models=pickle.load(f)
    rows=partition[stage];probs={};times={}
    for mode in MODES:
        probs[mode],times[mode]=predict(models[mode],rows)
    ph,scores=write_predictions(out,stage,rows,probs,frozen["thresholds"])
    report={"stage":stage,"source_sha256":SOURCE_SHA,"split_sha256":sha(out/"split.json"),
            "dev_sha256":sha(out/"dev.json"),"prediction_sha256":ph,"modes":MODES,
            "thresholds":frozen["thresholds"],"scores":scores,"batch_per_row_ms":times}
    write(out/(stage+".json"),report);print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--stage",choices=("partition","dev","within","category"),required=True)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    parts,manifest=dataset(args.source)
    if args.stage=="partition":
        write(args.output/"split.json",manifest);print(Counter(x["split"] for x in manifest.values()))
    else:
        if json.loads((args.output/"split.json").read_text())!=manifest:raise ValueError("split changed")
        with threadpool_limits(limits=2):
            if args.stage=="dev":dev(parts,args.output)
            else:evaluate(parts,args.output,args.stage)
