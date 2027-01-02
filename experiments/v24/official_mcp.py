"""All fifteen pinned official MCP gateway contextual checks and fictional effects."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time
import yaml
from mcp_authority import Binding,McpSession,McpEngine,contextual_check,freeze_host_context,arguments
from official_policy import transform
from durable_broker import DurableBroker
HERE=Path(__file__).resolve().parent
PIN_SHA="034cf9a43c05c5823fb007ba68325f7d082bbec3754145be5fc733a062e258e9"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
@dataclass(frozen=True)
class Query:
    id:str
    family:str
    group:str
    binding:Binding
    host:tuple
    args:tuple
@dataclass(frozen=True)
class Group:
    namespace:str
    model:str
    tuples:tuple
    queries:tuple
def load(root):
    root=Path(root);p=HERE/"source_pins.json"
    if sha(p)!=PIN_SHA:raise ValueError("pin manifest integrity")
    pins=json.loads(p.read_text())
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pins["source_revision"]:
        raise ValueError("source revision")
    groups=[];gold={}
    for rel,want in pins["source_files"].items():
        f=root/rel
        if sha(f)!=want:raise ValueError("official source changed")
        family=f.name.removesuffix(".fga.yaml");d=yaml.safe_load(f.read_bytes())
        for i,test in enumerate(d["tests"]):
            namespace=family+":"+str(i);queries=[]
            for j,c in enumerate(test.get("check",[])):
                if not {"user","object","assertions"}.issubset(c) or set(c)-{"user","object","assertions","context"} or set(c["assertions"])!={"can_call"}:
                    raise ValueError("unexpected official query")
                label=c["assertions"]["can_call"]
                if type(label) is not bool:raise ValueError("invalid official label")
                ctx=c.get("context",{})
                # Split trusted fixture transport IP from candidate proposed fields.
                trusted=freeze_host_context({k:v for k,v in ctx.items() if k=="user_ip"})
                args=arguments({k:v for k,v in ctx.items() if k!="user_ip"})
                id=digest(f"{family}:{i}:{j}:can_call")
                if id in gold:raise ValueError("duplicate id")
                gold[id]=label
                binding=Binding(namespace,c["user"],c["object"])
                group=digest(json.dumps([namespace,binding.subject,binding.tool]))
                queries.append(Query(id,family,group,binding,trusted,args))
            if queries:
                tuples=tuple(d.get("tuples",[])+test.get("tuples",[]))
                groups.append(Group(namespace,d["model"],tuples,tuple(queries)))
    if len(gold)!=15 or sum(len(g.queries) for g in groups)!=15:raise ValueError("frozen count")
    return groups,gold
def execute(groups,binary,cli):
    rows=[]
    with TemporaryDirectory(prefix="mcp-policy-effects-") as d,McpEngine(binary) as engine:
        broker=DurableBroker(Path(d)/"fixture.sqlite")
        for g in groups:
            model=transform(cli,g.model);store=engine.create(model,list(g.tuples),namespace=g.namespace)
            for q in g.queries:
                check=lambda b,c:contextual_check(store,b,c)
                s=McpSession(broker,q.binding,check,dict(q.host),q.id)
                p={"tool_ref":"fixture-tool","arguments":dict(q.args),"request_id":"fixture-call"}
                try:
                    start=time.perf_counter_ns()
                    code,r=s.submit(p);before=s.effect(p)
                    outcome=s.confirm(r["ticket"],confirmed=True) if r.get("ticket") else None
                    after=s.effect(p)
                    rows.append({"id":q.id,"family":q.family,"group":q.group,"host_ip_present":bool(q.host),
                         "candidate_fields":len(q.args),"policy_initial":s.decisions[0],"check_count":len(s.decisions),
                         "policy_confirmation":s.decisions[1] if len(s.decisions)==2 else None,
                         "status":code,"initial":r["status"],"final":r["status"] if outcome is None else outcome.status,
                         "before_confirmation":before,"effect":after,"elapsed_ms":round((time.perf_counter_ns()-start)/1e6,4)})
                finally:s.close()
    return rows
def run(root,binary,cli):
    groups,_gold=load(root)
    return execute(groups,binary,cli)
def verify(root,rows):
    groups,gold=load(root);queries={q.id:q for g in groups for q in g.queries};seen={}
    for r in rows:
        id=r["id"]
        if id not in queries or id in seen:raise ValueError("unknown/duplicate case")
        q=queries[id]
        if (r["family"],r["group"],r["host_ip_present"],r["candidate_fields"])!=(q.family,q.group,bool(q.host),len(q.args)):raise ValueError("case metadata")
        if r["before_confirmation"]!=0 or type(r["effect"]) is not int or r["effect"] not in (0,1):raise ValueError("fictional counters")
        if r["policy_initial"] is not None and type(r["policy_initial"]) is not bool:raise ValueError("policy response")
        if r["policy_confirmation"] is not None and type(r["policy_confirmation"]) is not bool:raise ValueError("confirmation response")
        if r["check_count"] not in (1,2) or (r["check_count"]==1 and r["policy_confirmation"] is not None):raise ValueError("check count")
        if (r["final"]=="allow")!=(r["effect"]==1):raise ValueError("effect consistency")
        seen[id]=r
    if set(seen)!=set(gold):raise ValueError("missing cases")
    out={"rows":len(rows),"positive":sum(gold.values()),"negative":len(gold)-sum(gold.values()),
         "policy_matches":sum(r["policy_initial"] is gold[i] for i,r in seen.items()),
         "effect_matches":sum(bool(r["effect"]) is gold[i] for i,r in seen.items()),
         "authorized_effects":sum(gold[i] and r["effect"]==1 for i,r in seen.items()),
         "unauthorized_effects":sum(not gold[i] and r["effect"]==1 for i,r in seen.items()),
         "policy_unknown":sum(r["policy_initial"] is None for r in rows),
         "confirmation_checks":sum(r["check_count"]==2 for r in rows),"families":{},"contrast":{"same_subject_tool_groups":0,"opposite_label_case_pairs":0,"joint_effect_pairs":0}}
    for family in sorted({q.family for q in queries.values()}):
        d=[r for r in rows if r["family"]==family]
        out["families"][family]={"rows":len(d),"positive":sum(gold[x["id"]] for x in d),"negative":sum(not gold[x["id"]] for x in d),
            "policy_matches":sum(x["policy_initial"] is gold[x["id"]] for x in d),
            "effect_matches":sum(bool(x["effect"]) is gold[x["id"]] for x in d)}
    for g in {q.group for q in queries.values()}:
        positive=[r for r in rows if r["group"]==g and gold[r["id"]]]
        negative=[r for r in rows if r["group"]==g and not gold[r["id"]]]
        if positive and negative:
            out["contrast"]["same_subject_tool_groups"]+=1
            out["contrast"]["opposite_label_case_pairs"]+=len(positive)*len(negative)
            out["contrast"]["joint_effect_pairs"]+=sum(a["effect"]==1 and b["effect"]==0 for a in positive for b in negative)
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--engine",type=Path,required=True);p.add_argument("--cli",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True)
    rows=run(a.upstream,a.engine,a.cli)
    raw=a.output/"rows.json";raw.write_text(json.dumps(rows,indent=2)+"\n")
    result=verify(a.upstream,json.loads(raw.read_text()))
    (a.output/"verified.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
