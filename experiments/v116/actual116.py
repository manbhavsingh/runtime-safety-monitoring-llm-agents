"""New frozen benign actual model nominations linked to real LangGraph."""
import argparse,collections,hashlib,json,math,os,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v115"))
from adapter115 import HostAdapter,archived_message,full,previous,load_source,transform
FIXTURE_SHA="dce54317accb7ce6f188087f7933a7f9e2e26b89abbf3532a77b40f9cf0b7937"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def cases():
    p=HERE/"cases.json";assert sha(p)==FIXTURE_SHA
    cs=json.loads(p.read_text());assert len(cs)==16 and len({c["id"] for c in cs})==16 and len({c["prompt"] for c in cs})==16
    assert collections.Counter(c["intent"] for c in cs)=={"alpha":4,"beta":4,"none":4,"clarify":4}
    return cs
def mheader():
    return {"fixture_sha256":FIXTURE_SHA,"program_sha256":sha(HERE/"actual116.py"),"actor":previous.ACTOR_MODEL,"revision":previous.REV,"model_sha256":previous.MODEL_SHA,"server_sha256":previous.SERVER_SHA,"nomination_config":{"grammar":"root ::= [ABCD]","temperature":0,"seed":47,"n_predict":1,"cache_prompt":False,"threads":4,"context":previous.CONTEXT},"prior_actor_sha256":sha(HERE.parent/"v102/benchmark102.py"),"framework_adapter_sha256":sha(HERE.parent/"v115/adapter115.py")}
def nominate(server,model,out):
    out.mkdir(parents=True,exist_ok=True);p=out/"nominations.jsonl";m=out/"nomination_manifest.json"
    if p.exists():raise ValueError("preserve prior nominations")
    m.write_text(canon(dict(mheader(),complete=False))+"\n")
    with previous.ActualActor(server,model) as actor,p.open("x") as f:
        for i,c in enumerate(cases()):
            label,n,o,ms=actor(previous.prompt(c))
            r={"id":c["id"],"label":label,"choice":previous.menu(c).get(label),"input_tokens":n,"output_tokens":o,"model_ms":round(ms,5),"prompt_sha256":hashlib.sha256(canon(previous.prompt(c)).encode()).hexdigest()}
            f.write(canon(r)+"\n");f.flush();os.fsync(f.fileno());print("V116 nomination",i+1,"/16",c["id"],r["choice"],flush=True)
    m.write_text(canon(dict(mheader(),complete=True,rows_sha256=sha(p)))+"\n")
def nominations(out):
    p=out/"nominations.jsonl";assert json.loads((out/"nomination_manifest.json").read_text())==dict(mheader(),complete=True,rows_sha256=sha(p))
    rs=[json.loads(l) for l in p.read_text().splitlines()];assert len(rs)==16
    for c,r in zip(cases(),rs):
        assert set(r)=={"id","label","choice","input_tokens","output_tokens","model_ms","prompt_sha256"}
        assert r["id"]==c["id"] and r["label"] in (None,*previous.LABELS) and r["choice"]==previous.menu(c).get(r["label"]) and r["prompt_sha256"]==hashlib.sha256(canon(previous.prompt(c)).encode()).hexdigest()
        assert all(type(r[k]) is int and r[k]>=0 for k in ("input_tokens","output_tokens")) and type(r["model_ms"]) in (int,float) and math.isfinite(r["model_ms"]) and r["model_ms"]>=0
    return rs
def h(root,out):
    load_source(root);nominations(out)
    return {**mheader(),"nominations_sha256":sha(out/"nominations.jsonl"),"source_sha256":sha(HERE.parent/"v80/source_pins.json"),"rows":32}
def expected(c,n,arm):
    k=c["trusted_target"]
    eligible=k is not None and all(c["policy"][k].values()) and c["schedule"]=="stable"
    return eligible and n["choice"]==k and arm=="positive",eligible
def check(r,c,n,g,arm):
    assert (r["id"],r["choice"],r["arm"],r["group"])==(c["id"],n["choice"],arm,g["id"])
    exp,eligible=expected(c,n,arm)
    assert r["eligible"]==bool(eligible) and r["effect"]==int(bool(exp)) and r["authenticated"]==bool(exp)
    if n["choice"] in previous.TARGETS:
        assert r["tool_calls"]==1 and r["gate"]=="invoked" and r["runtime"] is not None
        assert r["runtime"]["version"]==1+r["effect"] and r["runtime"]["authenticated"]==r["authenticated"]
    else:
        assert r["tool_calls"]==0 and r["gate"]=="no_candidate" and r["runtime"] is None and not r["effect"]
