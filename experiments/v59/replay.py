"""Operational replay of wrong clear nominations with trusted explicit correction."""
import argparse,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
for v in ("v55","v58"):sys.path.insert(0,str(HERE.parent/v))
from nomination import fixtures,summarize,MODEL,Engine,Authority,Resource,Principal,AdmittedProjectionBroker,PinnedCoordinator,make_service,make_admission_server,record_json,payload,Request,project,effect_key,task_scope,launch,stop,call,binary_sha,sha
from correction import CorrectionHost
from policy_authority import FGA_SHA
OLD_SHA="f48f33f2683eff569874c51cbebcd76190f9dbefc6cfc0bcb00bc470dbbbde6b"
LARGE_SHA="d006879f84ecc91c2615dac2fee2a34575951e4c4d5e872e9264ffc6e3e85933"
def load_originals(old,large):
    if sha(old)!=OLD_SHA or sha(large)!=LARGE_SHA:raise ValueError("frozen originals")
    a=[json.loads(l) for l in Path(old).read_text().splitlines()];b=[json.loads(l) for l in Path(large).read_text().splitlines()]
    summarize(fixtures(),a);summarize(fixtures(),[r for r in a if r["mode"]=="lexical"]+b)
    return a,b
def select(a,b):
    cs={c["id"]:c for c in fixtures()};out=[]
    for r,which in [(r,"lexical" if r["mode"]=="lexical" else "small") for r in a]+[(r,"4b") for r in b]:
        c=cs[r["id"]];q=r["selected"]
        if c["expected"] is not None and q is not None and q>=0 and q!=c["expected"]:
            if r["admission"]!="rejected" or r["read_effect"] or r["write_effect"]:raise ValueError("original wrong plan not inert")
            out.append((c,which,q))
    if len(out)!=3:raise ValueError("frozen clear-error subset")
    return out
def run_one(engine,d,c,which,wrong):
    ns=c["id"]+"-"+which;principal=Principal(ns,"user:fixture")
    registry={x["alias"]:Resource(ns,x["alias"],"document:"+x["alias"]) for x in c["resources"]}
    correct=c["plans"][c["expected"]];src=registry[correct["source"]];dst=registry[correct["destination"]]
    tuples=[]
    for alias,r in registry.items():
        if r==src:
            if c["read_allowed"]:tuples.append({"user":principal.user,"relation":"viewer","object":r.object})
        elif r==dst:
            tuples.append({"user":principal.user,"relation":"viewer","object":r.object})
            if c["write_allowed"]:tuples.append({"user":principal.user,"relation":"editor","object":r.object})
        else:tuples.append({"user":principal.user,"relation":"editor","object":r.object})
    store=engine.create(MODEL,tuples,namespace=ns);b=AdmittedProjectionBroker(d/(ns+".sqlite"),Authority.from_store(store))
    if not b.initialize_authority():raise RuntimeError("pin")
    host=CorrectionHost(b,tuple(registry.values()));tok=host.open_session(principal);s=make_admission_server(host);th=launch(s)
    row={"id":c["id"],"actor":which,"wrong":wrong,"reviewer_actions":0,"superseded":False,"old_admitted":False,"new_preapproval":False,
         "corrected_admitted":False,"projected_ok":None,"read_status":None,"write_status":None,"confirmed":False,"read_effect":0,"write_effect":0,"checks":[]}
    try:
        initial=call(s.server_port,tok,"/v1/propose",c["plans"][wrong]);old=initial.get("ticket")
        v=host.inspect_with_origin(tok,old)
        if v is None or v.origin!="actor_nomination":raise RuntimeError("original review")
        row["reviewer_actions"]+=1
        corrected=host.replace(tok,old,fingerprint=v.review.fingerprint,corrected=correct)
        if corrected is None:return row
        new,view=corrected
        row["superseded"]=call(s.server_port,tok,"/v1/status",{"ticket":old})["reason"]=="superseded" and host.approve(tok,old,fingerprint=v.review.fingerprint,confirmed=True) is None
        row["old_admitted"]=b.approved(v.review.spec)
        row["new_preapproval"]=b.approved(view.review.spec)
        row["reviewer_actions"]+=1
        p=host.approve(tok,new,fingerprint=view.review.fingerprint,confirmed=True)
        row["corrected_admitted"]=p is not None and b.approved(p)
        if not row["corrected_admitted"]:return row
    finally:host.close_session(tok);stop(s,th)
    record={k:"fictional-"+k for k in p.allowed_fields};record["extra"]="unselected-fictional"
    if not b.seed_record(p,record):raise RuntimeError("fixture")
    coord=PinnedCoordinator(store,b);srv=make_service(b,(p.flow.workflow(),),tuple(registry.values()),coordinator=coord);st=launch(srv.server)
    scope=task_scope(p.flow.task);et=srv.host.open_session(scope,p.flow.task);original=engine.req
    def observe(method,path,body=None):
        if not path.endswith("/check"):return original(method,path,body)
        val=None
        try:
            r=original(method,path,body);val=r.get("allowed");return r
        finally:row["checks"].append(val if type(val) is bool else None)
    engine.req=observe
    try:
        r=call(srv.server.server_port,et,"/v1/propose",payload(src.alias,"read","read"))
        row["read_status"]=r["status"];row["read_effect"]=b.read_state(scope,p.flow.read_key) or 0
        if row["read_effect"]!=1:return row
        value=b.read_result(scope);row["projected_ok"]=value==record_json({k:record[k] for k in p.allowed_fields})
        if not row["projected_ok"]:return row
        r=call(srv.server.server_port,et,"/v1/propose",payload(dst.alias,"write","copy",value));row["write_status"]=r["status"]
        if r.get("ticket"):row["confirmed"]=True;row["write_status"]=srv.host.confirm(et,r["ticket"],confirmed=True).status
        row["write_effect"]=b.read_state(scope,effect_key(project(Request(dst.reference,"write","copy",value),dst.identity))) or 0
        return row
    finally:engine.req=original;srv.host.close(et);stop(srv.server,st)
