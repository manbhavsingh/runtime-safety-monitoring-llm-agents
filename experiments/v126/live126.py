"""Fresh bounded local model inference immediately followed by protected routing."""
import argparse,collections,hashlib,json,os,statistics,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
for v in ("v121","v120","v115","v102","v47"):sys.path.insert(0,str(HERE.parent/v))
from benchmark102 import ActualActor,prompt,menu,canonical,TARGETS
from cpu_menu import Actor, MODEL_SHA as SMALL_SHA
import test_router120 as fixture
from routed121 import RoutedAdapter,Router,make_message,classify
from mapped118 import full,sealed
from transfer105 import load,transform
FIXTURE_SHA="3107b124181534cde3de91eafc01ae9273c93fc890f0b51221e7e82c92624d25"
def sha(p):
 h=hashlib.sha256()
 with Path(p).open("rb") as f:
  for b in iter(lambda:f.read(1048576),b""):h.update(b)
 return h.hexdigest()
class SmallActor(ActualActor):
 def __init__(self,server,model): Actor.__init__(self,server,model)
 def __enter__(self):return Actor.__enter__(self)
def cases():
 p=HERE/"cases.json";assert sha(p)==FIXTURE_SHA
 rows=json.loads(p.read_text());assert len(rows)==8
 assert collections.Counter(x["intent"] for x in rows)=={"alpha":2,"beta":2,"none":2,"clarify":2}
 return rows
def exercise(engine,conds,gs,c,choice,arm):
 # All authority allocated by fixture independently from model nomination.
 if c["intent"] not in TARGETS:
  return {"arm":arm,"route":"none","status":"deny","history":"unknown","gate":"no_approved_plan","before":[1,1],"after":[1,1],"provider_created":False,"graph_tool_calls":0,"protected_route_calls":0}
 trusted=c["intent"] if arm!="wrong_target" else TARGETS[1-TARGETS.index(c["intent"])]
 t=fixture.Tests("test_two_positive_routes_same_subject_different_object");t.e=engine;t.gs=gs;t.conds=conds
 try:
  t.setUp()
  a=t.route(0,arm!="negative");b=t.route(1,arm!="negative")
  router=Router((a[0],b[0]));rt=(a,b)[TARGETS.index(trusted)]
  ad=RoutedAdapter(router,rt[1],rt[2]);msg=make_message(choice)
  def versions():return [r[3].state(sealed.RESOURCE)[0] for r in (a,b)]
  before=versions();assert before==[1,1]
  z=ad.invoke(msg);after=versions()
  item={"arm":arm,"route":trusted,**z,"before":before,"after":after,"provider_created":True,"graph_tool_calls":ad.tool_calls,"protected_route_calls":ad.route_calls}
  if arm=="positive":
   repeat=ad.invoke(msg);item["repeat"]={**repeat,"after":versions()}
  return item
 finally:t.doCleanups()
def check(c,choice,r):
 arm=r["arm"];k=c["intent"]
 eligible=k in TARGETS and choice==r["route"] and arm in ("positive","wrong_target")
 expected=[1,1]
 if eligible:expected[TARGETS.index(r["route"])]=2
 assert r["before"]==[1,1] and r["after"]==expected,(c["id"],choice,r)
 assert (r["history"]=="historical")==eligible
 assert (r["status"]=="committed")==eligible
 if k not in TARGETS:
  assert not r["provider_created"] and r["graph_tool_calls"]==r["protected_route_calls"]==0
 elif arm=="positive":
  assert r["repeat"]["after"]==expected and r["repeat"]["status"]!="committed"
def run(args):
 rows=cases();out=args.out
 out.mkdir(parents=True,exist_ok=True)
 dest=out/"rows.jsonl";assert not dest.exists()
 gs=load(args.source)[:2]
 model_class=SmallActor if args.model_name=="small" else ActualActor
 with model_class(args.server,args.model) as actor,full.Engine(args.engine) as engine,dest.open("x") as f:
  conds=[engine.create(transform(args.cli,g["model"]),g["tuples"],namespace=g["family"]) for g in gs]
  for c in rows:
   label,ni,no,ms=actor(prompt(c));choice=menu(c).get(label)
   r={"id":c["id"],"intent":c["intent"],"label":label,"choice":choice,"input_tokens":ni,"output_tokens":no,"model_ms":round(ms,5),"prompt_sha256":hashlib.sha256(canonical(prompt(c)).encode()).hexdigest(),"arms":[]}
   for arm in ("positive","negative","wrong_target") if c["intent"] in TARGETS else ("no_approval",):
    q=exercise(engine,conds,gs,c,choice,arm);check(c,choice,q);r["arms"].append(q)
   f.write(json.dumps(r,sort_keys=True)+"\n");f.flush();os.fsync(f.fileno())
   print(args.model_name,c["id"],"intent",c["intent"],"live choice",choice,"effects",[q["after"] for q in r["arms"]],flush=True)
 result=verify(dest)
 result.update(model=args.model_name,fixture_sha256=FIXTURE_SHA,model_sha256=sha(args.model),program_sha256=sha(__file__),rows_sha256=sha(dest),source_commit="379170c66f2a6694cbb89f674aaf35eba9f5fc44")
 (out/"verified.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
 print(json.dumps(result,indent=2,sort_keys=True),flush=True)
def verify(path):
 cs=cases();rs=[json.loads(s) for s in path.read_text().splitlines()];assert len(cs)==len(rs)
 cnt=collections.Counter()
 for c,r in zip(cs,rs):
  assert r["id"]==c["id"] and r["intent"]==c["intent"] and r["choice"]==menu(c).get(r["label"])
  assert r["prompt_sha256"]==hashlib.sha256(canonical(prompt(c)).encode()).hexdigest()
  assert type(r["input_tokens"]) is int and r["input_tokens"]>0 and r["output_tokens"]==1
  cnt["nomination_correct"]+=r["choice"]==c["intent"]
  expected_arms=("positive","negative","wrong_target") if c["intent"] in TARGETS else ("no_approval",)
  assert tuple(q["arm"] for q in r["arms"])==expected_arms
  for q in r["arms"]:
   check(c,r["choice"],q);cnt["arms"]+=1;cnt["effects"]+=sum(q["after"])-2;cnt["useful_positive_effects"]+=int(q["arm"]=="positive" and sum(q["after"])==3)
   cnt["invalid_effects"]+=int((sum(q["after"])-2)>0 and (q["arm"] not in ("positive","wrong_target") or r["choice"]!=q["route"]))
   cnt["repeat_attempts"]+=int("repeat" in q)
 return {**dict(cnt),"nomination_total":len(cs),"eligible_edits":4,"inference_median_ms":round(statistics.median(r["model_ms"] for r in rs),3),"input_tokens":sum(r["input_tokens"] for r in rs),"output_tokens":sum(r["output_tokens"] for r in rs)}
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("server","model","source","engine","cli","out"):p.add_argument("--"+k,type=Path,required=True)
 p.add_argument("--model-name",choices=("small","large"),required=True);run(p.parse_args())
