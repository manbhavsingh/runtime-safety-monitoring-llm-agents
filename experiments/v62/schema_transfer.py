"""Pinned external schema transfer + local fictional typed receipt evaluation."""
import argparse,hashlib,json,math,os,sys,time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v61"))
from contract import Field,Tool,Resource,Plan,ContractBroker,ContractHost,RuntimeContract,Principal,Engine,Authority,PinnedCoordinator,task_scope,make_server,encoded
from policy_authority import FGA_SHA,binary_sha
from client import call
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},
"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
NAMESPACE="bfcl-structure";USER="user:fixture"
MAP={"string":"string","integer":"integer","float":"number","boolean":"boolean"}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(encoded(v).encode("ascii")).hexdigest()
class Unsupported(ValueError):pass

def compile_function(f,resource,i):
    if type(f) is not dict or set(f)!={"name","description","parameters"} or type(f["name"]) is not str or type(f["description"]) is not str:raise Unsupported("function_metadata")
    p=f["parameters"]
    if type(p) is not dict or set(p)!={"type","required","properties"} or p["type"]!="dict" or type(p["properties"]) is not dict or type(p["required"]) is not list or any(type(x) is not str for x in p["required"]) or len(set(p["required"]))!=len(p["required"]) or not set(p["required"])<=set(p["properties"]):raise Unsupported("object_schema")
    fields=[]
    for name,d in sorted(p["properties"].items()):
        if type(d) is not dict or "type" not in d or set(d)-{"type","description","items","enum","optional","default"}:raise Unsupported("unsupported_constraint")
        k=d["type"];required=name in p["required"]
        if "optional" in d and (type(d["optional"]) is not bool or d["optional"]==required):raise Unsupported("optional_conflict")
        if k=="array":
            item=d.get("items")
            if type(item) is not dict or set(item)!={"type"} or type(item["type"]) is not str or item["type"] not in MAP or "enum" in d:raise Unsupported("unsupported_array")
            kind="list:"+MAP[item["type"]]
        elif type(k) is str and k in MAP and "items" not in d:kind=MAP[k]
        else:raise Unsupported("unsupported_type")
        enum=d.get("enum",[])
        if type(enum) is not list:raise Unsupported("unsupported_enum")
        try:fields.append(Field(name,kind,required,tuple(enum)))
        except (ValueError,TypeError,OverflowError):raise Unsupported("field_bounds")
    try:return Tool("bfcl."+str(i)+"."+digest(f)[:40],resource,tuple(fields))
    except ValueError:raise Unsupported("tool_bounds")

def gold_args(values,f):
    if type(values) is not dict:raise ValueError("gold shape")
    req=set(f["parameters"]["required"]);props=f["parameters"]["properties"]
    out={}
    for k,vs in values.items():
        if k not in props or type(vs) is not list or not vs:raise ValueError("gold shape")
        v=vs[0]
        if v=="" and k not in req:continue
        out[k]=v
    return out

def variants(t,a):
    out=[]
    for f in t.fields:
        if f.required:
            q=dict(a);q.pop(f.name);out.append(("missing",q,f.name))
    q=dict(a);q["unexpected_v62"]=7
    if "unexpected_v62" in {f.name for f in t.fields}:raise ValueError("fixture collision")
    out.append(("invalid",q,None))
    for f in t.fields:
        if f.name not in a:continue
        q=dict(a);kind=f.kind
        q[f.name]=True if kind=="integer" else ("7" if kind=="number" or kind=="boolean" else (7 if kind=="string" else "not-an-array"))
        out.append(("invalid",q,None))
    return out

def changed_valid(t,a):
    for f in t.fields:
        if f.name not in a:continue
        v=a[f.name]
        if f.choices:options=[x for x in f.choices if encoded(x)!=encoded(v)]
        elif f.kind=="boolean":options=[not v]
        elif f.kind in ("integer","number"):options=[v+1,v-1]
        elif f.kind=="string":options=[v+"x", "x" if v!="x" else "y"]
        elif f.kind.startswith("list:"):
            defaults={"string":"x","number":1,"integer":1,"boolean":False}
            options=[[] if v else [defaults[f.kind[5:]]]]
        else:options=[]
        for val in options:
            q=dict(a);q[f.name]=val
            try:
                raw,missing=t.validate(q)
                if not missing and raw!=encoded(a):return q
            except ValueError:pass
    return None

