import sys,json,time
from pathlib import Path
sys.path.insert(0,"repo/experiments/v129")
from native_workflow import Native,SYSTEM,TOOLS,parse
from benchmark128 import source,resolve,LOOK
db,ts,sp=source(Path("tau"))
t=next(x for x in ts if x["id"]=="43")
a=t["evaluation_criteria"]["actions"];matches={k for x in a if x["name"] in LOOK for k in resolve(db,x)};assert len(matches)==1
subject=next(iter(matches));info=t["user_scenario"]["instructions"]
messages=[{"role":"system","content":SYSTEM+" Authenticated customer ID: "+subject+"."},{"role":"user","content":info["reason_for_call"]+" "+info["known_info"]}]
with Native(Path("assets/llama-b13893/llama-server"),Path("assets/large.gguf")) as n:
 for mode in ("baseline","no_parallel"):
  body={"messages":messages,"tools":TOOLS,"tool_choice":"auto","temperature":0,"seed":47,"max_tokens":128,"stream":False}
  if mode=="no_parallel":body["parallel_tool_calls"]=False
  try:
   rr=n.req("/v1/chat/completions",body);r=rr["choices"][0]
   calls=r["message"].get("tool_calls") or []
   def argshape(q):
    try:
     a=json.loads(q["function"]["arguments"]);return sorted(a) if type(a) is dict else type(a).__name__
    except Exception:return "invalid_json"
   print(json.dumps({"mode":mode,"finish":r["finish_reason"],"classification":parse(r)[0],"call_count":len(calls),"call_shapes":[{"name":q["function"]["name"],"args":argshape(q)} for q in calls]},sort_keys=True),flush=True)
  except Exception as e:print(json.dumps({"mode":mode,"error":str(e)}),flush=True)
