"""Build a self-contained offline evidence explorer from frozen numeric rows."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;E=HERE.parent
def load(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
cases=load(E/"v116/cases.json");noms={r["id"]:r for r in rows(E/"v116/artifacts/nominations.jsonl")};replay=rows(E/"v116/artifacts/rows.jsonl")
assert len(cases)==16 and len(replay)==32
data=[]
for c in cases:
    arms={r["arm"]:r for r in replay if r["id"]==c["id"]}
    assert set(arms)=={"positive","negative"}
    n=noms[c["id"]]
    simple={}
    for a,r in arms.items():
        rt=r["runtime"]
        simple[a]={"gate":r["gate"],"tool_calls":r["tool_calls"],"effect":r["effect"],"authenticated":r["authenticated"],"native_mint":bool(rt and rt["native_mint"]),"conditional_wrapper":bool(rt and rt["conjunctive_persisted"]),"dispatch":rt["dispatch"] if rt else None,"history":rt["history"] if rt else None}
    data.append({"id":c["id"],"prompt":c["prompt"],"intent":c["intent"],"choice":n["choice"],"eligible":arms["positive"]["eligible"],"schedule":c["schedule"],"positive":simple["positive"],"negative":simple["negative"]})
cost=load(E/"v117/artifacts/verified.json")
maps=load(E/"v119/artifacts/verified.json")
payload=json.dumps({"cases":data,"cost":cost,"mapping":maps},ensure_ascii=False,sort_keys=True).replace("<","\\u003c")
template=(HERE/"template.html").read_text()
assert template.count("__EVIDENCE_JSON__")==1
out=HERE/"evidence-atlas.html";out.write_text(template.replace("__EVIDENCE_JSON__",payload))
print(f"{out.name} {out.stat().st_size} bytes sha256={hashlib.sha256(out.read_bytes()).hexdigest()}")