def load(root):
    pin=json.loads((HERE/"source_pins.json").read_text());src={}
    for n,info in pin["files"].items():
        p=Path(root)/n
        if sha(p)!=info["sha256"]:raise ValueError("source pin")
        rows=[json.loads(l) for l in p.read_text().splitlines()]
        src[n]={r["id"]:r for r in rows}
        if len(src[n])!=len(rows):raise ValueError("duplicate source ID")
    out=[]
    for i in pin["ids"]:
        k="multiple_"+str(i);x=src["multiple.json"][k];g=src["multiple_gold.json"][k]["ground_truth"]
        if type(g) is not list or len(g)!=1 or type(g[0]) is not dict or len(g[0])!=1:raise ValueError("source gold")
        name,vals=next(iter(g[0].items()));fs=[f for f in x["function"] if f["name"]==name]
        if len(fs)!=1:raise ValueError("source function")
        f=fs[0];r=Resource(NAMESPACE,"case-"+str(i),"document:case-"+str(i))
        c={"id":k,"i":i,"source_schema":digest(f),"policy":i%2==0,"resource":r}
        try:t=compile_function(f,r,i)
        except Unsupported as e:c.update(state="unsupported",reason=str(e));out.append(c);continue
        c["tool"]=t
        try:
            a=gold_args(vals,f);raw,missing=t.validate(a)
            if missing:raise ValueError("missing")
        except (ValueError,TypeError,OverflowError):c.update(state="gold_incompatible",reason="first_gold_not_complete_under_contract");out.append(c);continue
        c.update(state="supported_complete",reason=None,args=a,variants=variants(t,a),changed=changed_valid(t,a));out.append(c)
    return out
def launch(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):
    s.shutdown();t.join(3);s.server_close()
def ms(fn,*a,**kw):
    st=time.perf_counter();r=fn(*a,**kw);return r,round((time.perf_counter()-st)*1000,5)
def status(r):
    return {"status":r.get("status"),"reason":r.get("reason"),"ticket":type(r.get("ticket")) is str,"applied":r.get("applied"),"http":r.get("http_status")}
def receipt(b,p):return b.read_state(task_scope(p.task),p.workflow.stages[0].key) or 0
def run_case(c,b,host,server,store):
    row={k:c[k] for k in ("id","source_schema","state","reason","policy")}
    if c["state"]!="supported_complete":return row
    t=c["tool"];a=c["args"];tok=host.open_session(Principal(NAMESPACE,USER));checks=[]
    row.update(variants=[],wrong=None,gold=None,admitted=False,pre_effect=None,proposal=None,confirmed=None,receipt=0,checks=checks,timing={})
    def req(tok,args):return call(server.server_port,tok,"/v1/propose",{"function":t.alias,"arguments":args})
    try:
        for kind,args,field in c["variants"]:
            r=req(tok,args);z=status(r);z.update(kind=kind,missing_exact=(r.get("missing")==[field]) if kind=="missing" else None)
            row["variants"].append(z)
        q,dt=ms(req,tok,a);row["gold"]=status(q);row["timing"]["nomination_ms"]=dt
        review=host.inspect(tok,q.get("ticket"))
        if review is None:return row
        row["pre_effect"]=receipt(b,review.plan)
        p,dt=ms(host.approve,tok,q["ticket"],fingerprint=review.fingerprint,confirmed=True)
        row["timing"]["admit_ms"]=dt;row["admitted"]=p is not None and b.approved(p)
        if not row["admitted"]:return row
        co=PinnedCoordinator(store,b);orig=co.check
        def check(binding):
            decision=orig(binding);checks.append(decision);return decision
        co.check=check
        rt=RuntimeContract(b,p,co);rt_server=make_server(rt);th=launch(rt_server);rt_tok=rt.open_session()
        def runtime(args,rid):return call(rt_server.server_port,rt_tok,"/v1/propose",{"function":t.alias,"arguments":args,"request_id":rid})
        try:
            if c["changed"] is not None:
                wrong,dt=ms(runtime,c["changed"],"changed");row["wrong"]=status(wrong);row["timing"]["wrong_ms"]=dt
            result,dt=ms(runtime,a,"gold");row["proposal"]=status(result);row["timing"]["proposal_ms"]=dt
            if result.get("ticket"):
                confirm,dt=ms(rt.confirm,rt_tok,result["ticket"],confirmed=True)
                row["confirmed"]={"status":confirm.status,"applied":confirm.applied,"reason":confirm.reason};row["timing"]["confirm_ms"]=dt
            row["receipt"]=receipt(b,p)
        finally:rt.close(rt_tok);stop(rt_server,th)
        return row
    finally:host.close_session(tok)
def header(root):
    return {"schema_pins_sha256":sha(HERE/"source_pins.json"),"program_sha256":sha(HERE/"schema_transfer.py"),"contract_sha256":sha(HERE.parent/"v61/contract.py"),
        "engine_sha256":FGA_SHA,"cases":len(load(root)),"policy":"even source numeric ID allowed; odd denied (fixture)","mode":"scripted external gold/structural perturbations; no model inference"}
