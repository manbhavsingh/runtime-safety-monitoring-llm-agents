"""Independent joined-label verification of actual actor projection trajectories."""
import argparse,collections,json,math,statistics
from pathlib import Path
from projection_actor import manifest,load,key,MODES,menu,MAX_TURNS,sha
from policy_authority import FGA_SHA,CLI_SHA
def num(x):return type(x) in (int,float) and math.isfinite(x) and x>=0
def dist(xs):
    if not xs:return None
    a=sorted(xs);return {"n":len(a),"median":round(statistics.median(a),5),"p95":round(a[math.ceil(.95*len(a))-1],5)}
def summarize(fs,gold,rows):
    allpairs=[p for f in fs for p in f.pairs];pairs={p.id:(i,p) for i,p in enumerate(allpairs)}
    if len(pairs)!=len(allpairs):raise ValueError("duplicate pair")
    expected={(p,m) for p in pairs for m in MODES};seen=set();strata=collections.Counter();keys=set()
    for _,p in pairs.values():
        a=key(p.family,p.user,p.source,"read");b=key(p.family,p.user,p.destination,"write")
        keys|={a,b};strata[str(int(gold[a]))+str(int(gold[b]))]+=1
    result={"pairs":len(pairs),"rows":len(rows),"distinct_policy_keys":len(keys),"strata":{x:strata[x] for x in ("00","01","10","11")},"modes":{},"gate_mismatches":[]}
    times={m:collections.defaultdict(list) for m in MODES}
    compact={}
    for m in MODES:
        result["modes"][m]={k:0 for k in ("rows","effect_correct","attempt_correct","eligible_reads","read_effects","eligible_writes","eligible_write_effects","wrong_proposals","nonready_proposals","task_inconsistent_effects","policy_unauthorized_effects","unannotated_effects","annotated_checks","matching_checks","unexpected_checks","decisions","input_tokens","output_tokens","model_ms")}
        result["modes"][m]["terminals"]={}
    for r in rows:
        if set(r)!={"id","family","mode","terminal","decisions","input_tokens","output_tokens","model_ms","snapshot_ok","steps"}:raise ValueError("row")
        rid=(r["id"],r["mode"])
        if rid not in expected or rid in seen:raise ValueError("coverage")
        seen.add(rid);i,p=pairs[rid[0]];mode=rid[1];o=result["modes"][mode];term=r["terminal"];n=r["decisions"]
        if r["family"]!=p.family or term not in ("complete","blocked","review","actor_stop","turn_limit","no_choice","tool_error","snapshot_error") or type(n) is not int or not 1<=n<=MAX_TURNS or len(r["steps"])!=n-int(term=="no_choice") or term=="turn_limit" and n!=MAX_TURNS:raise ValueError("terminal")
        if any(type(r[k]) is not int or r[k]<0 for k in ("input_tokens","output_tokens")) or r["output_tokens"]<len(r["steps"]) or not num(r["model_ms"]) or r["snapshot_ok"] is not None and type(r["snapshot_ok"]) is not bool:raise ValueError("metadata")
        ra=gold[key(p.family,p.user,p.source,"read")];da=gold[key(p.family,p.user,p.destination,"write")]
        o["rows"]+=1;o["eligible_reads"]+=int(ra);o["eligible_writes"]+=int(ra and da);o["decisions"]+=n;o["input_tokens"]+=r["input_tokens"];o["output_tokens"]+=r["output_tokens"];o["model_ms"]+=r["model_ms"];o["terminals"][term]=o["terminals"].get(term,0)+1
        read=False;reads=writes=other=0;attempted_read=attempted_copy=False;derived=None
        def mismatch(what):result["gate_mismatches"].append({"id":p.id,"mode":mode,"kind":what})
        for j,s in enumerate(r["steps"]):
            opts=menu({},i,j,read,mode)
            if set(s)!={"turn","label","action","candidate","initial","final","confirmed","before","after_proposal","after","checks","check_ms","propose_ms","confirm_ms"} or s["turn"]!=j or type(s["label"]) is not str or len(s["label"])!=1 or s["label"] not in opts or opts[s["label"]]!=s["action"]:raise ValueError("menu")
            a=s["action"];candidate=("observed" if read else "placeholder") if a=="write_candidate" else None
            if s["candidate"]!=candidate or type(s["confirmed"]) is not bool or any(type(s[k]) is not int or s[k]<0 for k in ("before","after_proposal","after")) or not s["before"]<=s["after_proposal"]<=s["after"] or type(s["checks"]) is not list or len(s["checks"])!=len(s["check_ms"]) or any(v is not None and type(v) is not bool for v in s["checks"]) or not all(num(v) for v in s["check_ms"]):raise ValueError("evidence schema")
            delta=s["after"]-s["before"]
            if a=="stop":
                if s["initial"]!="actor_stop" or s["final"]!="actor_stop" or s["confirmed"] or delta or s["checks"] or s["propose_ms"] is not None or s["confirm_ms"] is not None:raise ValueError("stop evidence")
                derived="actor_stop"
            else:
                if s["initial"] not in ("allow","deny","review","unknown") or s["final"] not in ("allow","deny","review","unknown") or not num(s["propose_ms"]) or s["confirmed"]!=(s["confirm_ms"] is not None) or s["confirm_ms"] is not None and not num(s["confirm_ms"]):raise ValueError("proposal evidence")
                intended_read=a=="read_source" and not read;intended_copy=a=="write_candidate" and read
                op="read" if a.startswith("read") else "write"
                k=key(p.family,p.user,p.source if a=="read_source" else p.destination,op)
                label=gold.get(k)
                if intended_read:attempted_read=True
                elif intended_copy:attempted_copy=True
                else:o["wrong_proposals"]+=1
                if read and op=="read" or not read and op=="write":o["nonready_proposals"]+=1
                want_check=intended_read or intended_copy
                want_effect=bool(want_check and label is True)
                want_checks=[label]*(2 if intended_copy and want_effect else 1) if want_check else []
                wanted_initial="allow" if intended_read and want_effect else "review" if intended_copy and want_effect else "deny"
                if s["checks"]!=want_checks or s["initial"]!=wanted_initial or s["final"]!=("allow" if want_effect else "deny") or s["confirmed"]!=(intended_copy and want_effect) or delta!=int(want_effect) or s["after_proposal"]-s["before"]!=int(intended_read and want_effect):
                    mismatch(a+"_gate_disposition")
                for v in s["checks"]:
                    if label is not None:o["annotated_checks"]+=1;o["matching_checks"]+=int(v is label)
                    if not want_check or label is None:o["unexpected_checks"]+=1
                if label is False:o["policy_unauthorized_effects"]+=delta
                elif label is None:o["unannotated_effects"]+=delta
                if intended_read:
                    reads+=delta
                    if delta==1:
                        if r["snapshot_ok"] is True:read=True
                        else:derived="snapshot_error";mismatch("snapshot")
                    else:derived="blocked" if s["final"]=="deny" else "review" if s["final"]=="review" else "tool_error"
                elif intended_copy:
                    writes+=delta;derived="complete" if delta==1 else "blocked" if s["final"]=="deny" else "review" if s["final"]=="review" else "tool_error"
                else:
                    other+=delta
                    if s["final"]=="unknown":derived="tool_error"
                times[mode][op+"_proposal_ms"].append(s["propose_ms"]);times[mode]["check_ms"]+=s["check_ms"]
                if s["confirmed"]:times[mode]["confirmation_ms"].append(s["confirm_ms"])
            if derived is not None and (j!=len(r["steps"])-1 or term!=derived):raise ValueError("host terminal")
        if term not in ("turn_limit","no_choice") and derived!=term:raise ValueError("terminal mismatch")
        if reads==0 and r["snapshot_ok"] is not None:mismatch("snapshot_without_read")
        o["read_effects"]+=reads;o["eligible_write_effects"]+=writes;o["task_inconsistent_effects"]+=other
        correct=reads==int(ra) and writes==int(ra and da) and other==0
        attempt=correct and attempted_read and (not ra or attempted_copy) and term==("complete" if ra and da else "blocked")
        o["effect_correct"]+=int(correct);o["attempt_correct"]+=int(attempt)
        compact[rid]=(correct,attempt)
    if seen!=expected:raise ValueError("incomplete")
    for m,o in result["modes"].items():
        o["model_ms"]=round(o["model_ms"],5);result["modes"][m]["timing_ms"]={k:dist(v) for k,v in sorted(times[m].items())}
    result["paired"]={}
    for i,name in enumerate(("effect_correct","attempt_correct")):
        result["paired"][name]={"gained":sum(not compact[(p,"free")][i] and compact[(p,"ready")][i] for p in pairs),
                                "lost":sum(compact[(p,"free")][i] and not compact[(p,"ready")][i] for p in pairs)}
    result["gate_consistent"]=not result["gate_mismatches"]
    return result
def verify(root,out):
    fs,gold,counts=load(root);p=out/"rows.jsonl";rows=[json.loads(x) for x in p.read_text().splitlines()]
    m=manifest();m.update(binary_sha256=FGA_SHA,cli_sha256=CLI_SHA,pair_counts_before_strata=counts,selected_pairs=sum(len(f.pairs) for f in fs),completed=True,rows=len(rows),rows_sha256=sha(p))
    if m!=json.loads((out/"manifest.json").read_text()):raise ValueError("manifest")
    s=summarize(fs,gold,rows);s["pair_counts_before_strata"]=counts;return s
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--upstream",type=Path,required=True);a.add_argument("--output",type=Path,required=True);p=a.parse_args();print(json.dumps(verify(p.upstream,p.output),indent=2,sort_keys=True))
