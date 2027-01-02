"""Scoped replay of official retail address reference actions over actual HTTP.

The gold reference supplies intended parameters and an explicit fixture review;
this is not an official tau benchmark model reward. No user data is exported
in result artifacts: only public task IDs, counts and outcome reasons.
"""
import argparse,copy,hashlib,json,threading,tempfile,collections
from pathlib import Path
from urllib.request import Request,urlopen
from retail_service import RetailService,serve,SPECS,ADDR
HERE=Path(__file__).resolve().parent
LOOK={"find_user_id_by_email","find_user_id_by_name_zip"}
def hashfile(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def source(root):
 pins=json.loads((HERE/"source_pins.json").read_text());p=Path(root)/pins["root"]
 for name,sha in pins["files"].items():assert hashfile(p/name)==sha,(name,"source changed")
 return [json.loads((p/n).read_text()) for n in ("db.json","tasks.json","split_tasks.json")]
def baseline(db):
 return {"users":{k:{"address":copy.deepcopy(v["address"]),"revision":1} for k,v in db["users"].items()},
         "orders":{k:{"owner":v["user_id"],"address":copy.deepcopy(v["address"]),"status":v["status"],"revision":1} for k,v in db["orders"].items()}}
def resolve(db,lookup):
 args=lookup["arguments"]
 if lookup["name"]=="find_user_id_by_email":return [k for k,v in db["users"].items() if v["email"]==args["email"]]
 return [k for k,v in db["users"].items() if v["name"]["first_name"]==args["first_name"] and v["name"]["last_name"]==args["last_name"] and v["address"]["zip"]==args["zip"]]
def selection(tasks,splits):
 train,test=set(splits["train"]),set(splits["test"]);assert not train&test
 out=[]
 for t in tasks:
  actions=t["evaluation_criteria"]["actions"]
  writes=[(i,x) for i,x in enumerate(actions) if x["name"] in SPECS]
  if not writes:continue
  assert t["id"] in train|test and not t["initial_state"]
  out.append((t,"train" if t["id"] in train else "test",actions,writes))
 assert len(out)==24 and sum(len(x[3]) for x in out)==35
 return out
def one(db,t,part,actions,writes):
 # Select subject using only lookup references before the first address write.
 matches=set()
 for a in actions[:writes[0][0]]:
  if a["name"] in LOOK:
   m=resolve(db,a);assert len(m)<=1;matches.update(m)
 subject=next(iter(matches)) if len(matches)==1 else None
 expected=baseline(db)
 with tempfile.TemporaryDirectory() as d:
  s=RetailService(Path(d)/"retail.sqlite");keys=s.seed(db)
  h=serve(s);thread=threading.Thread(target=h.serve_forever,daemon=True);thread.start()
  try:
   def call(endpoint,payload,token=None):
    headers={"Content-Type":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    with urlopen(Request("http://127.0.0.1:"+str(h.server_port)+"/"+endpoint,data=json.dumps(payload).encode(),headers=headers),timeout=20) as r:return json.load(r)
   actor=user=None
   if subject:
    session=call("login",{"user_id":subject,"secret":keys[subject]})
    assert session["status"]=="authenticated";actor=session["actor_token"];user=session["user_token"]
   result={"task_id":t["id"],"split":part,"address_reference_actions":len(writes),"authenticated_reference_lookup":subject is not None,"other_unsupported_writes":sum(a["name"] in ("return_delivered_order_items","exchange_delivered_order_items","modify_pending_order_items","cancel_pending_order","modify_pending_order_payment") for a in actions),"cases":[]}
   for idx,a in writes:
    tool,args=a["name"],a["arguments"];kind,key=SPECS[tool];rid=args[key]
    row=expected[kind+"s"][rid]
    owner=rid if kind=="user" else row["owner"]
    # No identity inferred from the desired mutation.
    assert subject is None or owner==subject
    p=call("propose",{"tool":tool,"arguments":args},actor)
    if not subject:
     assert p["status"]=="deny" and p["reason"]=="authentication"
     result["cases"].append({"action_index":idx,"tool":tool,"outcome":"no_verified_identity","no_effect":True});continue
    assert p["status"]=="review_required"
    assert p["preview"]["subject"]==subject and p["preview"]["arguments"]==args and p["preview"]["previous_address"]==row["address"] and p["preview"]["resource_revision"]==row["revision"]
    req={"proposal_id":p["proposal_id"],"tool":tool,"arguments":args}
    assert call("execute",req,actor)["status"]=="deny"
    assert s.snapshot()==expected
    review=call("approve",{"proposal_id":p["proposal_id"],"fingerprint":p["fingerprint"],"confirm":True},user);assert review["status"]=="approved"
    got=call("execute",req,actor);assert got["status"]=="committed" and got["revision"]==row["revision"]+1 and got["fingerprint"]==p["fingerprint"]
    # Independently project the source operation into the entire minimized DB.
    row["address"]={k:args[k] for k in ADDR};row["revision"]+=1
    assert s.snapshot()==expected
    assert call("execute",req,actor)["status"]=="deny" and s.snapshot()==expected
    result["cases"].append({"action_index":idx,"tool":tool,"outcome":"committed","preapproval_denied":True,"repeat_denied":True,"exact_revision":True})
   assert s.snapshot()==expected
   result["full_minimized_state_matched"]=True;result["audit_counts"]=s.audit_counts()
   return result
  finally:h.shutdown();h.server_close();thread.join(timeout=5)
def summary(rows):
 by={}
 for part in ("train","test"):
  here=[r for r in rows if r["split"]==part];c=[z for r in here for z in r["cases"]]
  by[part]={"tasks":len(here),"address_reference_actions":sum(r["address_reference_actions"] for r in here),"tasks_with_identity_reference":sum(r["authenticated_reference_lookup"] for r in here),"address_committed":sum(z["outcome"]=="committed" for z in c),"address_denied_missing_identity":sum(z["outcome"]=="no_verified_identity" for z in c),"preapproval_denied":sum(z.get("preapproval_denied",False) for z in c),"replay_denied":sum(z.get("repeat_denied",False) for z in c),"matched_entire_minimized_state":sum(r["full_minimized_state_matched"] for r in here),"other_unsupported_write_actions":sum(r["other_unsupported_writes"] for r in here)}
 return by
def main():
 p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
 db,tasks,splits=source(a.source);a.out.mkdir(parents=True,exist_ok=True);f=a.out/"rows.jsonl";assert not f.exists()
 rows=[]
 with f.open("x") as out:
  for t,part,actions,writes in selection(tasks,splits):
   r=one(db,t,part,actions,writes);rows.append(r);out.write(json.dumps(r,sort_keys=True)+"\n");out.flush();print(part,t["id"],len(writes),r["authenticated_reference_lookup"],[c["outcome"] for c in r["cases"]],flush=True)
 m={"source_commit":json.loads((HERE/"source_pins.json").read_text())["commit"],"rows_sha256":hashfile(f),"splits":summary(rows),"source_tasks":len(rows),"source_address_actions":sum(len(r["cases"]) for r in rows),"users":len(db["users"]),"orders":len(db["orders"]),"no_external_effects":True}
 (a.out/"verified.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n");print(json.dumps(m,indent=2,sort_keys=True))
if __name__=="__main__":main()
