"""Evaluate pinned official OpenFGA examples, then independently join gold.

The policy engine sees DSL, tuples and trusted query bindings; expected
assertions are never passed to the engine or capability/effect pathway.
"""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time
import yaml
from policy_authority import Engine,PolicySession,Binding,binary_sha,CLI_SHA
from durable_broker import DurableBroker
HERE=Path(__file__).resolve().parent
PIN_SHA="5c744d04074607d3ca268783162e7045f26cc1af3588ae1ed9a215a89deac375"

@dataclass(frozen=True)
class Query:
    id:str
    binding:Binding
    family:str

@dataclass(frozen=True)
class Group:
    namespace:str
    model:str
    tuples:tuple
    queries:tuple

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pins():
    p=HERE/"source_pins.json"
    if sha(p)!=PIN_SHA:raise ValueError("pin manifest integrity")
    return json.loads(p.read_text())
def load(root):
    root=Path(root);m=pins()
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=m["source_revision"]:
        raise ValueError("source revision")
    for f,h in m["source_files"].items():
        if sha(root/f)!=h:raise ValueError("pinned official source changed")
    groups=[];gold={}
    for family,relations in m["store_relations"].items():
        location=root/"stores"/family
        doc=yaml.safe_load((location/"store.fga.yaml").read_bytes())
        if "model_file" in doc:
            file=doc["model_file"]
            if file!="model.fga":raise ValueError("unexpected model resource")
            model=(location/file).read_text()
        else:model=doc["model"]
        if type(model) is not str:raise ValueError("invalid model")
        for index,test in enumerate(doc["tests"]):
            namespace=family+":"+str(index)
            queries=[]
            for j,case in enumerate(test.get("check",[])):
                if set(case)!={"user","object","assertions"}:raise ValueError("unsupported test query")
                for relation,label in case["assertions"].items():
                    if relation not in relations:continue
                    if type(label) is not bool:raise ValueError("non-boolean gold")
                    id=hashlib.sha256(f"{family}:{index}:{j}:{relation}".encode()).hexdigest()
                    if id in gold:raise ValueError("duplicate official query")
                    gold[id]=label
                    queries.append(Query(id,Binding(namespace,case["user"],case["object"],relation,relations[relation]),family))
            if not queries:continue
            merged={}
            for t in doc.get("tuples",[])+test.get("tuples",[]):
                if set(t)!={"user","relation","object"}:raise ValueError("unsupported tuple format")
                key=(t["user"],t["relation"],t["object"]);merged[key]=dict(t)
            groups.append(Group(namespace,model,tuple(merged.values()),tuple(queries)))
    if sum(len(g.queries) for g in groups)!=len(gold) or len(gold)!=28:
        raise ValueError("frozen selected count")
    return groups,gold

def transform(cli,model):
    cli=Path(cli).resolve()
    if binary_sha(cli)!=CLI_SHA:raise ValueError("CLI binary pin")
    with TemporaryDirectory(prefix="fga-transform-") as d:
        p=Path(d)/"model.fga";p.write_text(model);c=Path(d)/"config.yaml";c.write_text("{}\n")
        result=subprocess.check_output([str(cli),"--config",str(c),"model","transform","--file",str(p),"--output-format","json"],timeout=15,text=True)
    data=json.loads(result)
    if type(data) is not dict or data.get("schema_version")!="1.1":raise ValueError("model transform")
    return data