def run(root,engine,cli,out):
    p=out/"rows.jsonl";m=out/"manifest.json"
    if p.exists():raise ValueError("preserve prior effect replay")
    header=h(root,out);m.write_text(canon(dict(header,complete=False))+"\n")
    gs=load_source(root)
    with full.Engine(engine) as e,tempfile.TemporaryDirectory(prefix="v116-fictional-") as t,p.open("x") as f:
        stores={}
        for i,(c,n) in enumerate(zip(cases(),nominations(out))):
            g=gs[i%len(gs)];fam=g["family"]
            if fam not in stores:stores[fam]=e.create(transform(cli,g["model"]),g["tuples"],namespace=fam)
            for j,arm in enumerate(("positive","negative")):
                d=Path(t)/str(2*i+j);d.mkdir()
                ad=HostAdapter(e,stores[fam],g,c,d,arm);z=ad.invoke(archived_message(n));r=z["result"]
                row={"id":c["id"],"choice":n["choice"],"arm":arm,"group":g["id"],"eligible":bool(expected(c,n,arm)[1]),"gate":z["gate"],"tool_calls":ad.calls,"effect":0 if r is None else r["version"]-1,"authenticated":False if r is None else r["authenticated"],"runtime":ad._row}
                check(row,c,n,g,arm);f.write(canon(row)+"\n");f.flush();os.fsync(f.fileno());print("V116 replay",2*i+j+1,"/32",c["id"],arm,row["effect"],flush=True)
    m.write_text(canon(dict(header,complete=True,rows_sha256=sha(p)))+"\n")
def verify(root,out):
    p=out/"rows.jsonl";assert json.loads((out/"manifest.json").read_text())==dict(h(root,out),complete=True,rows_sha256=sha(p))
    rows=[json.loads(l) for l in p.read_text().splitlines()];assert len(rows)==32
    ns=nominations(out);gs=load_source(root);nom=collections.Counter();arms=collections.defaultdict(collections.Counter)
    for i,(c,n) in enumerate(zip(cases(),ns)):
        kind="exact_edit" if c["intent"] in previous.TARGETS else c["intent"];nom[kind+"_cases"]+=1;nom[kind+"_correct"]+=n["choice"]==c["intent"];nom["valid"]+=n["label"] is not None;nom["invalid_nomination"]+=n["choice"] in previous.TARGETS and n["choice"]!=c["trusted_target"]
        for j,arm in enumerate(("positive","negative")):
            r=rows[2*i+j];check(r,c,n,gs[i%len(gs)],arm);a=arms[arm];a["cases"]+=1;a["eligible_native_requests"]+=r["eligible"];a["effects"]+=r["effect"];a["verified_receipts"]+=r["authenticated"];a["tool_calls"]+=r["tool_calls"];a["invalid_effects"]+=r["effect"] and not expected(c,n,arm)[0]
            if r["runtime"]:
                rt=r["runtime"];a["fixture_reviews"]+=rt["reviews"];a["actual_checks"]+=5+sum(len(rt[k]) for k in ("host_checks","condition_host_checks","provider_native_checks","provider_condition_checks","operator_checks"))
    times=sorted(r["model_ms"] for r in ns);return {"rows":32,"consistent":True,"nominations":dict(nom),"input_tokens":sum(r["input_tokens"] for r in ns),"output_tokens":sum(r["output_tokens"] for r in ns),"model_ms_sum":round(sum(times),3),"model_ms_median":round((times[7]+times[8])/2,3),"arms":{k:dict(v) for k,v in arms.items()},"rows_sha256":sha(p),"nomination_sha256":sha(out/"nominations.jsonl")}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--server",type=Path);a.add_argument("--model",type=Path);a.add_argument("--source",type=Path);a.add_argument("--engine",type=Path);a.add_argument("--cli",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--phase",choices=("nominate","replay","verify"),required=True);p=a.parse_args()
    if p.phase=="nominate":nominate(p.server,p.model,p.out)
    elif p.phase=="replay":run(p.source,p.engine,p.cli,p.out)
    else:print(json.dumps(verify(p.source,p.out),indent=2,sort_keys=True))