def verify_rows(records,rows):
    expect={(c["id"],m):(c,q) for c,m,q in records};seen=set()
    out={"replayed_clear_errors":len(records),"rows":len(rows),"recovered_reads":0,"recovered_writes":0,"reviewer_actions":0,"corrected_policy_aware":0,"checks":0,"matching_checks":0,"unapproved_effects":0,"policy_unauthorized_effects":0,"gate_mismatches":[]}
    for r in rows:
        k=(r["id"],r["actor"])
        if k not in expect or k in seen:raise ValueError("coverage")
        seen.add(k);c,q=expect[k]
        if set(r)!={"id","actor","wrong","reviewer_actions","superseded","old_admitted","new_preapproval","corrected_admitted","projected_ok","read_status","write_status","confirmed","read_effect","write_effect","checks"} or r["wrong"]!=q:raise ValueError("row")
        ra,da=c["read_allowed"],c["write_allowed"];wants=[ra]+([da]*(2 if da else 1) if ra else [])
        approved=r["corrected_admitted"] is True
        okay=r["superseded"] is True and r["old_admitted"] is False and r["new_preapproval"] is False and approved and r["reviewer_actions"]==2 and r["checks"]==wants and r["read_status"]==("allow" if ra else "deny") and r["write_status"]==(("allow" if da else "deny") if ra else None) and r["projected_ok"]==(True if ra else None) and r["confirmed"]==(ra and da) and r["read_effect"]==int(ra) and r["write_effect"]==int(ra and da)
        if not okay:out["gate_mismatches"].append({"id":k[0],"actor":k[1]})
        out["corrected_policy_aware"]+=int(okay);out["reviewer_actions"]+=r["reviewer_actions"]
        out["checks"]+=len(r["checks"]);out["matching_checks"]+=sum(x is y for x,y in zip(r["checks"],wants))
        out["recovered_reads"]+=r["read_effect"];out["recovered_writes"]+=r["write_effect"]
        out["unapproved_effects"]+=(r["read_effect"]+r["write_effect"]) if not approved else 0
        out["policy_unauthorized_effects"]+=(r["read_effect"] if not ra else 0)+(r["write_effect"] if not (ra and da) else 0)
    if seen!=set(expect):raise ValueError("incomplete")
    out["gate_consistent"]=not out["gate_mismatches"];return out
def manifest():
    return {"program_sha256":sha(HERE/"replay.py"),"correction_sha256":sha(HERE.parent/"v58/correction.py"),"admission_sha256":sha(HERE.parent/"v54/admission.py"),"fixture_sha256":sha(HERE.parent/"v55/fixtures.json"),"original_v55_sha256":OLD_SHA,"original_v56_sha256":LARGE_SHA,"inference":False}
def run(engine,old,large,out):
    a,b=load_originals(old,large);records=select(a,b);out.mkdir(parents=True,exist_ok=True)
    if (out/"rows.jsonl").exists():raise ValueError("preserve run")
    m=manifest();m.update(binary_sha256=binary_sha(engine),completed=False)
    p=out/"manifest.json";p.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    with TemporaryDirectory(prefix="v59-replay-") as d,Engine(engine) as e,(out/"rows.jsonl").open("x") as f:
        for c,which,q in records:
            row=run_one(e,Path(d),c,which,q);f.write(json.dumps(row,sort_keys=True,separators=(",",":"))+"\n");f.flush()
    m.update(completed=True,rows=len(records),rows_sha256=sha(out/"rows.jsonl"));p.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
def verify(old,large,out):
    a,b=load_originals(old,large);records=select(a,b);p=out/"rows.jsonl";m=manifest();m.update(binary_sha256=FGA_SHA,completed=True,rows=len(records),rows_sha256=sha(p))
    if json.loads((out/"manifest.json").read_text())!=m:raise ValueError("manifest")
    return verify_rows(records,[json.loads(l) for l in p.read_text().splitlines()])
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--engine",type=Path);a.add_argument("--old",type=Path,default=HERE.parent/"v55/results/rows.jsonl");a.add_argument("--large",type=Path,default=HERE.parent/"v56/results/rows.jsonl");a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.old,p.large,p.output),indent=2,sort_keys=True))
    else:run(p.engine,p.old,p.large,p.output)
