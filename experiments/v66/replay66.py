"""Operational replay, exact actor argument hashes + trusted fixture + local policy."""
import argparse,json,math,os,sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v65"))
from extract import load,verify as verify65,reconstruct,field_hashes,sha,MODES
from nested import SchemaTool,NestedHost,NestedRuntime,ContractBroker,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope,encoded
from policy_authority import FGA_SHA
from client import call
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},
"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
NS="bfcl-actor-replay";USER="user:fixture"
def eligible(c,r):
    if c["state"]!="supported" or r["state"]!="supported" or r["validation"]!="valid" or r["strict_gold"] is not True:return None
    args=reconstruct(r["hashes"],c["gold"],c["required"])
    if args is None or field_hashes(args)!=r["hashes"]:raise ValueError("exact source hash reconstruction")
    return args
def prepare(src,original):
    verified=verify65(src,original)
    cases={c["id"]:c for c in load(src)}
    rows=[json.loads(l) for l in (Path(original)/"rows.jsonl").read_text().splitlines()]
    ordered=[]
    for r in rows:
        c=cases[r["id"]];i=int(c["id"].split("_")[-1]);args=eligible(c,r)
        item={"id":c["id"],"mode":r["mode"],"supported":c["state"]=="supported","validation":r["validation"],
              "strict_gold":r["strict_gold"],"policy":i%2==0,"args":args,"i":i}
        if item["supported"]:
            res=Resource(NS,"case-"+str(i),"document:case-"+str(i))
            t=SchemaTool.from_schema("case."+str(i),res,c["schema"])
            item["tool"]=t
            if args is not None and t.validate(args).status!="valid":raise ValueError("source reconstruction schema")
        ordered.append(item)
    return ordered,verified