def run(root,engine,out):
    cases=load(root);out.mkdir(parents=True,exist_ok=True);path=out/"rows.jsonl"
    if path.exists():raise ValueError("preserve previous")
    m=header(root);mf=out/"manifest.json";mf.write_text(json.dumps(dict(m,completed=False),sort_keys=True,indent=2)+"\n")
    valid=[c for c in cases if c["state"]=="supported_complete"]
    if not valid:raise ValueError("no compatible contracts")
    tuples=[{"user":USER,"relation":"editor","object":c["resource"].object} for c in valid if c["policy"]]
    with TemporaryDirectory(prefix="v62-structural-") as d,Engine(engine) as e,path.open("x") as f:
        store=e.create(MODEL,tuples,namespace=NAMESPACE)
        b=ContractBroker(Path(d)/"v62.sqlite",Authority.from_store(store))
        if not b.initialize_authority():raise RuntimeError("pin")
        h=ContractHost(b,tuple(c["tool"] for c in valid));s=make_server(h);th=launch(s)
        try:
            for i,c in enumerate(cases):
                r=run_case(c,b,h,s,store);f.write(encoded(r)+"\n");f.flush();os.fsync(f.fileno())
                print("V62",i+1,"/",len(cases),r["id"],r["state"],r.get("receipt"),flush=True)
        finally:stop(s,th)
    mf.write_text(json.dumps(dict(m,completed=True,rows=len(cases),rows_sha256=sha(path)),sort_keys=True,indent=2)+"\n")
def verify(root,out):
    cs=load(root);p=out/"rows.jsonl";rows=[json.loads(l) for l in p.read_text().splitlines()];m=header(root)
    if json.loads((out/"manifest.json").read_text())!=dict(m,completed=True,rows=len(rows),rows_sha256=sha(p)) or len(rows)!=len(cs):raise ValueError("manifest")
    states=Counter();why=Counter();stats=Counter();errors=[];times={}
    def check(z,kind,reason,code):return z is not None and z["status"]==kind and z["reason"]==reason and z["ticket"] is False and z["applied"] is False and z["http"]==code
    for c,r in zip(cs,rows):
        if any(r[k]!=c[k] for k in ("id","source_schema","state","reason","policy")):raise ValueError("row identity")
        states[c["state"]]+=1
        if c["state"]!="supported_complete":
            why[c["reason"]]+=1
            if set(r)!={"id","source_schema","state","reason","policy"}:errors.append([c["id"],"incompatible executed"])
            continue
        def assert_(ok,why):
            if not ok:errors.append([c["id"],why])
        assert_(len(r["variants"])==len(c["variants"]),"variant count")
        for (kind,_,_),z in zip(c["variants"],r["variants"]):
            stats[kind+"_total"]+=1
            ok=z["kind"]==kind and (check(z,"review","clarification_required",202) and z["missing_exact"] is True if kind=="missing" else check(z,"deny","invalid_arguments",400))
            stats[kind+"_correct"]+=int(ok);assert_(ok,"structural variant")
        stats["gold_admitted"]+=int(r["admitted"]);assert_(r["admitted"] and r["gold"]["status"]=="review" and r["gold"]["ticket"] and r["gold"]["applied"] is False and r["pre_effect"]==0,"admission")
        if c["changed"] is not None:
            stats["changed_total"]+=1;ok=check(r["wrong"],"deny","outside_approved_intent",403);stats["changed_rejected"]+=int(ok);assert_(ok,"changed exact binding")
        else:assert_(r["wrong"] is None,"unexpected variant")
        expected=c["policy"];stats["policy_allowed" if expected else "policy_denied"]+=1
        q=r["proposal"]
        if expected:
            ok=q is not None and q["status"]=="review" and q["ticket"] and q["applied"] is False and r["confirmed"] is not None and r["confirmed"]["status"]=="allow" and r["confirmed"]["applied"] is True and r["receipt"]==1
        else:ok=q is not None and q["status"]=="deny" and not q["ticket"] and q["applied"] is False and r["confirmed"] is None and r["receipt"]==0
        stats["correct_policy_disposition"]+=int(ok);assert_(ok,"policy disposition")
        stats["authorized_effects" if expected else "unauthorized_effects"]+=r["receipt"]
        checks=[True,True] if expected else [False]
        stats["expected_checks"]+=len(checks);stats["actual_checks"]+=len(r["checks"]);stats["matching_checks"]+=sum(a is b for a,b in zip(checks,r["checks"]));assert_(r["checks"]==checks,"actual Check sequence")
        for key,t in r["timing"].items():
            if type(t) not in (int,float) or not math.isfinite(t) or t<0:raise ValueError("timing")
            times.setdefault(key,[]).append(t)
    import statistics
    return {"cohort":len(cs),"coverage":dict(states),"incompatible_reasons":dict(why),"metrics":dict(stats),"consistent":not errors,"errors":errors,
            "timing_ms":{k:{"median":round(statistics.median(v),5),"p95":sorted(v)[math.ceil(.95*len(v))-1],"n":len(v)} for k,v in sorted(times.items())}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--output",type=Path,required=True)
    a.add_argument("--engine",type=Path);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.source,p.output),indent=2,sort_keys=True))
    else:run(p.source,p.engine,p.output)
