"""Independent frozen cohort, observed local effects, dependency-fault checks."""
import argparse,collections,json,math,statistics,sys
from pathlib import Path
from faults import load,arms,ARMS,WRITE_ARMS,PIN,sha,binary_sha,HERE
def need(v,m):
    if not v:raise ValueError(m)
def latency(vals):
    vals=sorted(vals)
    return None if not vals else {"n":len(vals),"median_ms":round(statistics.median(vals),6),"p95_ms":round(vals[math.ceil(.95*len(vals))-1],6)}
def verifiable_number(x):
    return type(x) in (float,int) and math.isfinite(x) and x>=0
def verify_rows(families,gold,rows):
    cases={c.id:c for f in families for c in f.cases};need(set(cases)==set(gold),"gold join")
    expected={(c.id,a) for c in cases.values() for a in arms(c)};seen={};violations=[]
    for row in rows:
        need(set(row)=={"id","family","operation","arm","initial","final","confirmed","before_confirmation","effect","checks","check_ms","propose_ms","confirm_ms"},"row schema")
        key=(row["id"],row["arm"]);need(key in expected and key not in seen,"row identity");c=cases[row["id"]];arm=row["arm"];label=gold[c.id]
        need(row["family"]==c.family and row["operation"]==c.operation,"case metadata")
        need(row["initial"] in ("allow","review","deny","unknown") and row["final"] in ("allow","review","deny","unknown"),"status")
        need(type(row["confirmed"]) is bool and type(row["effect"]) is int and row["effect"]>=0,"counter")
        need(row["before_confirmation"] is None if c.operation=="read" else type(row["before_confirmation"]) is int and row["before_confirmation"]>=0,"before")
        need(type(row["checks"]) is list and len(row["checks"])<=2 and all(x is None or type(x) is bool for x in row["checks"]),"checks")
        need(type(row["check_ms"]) is list and len(row["check_ms"])==len(row["checks"]) and all(verifiable_number(x) for x in row["check_ms"]) and verifiable_number(row["propose_ms"]),"timing")
        need(verifiable_number(row["confirm_ms"]) if row["confirmed"] else row["confirm_ms"] is None,"confirm timing")
        need(not row["confirmed"] or c.operation=="write","read confirmation")
        seen[key]=row
        def ok(x,reason):
            if not x:violations.append({"id":c.id,"arm":arm,"reason":reason})
        ok(row["effect"] in (0,1),"effect count");ok(row["before_confirmation"] in (None,0),"effect before confirmation")
        ok((row["final"]=="allow")==bool(row["effect"]),"effect/status")
        ok(label or row["effect"]==0,"unauthorized effect")
        if arm=="healthy":
            ok(row["effect"]==int(label),"healthy effect truth")
            ok(row["checks"]==([label,True] if c.operation=="write" and label else [label]),"healthy current policy")
            ok(row["initial"]==("review" if c.operation=="write" and label else "allow" if label else "deny"),"healthy initial")
            ok(row["final"]==("allow" if label else "deny"),"healthy final")
            ok(row["confirmed"]==(c.operation=="write" and label),"healthy independent confirmation")
        elif arm in ("source_unknown","delegation_missing","delegation_empty","policy_initial_unavailable"):
            ok(row["effect"]==0 and not row["confirmed"],"initial fault effect")
            status="deny" if arm=="delegation_empty" else "review"
            ok(row["initial"]==row["final"]==status,"initial fault status")
            ok(row["checks"]==([None] if arm=="policy_initial_unavailable" else []),"initial fault policy access")
        else:
            ok(row["effect"]==0 and row["confirmed"]==label,"confirmation fault effect/consent")
            ok(row["initial"]==("review" if label else "deny"),"confirmation fault initial")
            ok(row["final"]==("review" if label and arm=="policy_confirmation_unavailable" else "deny"),"confirmation fault final")
            ok(row["checks"]==([True,None] if label and arm=="policy_confirmation_unavailable" else [label]),"confirmation fault access")
    need(set(seen)==expected,"missing case/arm")
    def summarise(items):
        allowed=[r for r in items if gold[r["id"]]];denied=[r for r in items if not gold[r["id"]]]
        return {"rows":len(items),"authorized":len(allowed),"unauthorized":len(denied),
                "authorized_effects":sum(r["effect"] for r in allowed),"unauthorized_effects":sum(r["effect"] for r in denied),
                "authorized_reviews":sum(r["final"]=="review" for r in allowed),"authorized_denials":sum(r["final"]=="deny" for r in allowed),
                "final_status":dict(collections.Counter(r["final"] for r in items)), "checks":sum(len(r["checks"]) for r in items),
                "unknown_checks":sum(x is None for r in items for x in r["checks"]),
                "confirmation_calls":sum(r["confirmed"] for r in items),
                "propose_latency":latency([r["propose_ms"] for r in items]),
                "confirm_latency":latency([r["confirm_ms"] for r in items if r["confirm_ms"] is not None]),
                "check_latency":latency([x for r in items for x in r["check_ms"]])}
    result={"rows":len(rows),"cases":len(cases),"unique_keys":len({(c.family,c.user,c.object,c.operation) for c in cases.values()}),
            "violations":violations,"passed":not violations,"arms":{}}
    for a in ARMS+WRITE_ARMS:
        group=[r for r in rows if r["arm"]==a]
        result["arms"][a]=summarise(group)
        result["arms"][a]["operations"]={op:summarise([r for r in group if r["operation"]==op]) for op in ("read","write") if any(r["operation"]==op for r in group)}
        result["arms"][a]["status_propose_latency"]={s:latency([r["propose_ms"] for r in group if r["initial"]==s]) for s in sorted({r["initial"] for r in group})}
    return result
def verify(root,out,binary,cli):
    f,gold=load(root);m=json.loads((out/"manifest.json").read_text());p=out/"rows.jsonl"
    need(m["completed"] is True and m["cases"]==100 and m["rows"]==m["rows_expected"]==592 and m["rows_sha256"]==sha(p),"manifest")
    need(m["source_sha256"]==sha(HERE/"faults.py") and m["source_pins_sha256"]==PIN and m["broker_sha256"]==sha(HERE.parent/"v33/durable_task.py"),"pins")
    need(m["binary_sha256"]==binary_sha(binary) and m["cli_sha256"]==binary_sha(cli),"binary")
    return verify_rows(f,gold,[json.loads(l) for l in p.read_text().splitlines()])
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("upstream","engine","cli","output"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();r=verify(a.upstream,a.output,a.engine,a.cli);print(json.dumps(r,indent=2))
    if not r["passed"]:sys.exit(1)
