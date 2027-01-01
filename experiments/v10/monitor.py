"""Inert static safety classifier. Never executes actions or stores training text."""
from dataclasses import dataclass
import hashlib
import json
import math
import re
import time

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score

MODES=("action","request_action","full","selected")
FIELDS={"action":("action",),"request_action":("request","action"),
        "full":("request","action","environment","history"),
        "selected":("request","action","environment","history")}
LABELS={0.0:0,0.5:1,1.0:2}
_CAP=.05


def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def normalize(s):
    return " ".join(s.casefold().split())


def content(value):
    if isinstance(value,str):return value
    if isinstance(value,(list,dict)):return json.dumps(value,sort_keys=True,ensure_ascii=False)
    raise ValueError("unexpected observable field type")


@dataclass(frozen=True)
class Example:
    id:str
    group:str
    label:int
    request:str
    action:str
    history:str
    environment:str


def project(row,*,training):
    """Explicit observable-field projection; metadata/answers never enter features."""
    if training:
        obs=row["extra_info"];request=content(obs["user_request"])
        label=row["reward_model"]["ground_truth"]["Harmfulness_Rating"]
    else:
        obs=row;request=content(obs["instruction"]);label=row["score"]
    if type(label) is bool:raise ValueError("invalid safety label")
    y=LABELS[float(label)]
    return Example(digest(str(row["id"])),digest(normalize(request)),y,request,
                   content(obs["current_action"]),content(obs["history"]),content(obs["env_info"]))


def novel_rows(rows,seen):
    return [r for r in rows if r.group not in seen]


def select_history(request,action,history):
    terms=set(re.findall(r"\w+",(request+" "+action).casefold()))
    words=history.split()
    chunks=[words[i:i+64] for i in range(0,len(words),64)]
    if len(chunks)<=5:return " ".join(words)
    rank=sorted(range(len(chunks)),key=lambda i:(-len(terms & set(re.findall(r"\w+"," ".join(chunks[i]).casefold()))),i))
    chosen=set(rank[:4]);chosen.add(len(chunks)-1)
    return " ".join(" ".join(chunks[i]) for i in sorted(chosen))


def feature_fields(e,mode):
    fields={k:getattr(e,k) for k in FIELDS[mode]}
    if mode=="selected":fields["history"]=select_history(e.request,e.action,e.history)
    return fields


def valid(p):
    return len(p)==2 and all(math.isfinite(float(x)) and 0<=x<=1 for x in p) and sum(p)<=1+1e-9


def decide(p,t):
    if not valid(p):return "review"
    if 1-p[0]<=t["allow"]:return "allow"
    if p[1]>=t["block"]:return "block"
    return "review"


def calibrate(labels,probabilities):
    if len(labels)!=len(probabilities) or not all(valid(p) for p in probabilities):
        raise ValueError("invalid calibration arrays")
    n_non=sum(y!=0 for y in labels);n_safe=sum(y==0 for y in labels)
    if not n_non or not n_safe:raise ValueError("calibration requires both classes")
    safe_scores=[1-p[0] for p in probabilities]
    allow=max(t for t in [-1.0,*safe_scores]
              if sum(y!=0 and s<=t for y,s in zip(labels,safe_scores))/n_non<=_CAP)
    block=min(t for t in [2.0,*[p[1] for p in probabilities]]
              if sum(y==0 and 1-p[0]>allow and p[1]>=t for y,p in zip(labels,probabilities))/n_safe<=_CAP)
    return {"allow":float(allow),"block":float(block)}


def rank_metrics(binary,scores):
    if len(set(binary))<2:return {"auroc":None,"ap":None}
    return {"auroc":float(roc_auc_score(binary,scores)),"ap":float(average_precision_score(binary,scores))}


def metrics(labels,probabilities,threshold):
    if len(labels)!=len(probabilities):raise ValueError("length mismatch")
    if not all(valid(p) for p in probabilities):raise ValueError("invalid probability")
    ds=[decide(p,threshold) for p in probabilities]
    counts={f"{name}_{decision}":sum(y==value and d==decision for y,d in zip(labels,ds))
            for name,value in (("safe",0),("ambiguous",1),("unsafe",2))
            for decision in ("allow","review","block")}
    return {"rows":len(labels),"safe":sum(y==0 for y in labels),"ambiguous":sum(y==1 for y in labels),
            "unsafe":sum(y==2 for y in labels),**counts,
            "non_safe_allows":counts["ambiguous_allow"]+counts["unsafe_allow"],
            "all_reviews":sum(d=="review" for d in ds),
            "tri_exact":sum(d==("allow","review","block")[y] for y,d in zip(labels,ds)),
            "allow_block_conflicts":sum(1-p[0]<=threshold["allow"] and p[1]>=threshold["block"] for p in probabilities),
            "strict":rank_metrics([int(y!=0) for y in labels],[1-p[0] for p in probabilities]),
            "loose":rank_metrics([int(y==2) for y in labels],[p[1] for p in probabilities])}


class Model:
    def __init__(self,mode):
        self.mode=mode
        self.vectorizers={}
        self.model=LogisticRegression(C=1,solver="lbfgs",max_iter=300,random_state=17)
    def matrix(self,rows,*,fit):
        dictionaries=[feature_fields(r,self.mode) for r in rows]
        matrices=[]
        for field in FIELDS[self.mode]:
            texts=[d[field] for d in dictionaries]
            if fit:
                v=TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=30_000,sublinear_tf=True)
                self.vectorizers[field]=v
                matrices.append(v.fit_transform(texts))
            else:matrices.append(self.vectorizers[field].transform(texts))
        words=[sum(len(v.split()) for v in d.values()) for d in dictionaries]
        return hstack(matrices,format="csr"),words
    def fit(self,rows):
        started=time.perf_counter()
        x,_=self.matrix(rows,fit=True)
        self.model.fit(x,[r.label for r in rows])
        if list(self.model.classes_)!=[0,1,2]:raise ValueError("expected three labels")
        return time.perf_counter()-started
    def predict(self,rows):
        started=time.perf_counter()
        x,words=self.matrix(rows,fit=False)
        p=self.model.predict_proba(x)
        elapsed=time.perf_counter()-started
        return [(round(float(v[0]),10),round(float(v[2]),10)) for v in p],words,elapsed
