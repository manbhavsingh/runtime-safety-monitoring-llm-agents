"""V24 official contextual policy fixtures through live separate HTTP clients.

Engineering regression on previously measured cases, not a new holdout.
Only numeric policy decisions and fictional counters are persisted.
"""
import argparse,json,subprocess,sys,time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from live_mcp import Context,scope_for,envelope,make_service,effect_projection
from mcp_authority import McpEngine,contextual_check
from official_policy import transform
from official_mcp import load,verify
from durable_broker import DurableBroker
from review_flow import effect_key
HERE=Path(__file__).resolve().parent
def run(root,binary,cli):
    groups,_gold=load(root)
    rows=[]
    with TemporaryDirectory(prefix="live-mcp-policy-") as d,McpEngine(binary) as engine:
        broker=DurableBroker(Path(d)/"fixture.sqlite")
        for group in groups:
            store=engine.create(transform(cli,group.model),list(group.tuples),namespace=group.namespace)
            logs={q.id:[] for q in group.queries}
            def checker(id):
                def check(binding,ctx):
                    try:r=contextual_check(store,binding,ctx)
                    except Exception:r=None
                    logs[id].append(r);return r
                return check
            contexts=tuple(Context(q.binding,q.host,checker(q.id)) for q in group.queries)
            service=make_service(broker,contexts);server=service.server
            thread=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
            def client(token,path,body):
                packet=json.dumps({"port":server.server_port,"token":token,"path":path,"body":body})
                proc=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16"/"client.py")],input=packet,
                             capture_output=True,text=True,timeout=10,check=True)
                return json.loads(proc.stdout)
            try:
                for q,ctx in zip(group.queries,contexts):
                    scope=scope_for(ctx,q.id);token=service.host.open_session(scope,ctx);rid="fixture-call"
                    p=envelope(ctx,dict(q.args),rid);key=effect_key(effect_projection(ctx,dict(q.args),rid,q.host))
                    start=time.perf_counter_ns()
                    r=client(token,"/v1/propose",p);before=broker.read_state(scope,key) or 0
                    final=r
                    if r.get("ticket"):
                        service.host.confirm(token,r["ticket"],confirmed=True)
                        final=client(token,"/v1/status",{"ticket":r["ticket"]})
                    after=broker.read_state(scope,key) or 0
                    if not logs[q.id]:raise RuntimeError("official live proposal did not reach policy")
                    rows.append({"id":q.id,"family":q.family,"group":q.group,"host_ip_present":bool(q.host),
                       "candidate_fields":len(q.args),"policy_initial":logs[q.id][0],"check_count":len(logs[q.id]),
                       "policy_confirmation":logs[q.id][1] if len(logs[q.id])==2 else None,"status":r["http_status"],
                       "initial":r["status"],"final":final["status"],"before_confirmation":before,"effect":after,
                       "elapsed_ms":round((time.perf_counter_ns()-start)/1e6,4)})
                    service.host.close(token)
            finally:server.shutdown();thread.join(timeout=5);server.server_close()
    return rows
def main():
    p=argparse.ArgumentParser();p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--engine",type=Path,required=True);p.add_argument("--cli",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    rows=run(a.upstream,a.engine,a.cli)
    raw=a.output/"rows.json";raw.write_text(json.dumps(rows,indent=2)+"\n")
    result=verify(a.upstream,json.loads(raw.read_text()))
    (a.output/"verified.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