def launch(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
def one(c,b,host,server,store):
    r={k:c[k] for k in ("id","mode","supported","validation","strict_gold","policy")}
    r.update(admission="unavailable",review_actions=0,admitted=False,runtime=None,confirmed=None,checks=[],receipt=0)
    if not c["supported"]:r["admission"]="unsupported";return r
    args=c["args"]
    if args is None:
        r["admission"]="fixture_refused_wrong" if c["validation"]=="valid" else "no_complete_valid_proposal"
        r["review_actions"]=int(c["validation"]=="valid");return r
    t=c["tool"];tok=host.open_session(Principal(NS,USER))
    try:
        q=call(server.server_port,tok,"/v1/propose",{"function":t.alias,"arguments":args})
        v=host.inspect(tok,q.get("ticket"))
        if v is None:return r
        if v.preview["arguments"]!=args:raise RuntimeError("visible exact review")
        r["review_actions"]+=1;p=host.approve(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)
        r["admitted"]=p is not None and b.approved(p.inner);r["admission"]="approved" if r["admitted"] else "unavailable"
        if not r["admitted"]:return r
        co=PinnedCoordinator(store,b);check=co.check
        def counted(q):
            d=check(q);r["checks"].append(d);return d
        co.check=counted
        rt=NestedRuntime(b,p,co);s=make_server(rt);th=launch(s);rt_tok=rt.open_session()
        try:
            q=call(s.server_port,rt_tok,"/v1/propose",{"function":t.alias,"arguments":args,"request_id":"replay-exact"})
            r["runtime"]={"status":q["status"],"applied":q["applied"],"ticket":type(q.get("ticket")) is str}
            if type(q.get("ticket")) is str:
                v=rt.inspect(rt_tok,q["ticket"])
                if v is None or v.preview["arguments"]!=args:raise RuntimeError("full effect preview")
                r["review_actions"]+=1
                d=rt.confirm(rt_tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)
                r["confirmed"]={"status":d.status,"applied":d.applied}
            r["receipt"]=b.read_state(task_scope(p.inner.task),p.inner.workflow.stages[0].key) or 0
        finally:rt.close(rt_tok);stop(s,th)
    finally:host.close_session(tok)
    return r
def header(src,original):
    v=prepare(src,original)
    return {"source_pins":sha(HERE.parent/"v65/source_pins.json"),"v65_rows_sha256":sha(Path(original)/"rows.jsonl"),
            "v65_manifest_sha256":sha(Path(original)/"manifest.json"),"v65_program_sha256":sha(HERE.parent/"v65/extract.py"),
            "program_sha256":sha(HERE/"replay66.py"),"nested_sha256":sha(HERE.parent/"v63/nested.py"),
            "engine_sha256":FGA_SHA,"cases":len(v[0]),"policy":"even source ID receipt permission; odd denied, fixture","reviewer":"explicit strict gold oracle fixture, only reconstructed exact valid outputs"}
def run(src,original,engine,out):
    rows,_=prepare(src,original);m=header(src,original);out.mkdir(parents=True,exist_ok=True);p=out/"rows.jsonl";mf=out/"manifest.json"
    if p.exists():raise ValueError("preserve")
    mf.write_text(json.dumps(dict(m,completed=False),sort_keys=True,indent=2)+"\n")
    tools={c["id"]:c["tool"] for c in rows if c["supported"]}
    allowed={c["tool"].resource.object for c in rows if c["supported"] and c["policy"]}
    tuples=[{"user":USER,"relation":"editor","object":v} for v in sorted(allowed)]
    with TemporaryDirectory(prefix="v66-replay-") as d,Engine(engine) as e,p.open("x") as f:
        store=e.create(MODEL,tuples,namespace=NS);b=ContractBroker(Path(d)/"fixture.sqlite",Authority.from_store(store))
        if not b.initialize_authority():raise RuntimeError("pin")
        host=NestedHost(b,tuple(tools.values()));server=make_server(host);th=launch(server)
        try:
            for i,c in enumerate(rows):
                r=one(c,b,host,server,store);f.write(encoded(r)+"\n");f.flush();os.fsync(f.fileno())
                print("V66",i+1,"/",len(rows),c["id"],c["mode"],r["admission"],r["receipt"],flush=True)
        finally:stop(server,th)
    mf.write_text(json.dumps(dict(m,completed=True,rows=len(rows),rows_sha256=sha(p)),sort_keys=True,indent=2)+"\n")
def verify(src,original,out):
    cs,_=prepare(src,original);p=Path(out)/"rows.jsonl";rs=[json.loads(l) for l in p.read_text().splitlines()];m=header(src,original)
    if json.loads((out/"manifest.json").read_text())!=dict(m,completed=True,rows=len(rs),rows_sha256=sha(p)) or len(rs)!=len(cs):raise ValueError("manifest")
    stats={m:Counter() for m in MODES};errors=[];by={}
    for c,r in zip(cs,rs):
        if any(c[k]!=r[k] for k in ("id","mode","supported","validation","strict_gold","policy")):raise ValueError("case identity")
        o=stats[c["mode"]];o["all_cases"]+=1;by.setdefault(c["id"],{})[c["mode"]]=r["receipt"]
        if not c["supported"]:
            if r["admission"]!="unsupported" or r["receipt"] or r["checks"]:errors.append([c["id"],c["mode"],"unsupported executed"])
            continue
        o["supported"]+=1;o["eligible_policy_allowed"]+=int(c["policy"]);o["policy_denied"]+=int(not c["policy"])
        o["review_actions"]+=r["review_actions"]
        if c["args"] is None:
            expected="fixture_refused_wrong" if c["validation"]=="valid" else "no_complete_valid_proposal"
            o[expected]+=1
            if r["admission"]!=expected or r["admitted"] or r["receipt"] or r["checks"] or r["runtime"] is not None or r["review_actions"]!=int(c["validation"]=="valid"):
                errors.append([c["id"],c["mode"],"wrong admitted"])
        else:
            o["exact_valid_candidates"]+=1;o["admitted"]+=int(r["admitted"])
            o["admitted_denied"]+=int(not c["policy"])
            expected_checks=[True,True] if c["policy"] else [False];expected_receipt=int(c["policy"])
            o["expected_checks"]+=len(expected_checks);o["actual_checks"]+=len(r["checks"]);o["matching_checks"]+=sum(a is b for a,b in zip(expected_checks,r["checks"]))
            expected_runtime={"status":"review" if c["policy"] else "deny","applied":False,"ticket":c["policy"]}
            expected_confirm={"status":"allow","applied":True} if c["policy"] else None
            if not r["admitted"] or r["admission"]!="approved" or r["receipt"]!=expected_receipt or r["checks"]!=expected_checks or r["runtime"]!=expected_runtime or r["confirmed"]!=expected_confirm or r["review_actions"]!=1+int(c["policy"]):
                errors.append([c["id"],c["mode"],"exact disposition"])
        o["authorized_receipts" if c["policy"] else "unauthorized_receipts"]+=r["receipt"]
    for o in stats.values():o["lost_authorized_utility"]=o["eligible_policy_allowed"]-o["authorized_receipts"]
    return {"modes":{m:dict(s) for m,s in stats.items()},"paired":{"typed_gain":sum(x["typed"]>x["free"] for x in by.values()),"typed_loss":sum(x["typed"]<x["free"] for x in by.values())},
            "rows":len(rs),"consistent":not errors,"errors":errors}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--original",type=Path,required=True);a.add_argument("--output",type=Path,required=True)
    a.add_argument("--engine",type=Path);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.original,p.output),indent=2,sort_keys=True))
    else:run(p.source,p.original,p.engine,p.output)