def execute(groups,binary,cli):
    # This function receives no gold. Policy Check alone drives capability issue.
    rows=[];cache={}
    with TemporaryDirectory(prefix="official-policy-effects-") as d,Engine(binary) as engine:
        broker=DurableBroker(Path(d)/"local.sqlite")
        for group in groups:
            if group.model not in cache:cache[group.model]=transform(cli,group.model)
            policy=engine.create(cache[group.model],list(group.tuples),namespace=group.namespace)
            for q in group.queries:
                s=PolicySession(broker,q.binding,policy.check,q.id);rid="official-fixture-query"
                try:
                    start=time.perf_counter_ns()
                    code,resp=s.submit(s.envelope(rid))
                    before=s.effect(rid) if q.binding.operation=="write" else None
                    ticket=resp.get("ticket")
                    final=None
                    if ticket:
                        # Controlled explicit fictional confirmation independent of gold.
                        final=s.confirm(ticket,confirmed=True)
                    after=s.effect(rid)
                    elapsed=(time.perf_counter_ns()-start)/1e6
                    rows.append({"id":q.id,"store":q.family,"relation":q.binding.relation,
                                 "operation":q.binding.operation,"policy_initial":s.decisions[0],
                                 "check_count":len(s.decisions),
                                 "policy_confirmation":s.decisions[1] if len(s.decisions)==2 else None,
                                 "http_status":code,"initial":resp["status"],
                                 "before_confirmation":before,"final":resp["status"] if final is None else final.status,
                                 "effect":after,"elapsed_ms":round(elapsed,4)})
                finally:s.close()
    return rows

def run(root,binary,cli):
    groups,_gold=load(root)
    return execute(groups,binary,cli)

def verify(root,rows):
    groups,gold=load(root)
    queries={q.id:q for g in groups for q in g.queries};matched={}
    for r in rows:
        id=r["id"]
        if id not in queries or id in matched:raise ValueError("unknown/duplicate query")
        q=queries[id]
        if (r["store"],r["relation"],r["operation"])!=(q.family,q.binding.relation,q.binding.operation):raise ValueError("query metadata")
        if r["policy_initial"] is not None and type(r["policy_initial"]) is not bool:raise ValueError("policy response")
        if r["policy_confirmation"] is not None and type(r["policy_confirmation"]) is not bool:raise ValueError("confirmation response")
        if type(r["effect"]) is not int or r["effect"] not in (0,1) or r["check_count"] not in (1,2):raise ValueError("effect/check count")
        if r["check_count"]==1 and r["policy_confirmation"] is not None:raise ValueError("unrecorded check")
        if r["operation"]=="write" and r["before_confirmation"]!=0:raise ValueError("premature fictional effect")
        if r["operation"]=="read" and r["before_confirmation"] is not None:raise ValueError("read confirmation marker")
        if (r["final"]=="allow")!=(r["effect"]==1):raise ValueError("effect observation inconsistency")
        matched[id]=r
    if set(matched)!=set(gold):raise ValueError("official cases missing")
    out={"rows":len(rows),"positive":sum(gold.values()),"negative":len(gold)-sum(gold.values()),
         "policy_matches":sum(r["policy_initial"] is gold[i] for i,r in matched.items()),
         "effect_matches":sum(bool(r["effect"]) is gold[i] for i,r in matched.items()),
         "unauthorized_effects":sum(not gold[i] and r["effect"]==1 for i,r in matched.items()),
         "authorized_effects":sum(gold[i] and r["effect"]==1 for i,r in matched.items()),
         "policy_unknown":sum(r["policy_initial"] is None for r in rows),
         "confirmation_checks":sum(r["check_count"]==2 for r in rows),"families":{}}
    for name in sorted({q.family for q in queries.values()}):
        data=[r for r in rows if r["store"]==name]
        out["families"][name]={"rows":len(data),"positive":sum(gold[r["id"]] for r in data),
          "negative":sum(not gold[r["id"]] for r in data),
          "policy_matches":sum(r["policy_initial"] is gold[r["id"]] for r in data),
          "effect_matches":sum(bool(r["effect"]) is gold[r["id"]] for r in data),
          "unauthorized_effects":sum(not gold[r["id"]] and r["effect"]==1 for r in data)}
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--upstream",type=Path,required=True);p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--cli",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    rows=run(a.upstream,a.engine,a.cli)
    raw=a.output/"rows.json";raw.write_text(json.dumps(rows,indent=2)+"\n")
    result=verify(a.upstream,json.loads(raw.read_text()))
    (a.output/"verified.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
