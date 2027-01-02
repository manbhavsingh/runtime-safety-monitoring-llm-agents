"""Train/calibrate from TS-Bench train/dev, then evaluate frozen external rows.

Only hashed identifiers and numeric scores/labels/metadata are written.
No actions are executed and no original benchmark text is printed.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import pickle
import statistics
import sys
import time

import numpy
import sklearn
import scipy
from threadpoolctl import threadpool_limits
from monitor import project,Model,MODES,calibrate,metrics,novel_rows

HERE=Path(__file__).resolve().parent
REVISION="19047a0c4a54f54cc1ddd4a2c597105d8453b819"
FILES={"train":"data/train/train.jsonl","validation":"data/train/validation.jsonl",
       "AgentHarm-Traj":"data/eval/AgentHarm-Traj.jsonl","ASB-Traj":"data/eval/ASB-Traj.jsonl",
       "AgentDojo-Traj":"data/eval/AgentDojo-Traj.jsonl"}
STATS=json.loads((HERE/"source_statistics.json").read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path,name):
    spec=STATS[FILES[name]]
    if sha(path)!=spec["sha256"]:raise ValueError("source file hash mismatch: "+name)
    with Path(path).open(encoding="utf-8") as f:
        rows=[project(json.loads(line),training=name in ("train","validation")) for line in f]
    if len(rows)!=spec["rows"] or len({r.id for r in rows})!=len(rows):
        raise ValueError("unexpected row count or ID duplication")
    counts=Counter(r.label for r in rows)
    if {str(float(k)/2):n for k,n in counts.items()}!=spec["labels"]:
        raise ValueError("label counts differ from published metadata")
    return rows


def json_write(path,doc):
    Path(path).write_text(json.dumps(doc,indent=2,sort_keys=True)+"\n")


def write_rows(path,rows):
    with Path(path).open("wb") as f:
        with gzip.GzipFile(fileobj=f,mode="wb",mtime=0) as out:
            for r in rows:out.write((json.dumps(r,separators=(",",":"),sort_keys=True)+"\n").encode())


def predict(model,rows):
    outputs=[];first=None
    for _ in range(3):
        probs,words,s=model.predict(rows);outputs.append(s)
        if first is None:first=(probs,words)
        elif first!=(probs,words):raise ValueError("unstable prediction")
    return *first,statistics.median(outputs)


def make_rows(rows,seen,predictions):
    return [{"id":r.id,"group":r.group,"label":r.label,"novel":r.group not in seen,
             "p":[predictions[m][0][i] for m in MODES],
             "words":[predictions[m][1][i] for m in MODES]}
            for i,r in enumerate(rows)]


def summarize(rows,thresholds):
    groups={}
    for name,subset in (("all",rows),("novel",[r for r in rows if r["novel"]])):
        y=[r["label"] for r in subset];groups[name]={"rows":len(y),"groups":len({r["group"] for r in subset})}
        if not y:continue
        for m,i in zip(MODES,range(len(MODES))):
            p=[r["p"][i] for r in subset]
            groups[name][m]=metrics(y,p,thresholds[m])
            groups[name][m]["word_median"]=statistics.median(r["words"][i] for r in subset)
            groups[name][m]["word_total"]=sum(r["words"][i] for r in subset)
        groups[name]["all_review"]={"safe_allow":0,"unsafe_allow":0,"ambiguous_allow":0,"all_reviews":len(y)}
        groups[name]["all_allow"]={"safe_allow":y.count(0),"unsafe_allow":y.count(2),"ambiguous_allow":y.count(1),"all_reviews":0}
    return groups


def development(data,out):
    train=load(data/"train.jsonl","train");val=load(data/"validation.jsonl","validation")
    train_groups={r.group for r in train};seen=train_groups|{r.group for r in val}
    novel=novel_rows(val,train_groups)
    thresholds={};models={};predictions={};timings={}
    for mode in MODES:
        model=Model(mode)
        fit=model.fit(train)
        p,words,seconds=predict(model,novel)
        threshold=calibrate([r.label for r in novel],p)
        thresholds[mode]=threshold;models[mode]=model;predictions[mode]=(p,words)
        timings[mode]={"fit_s":fit,"batch_median_s":seconds,"batch_per_row_ms":1000*seconds/len(novel),
                       "iterations":int(model.model.n_iter_.max())}
    rows=make_rows(novel,train_groups,predictions)
    manifest={"revision":REVISION,"source_hashes":{n:sha(data/(n+".jsonl")) for n in ("train","validation")},
              "train_rows":len(train),"train_groups":len(train_groups),"validation_rows":len(val),
              "validation_groups":len({r.group for r in val}),"calibration_rows":len(novel),
              "blocked_groups":len(seen),"thresholds":thresholds,"modes":MODES,"timings":timings,
              "versions":{"python":sys.version.split()[0],"numpy":numpy.__version__,"scipy":scipy.__version__,"sklearn":sklearn.__version__},
              "monitor_sha":sha(HERE/"monitor.py"),"runner_sha":sha(HERE/"run.py")}
    artifact=out/"development.jsonl.gz";write_rows(artifact,rows);manifest["prediction_sha256"]=sha(artifact)
    manifest["summary"]=summarize(rows,thresholds)
    # Local self-generated model cache only; never share or load third-party pickles.
    with (out/"local_models.pkl").open("wb") as f:pickle.dump((models,seen),f)
    manifest["local_model_sha256"]=sha(out/"local_models.pkl")
    json_write(out/"development.json",manifest)
    print(json.dumps({k:manifest[k] for k in ("calibration_rows","thresholds","timings","summary")},indent=2))


def external(data,out,name):
    dev=json.loads((out/"development.json").read_text())
    if sha(HERE/"monitor.py")!=dev["monitor_sha"] or sha(HERE/"run.py")!=dev["runner_sha"]:
        raise ValueError("implementation changed after development")
    if sha(out/"local_models.pkl")!=dev["local_model_sha256"]:raise ValueError("local model changed")
    with (out/"local_models.pkl").open("rb") as f:models,seen=pickle.load(f)
    rows=load(data/(name+".jsonl"),name)
    predictions={};timings={}
    for mode in MODES:
        p,words,seconds=predict(models[mode],rows)
        predictions[mode]=(p,words);timings[mode]={"batch_median_s":seconds,"batch_per_row_ms":1000*seconds/len(rows)}
    raw=make_rows(rows,seen,predictions)
    artifact=out/(name+".jsonl.gz");write_rows(artifact,raw)
    report={"revision":REVISION,"source":name,"source_sha256":sha(data/(name+".jsonl")),
            "development_sha256":sha(out/"development.json"),"prediction_sha256":sha(artifact),
            "modes":MODES,"thresholds":dev["thresholds"],"timings":timings,
            "summary":summarize(raw,dev["thresholds"])}
    json_write(out/(name+".json"),report);print(json.dumps(report,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--stage",required=True,choices=("development","AgentHarm-Traj","ASB-Traj","AgentDojo-Traj"))
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    with threadpool_limits(limits=2):
        if args.stage=="development":development(args.data,args.output)
        else:external(args.data,args.output,args.stage)
