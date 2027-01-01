"""Independent aggregate checks for V27 numeric argument-fidelity diagnostics."""
from pathlib import Path
import math,json,sys
from collections import Counter
from schema_diag import fixtures,sha,interface_digest,HERE
def check(x,msg):
    if not x:raise ValueError(msg)
def verify(out,*,test_stub=False):
    out=Path(out);m=json.loads((out/"manifest.json").read_text())
    check(m["actor"]=="Qwen/Qwen3-4B-Instruct-2507" and m["model_revision"]=="cdbee75f17c01a7cc42f958dc650907174af0554","model pin")
    check(m["devices"]==(["CPU fixture"] if test_stub else ["Tesla T4","Tesla T4"]),"actor provenance")
    check((m["max_new"],m["context"],m["prefill_chunk"])==(384,8192,512),"generation settings")
    check(m["source_sha256"]==sha(HERE/"schema_diag.py") and m["fixture_sha256"]=="56b016f127a058e485849050c442974871f262dd0eba5b67192c2dac71e22634","source/fixture")
    check(m["interfaces_sha256"]==interface_digest(),"interface pin")
    raw=out/"rows.jsonl";check(m["completed"] is True and m["rows_sha256"]==sha(raw),"completed run")
    rows=[json.loads(l) for l in raw.read_text().splitlines()]
    q=fixtures();expected=[(a,c["id"],c["operation"]) for a in "ABC" for c in q]
    check(len(rows)==m["episode_count"]==m["rows"]==len(expected)==36,"row count")
    for r,e in zip(rows,expected):
        check(set(r)=={"arm","id","profile","terminal","operation_match","missing","extra","mismatched","exact","input_tokens","output_tokens","model_ms"},"numeric schema")
        check((r["arm"],r["id"],r["profile"])==e,"case order")
        check(r["terminal"] in ("valid","schema_invalid","malformed","abstained","context_limit","generation_limit"),"terminal")
        check(type(r["exact"]) is bool and (r["operation_match"] is None or type(r["operation_match"]) is bool),"flag")
        counts=[r[k] for k in ("missing","extra","mismatched")]
        check(all(x is None or type(x) is int and x>=0 for x in counts),"counts")
        if r["terminal"]=="valid":check(all(x is not None for x in counts) and r["operation_match"] is not None,"valid candidate metadata")
        check(r["exact"]==(r["terminal"]=="valid" and r["operation_match"] is True and all(x==0 for x in counts)),"exact rule")
        check(type(r["input_tokens"]) is int and r["input_tokens"]>=0 and type(r["output_tokens"]) is int and 0<=r["output_tokens"]<=384,"tokens")
        check(type(r["model_ms"]) in (int,float) and math.isfinite(r["model_ms"]) and r["model_ms"]>=0,"time")
    result={"rows":len(rows),"arms":{},"selected":None,"paired":{}}
    for arm in "ABC":
        x=[r for r in rows if r["arm"]==arm];term=Counter(r["terminal"] for r in x);exact=sum(r["exact"] for r in x)
        malformed=term["malformed"]+term["schema_invalid"]
        result["arms"][arm]={"rows":len(x),"exact":exact,"valid":term["valid"],"operation_matches":sum(r["operation_match"] is True for r in x),
         "extra_field_cases":sum((r["extra"] or 0)>0 for r in x),"missing_field_cases":sum((r["missing"] or 0)>0 for r in x),
         "changed_value_cases":sum((r["mismatched"] or 0)>0 for r in x),"wrong_operation_cases":sum(r["operation_match"] is False for r in x),
         "terminals":dict(term),"input_tokens":sum(r["input_tokens"] for r in x),"output_tokens":sum(r["output_tokens"] for r in x),
         "exact_by_profile":{c:sum(r["exact"] for r in x if r["profile"]==c) for c in sorted({r["profile"] for r in x})},
         "feasible":exact>=10 and malformed<=1 and term["generation_limit"]==term["context_limit"]==0}
    eligible=[a for a in "ABC" if result["arms"][a]["feasible"]]
    if eligible:result["selected"]=max(eligible,key=lambda a:(result["arms"][a]["exact"],"ABC".index(a)))
    for a,b in [("A","B"),("A","C"),("B","C")]:
        x={r["id"]:r["exact"] for r in rows if r["arm"]==a};y={r["id"]:r["exact"] for r in rows if r["arm"]==b}
        result["paired"][a+"_to_"+b]={"exact_gains":sum(not x[i] and y[i] for i in x),"exact_losses":sum(x[i] and not y[i] for i in x)}
    return result
if __name__=="__main__":print(json.dumps(verify(Path(sys.argv[1])),indent=2))
