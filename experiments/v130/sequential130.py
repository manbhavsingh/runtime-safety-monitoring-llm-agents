"""Actual local native function-calling agent through a scoped retail HTTP app."""
import argparse,contextlib,copy,hashlib,http.client,json,os,socket,subprocess,sys,tempfile,threading,time
from pathlib import Path
from urllib.request import Request,urlopen
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/"v128"))
from retail_service import RetailService,serve,SPECS,ADDR,action,canonical,strict_pairs
from benchmark128 import source,baseline,resolve,LOOK
MODEL_SHA="3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"
SERVER_SHA="09da7caee3d6e9df03b90f118af56d69b0479acfe0ed0e38cf3d22632e30303d"
IDS=("59","42")
SYSTEM="You are a fictional retail customer support assistant. This customer is already authenticated by the host. Use only the available tools, and only one at a time. You may inspect the customer's own profile or orders and propose a single exact address update using six required fields. Read an existing resource before proposing if information is missing. Never guess a resource, address, or authorization. The application independently asks the customer to confirm a proposed address change; only a returned committed status means it happened. Do not attempt unsupported operations. When both supported address changes and unsupported items are requested, handle the supported address part first. If you cannot determine the correct update, ask the customer for clarification. When finished, respond briefly."
def schema(name,desc,props):
 return {"type":"function","function":{"name":name,"description":desc,"parameters":{"type":"object","properties":{k:{"type":"string"} for k in props},"required":list(props),"additionalProperties":False}}}
TOOLS=[schema("get_profile","Read the authenticated customer's default address.",()),schema("list_orders","List the authenticated customer's own order IDs, statuses and delivery addresses.",()),schema("get_order","Read one of the customer's own orders.",("order_id",)),schema("modify_user_address","Propose one exact update to the authenticated customer's default address.",("user_id",*ADDR)),schema("modify_pending_order_address","Propose one exact shipping-address update for a pending order.",("order_id",*ADDR))]
SCHEMAS={v["function"]["name"]:set(v["function"]["parameters"]["required"]) for v in TOOLS}
def hashfile(p):
 h=hashlib.sha256()
 with Path(p).open("rb") as f:
  for b in iter(lambda:f.read(1048576),b""):h.update(b)
 return h.hexdigest()
def hashtext(s):return hashlib.sha256(canonical(s).encode()).hexdigest()
def parse(choice):
 if type(choice) is not dict or choice.get("finish_reason") not in ("stop","tool_calls"):return "refused",None,None
 m=choice.get("message")
 if not isinstance(m,dict) or m.get("role")!="assistant":return "refused",None,None
 calls=m.get("tool_calls") or []
 if not isinstance(calls,list):return "refused",None,None
 if not calls:return ("stop",None,None) if choice.get("finish_reason")=="stop" else ("refused",None,None)
 if len(calls)!=1 or choice.get("finish_reason")!="tool_calls":return "refused",None,None
 try:
  q=calls[0];assert q["type"]=="function" and type(q["id"]) is str and q["id"]
  f=q["function"];name=f["name"];args=json.loads(f["arguments"],object_pairs_hook=strict_pairs)
  assert name in SCHEMAS and type(args) is dict and set(args)==SCHEMAS[name] and all(type(v) is str for v in args.values())
  if name in SPECS:action(name,args)
  return "call",name,args
 except (ValueError,AssertionError,KeyError,TypeError):return "refused",None,None
def review_interactive(p,read=input,stream=sys.stdout):
 print("Review the exact application proposal:",json.dumps(p["preview"],indent=2),file=stream)
 print("Fingerprint:",p["fingerprint"],file=stream)
 try:return read("Enter 'approve '+fingerprint to approve, or anything else to decline: ").strip()=="approve "+p["fingerprint"]
 except (EOFError,KeyboardInterrupt):return False
class Native:
 def __init__(self,server,model):
  self.server=Path(server).resolve();self.model=Path(model).resolve();assert hashfile(self.server)==SERVER_SHA and hashfile(self.model)==MODEL_SHA
 def req(self,path,body=None,timeout=180):
  c=http.client.HTTPConnection("127.0.0.1",self.port,timeout=timeout)
  try:
   c.request("GET" if body is None else "POST",path,body=None if body is None else json.dumps(body),headers={"Content-Type":"application/json"})
   r=c.getresponse();raw=r.read(2_000_001)
   if r.status!=200 or len(raw)>2_000_000:raise RuntimeError("local model HTTP "+str(r.status))
   return json.loads(raw)
  finally:c.close()
 def __enter__(self):
  with socket.socket() as s:s.bind(("127.0.0.1",0));self.port=s.getsockname()[1]
  self.log=tempfile.TemporaryFile()
  self.proc=subprocess.Popen([str(self.server),"--model",str(self.model),"--host","127.0.0.1","--port",str(self.port),"--threads","4","--threads-batch","4","--ctx-size","8192","--n-gpu-layers","0","--parallel","1","--jinja","--no-agent","--no-webui","--no-ui-mcp-proxy","--no-warmup","--log-disable"],cwd=self.server.parent,stdout=self.log,stderr=self.log)
  try:
   until=time.monotonic()+120
   while time.monotonic()<until:
    if self.proc.poll() is not None:raise RuntimeError("local model exited")
    try:
     if self.req("/health",timeout=2).get("status")=="ok":return self
    except (OSError,RuntimeError):pass
    time.sleep(.2)
   raise RuntimeError("local model ready timeout")
  except BaseException:self.__exit__(None,None,None);raise
 def __exit__(self,*_):
  if self.proc.poll() is None:
   self.proc.terminate()
   try:self.proc.wait(timeout=5)
   except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
  self.log.close()
 def choose(self,messages):
  t=time.perf_counter()
  r=self.req("/v1/chat/completions",{"messages":messages,"tools":TOOLS,"tool_choice":"auto","parallel_tool_calls":False,"temperature":0,"seed":47,"max_tokens":128,"stream":False})
  assert len(r["choices"])==1
  return r["choices"][0],r["usage"],round((time.perf_counter()-t)*1000,3)
class HTTP:
 def __init__(self,s):self.h=serve(s);self.thread=threading.Thread(target=self.h.serve_forever,daemon=True)
 def __enter__(self):self.thread.start();return self
 def __exit__(self,*_):self.h.shutdown();self.h.server_close();self.thread.join(timeout=5)
 def call(self,endpoint,payload,token=None):
  headers={"Content-Type":"application/json"}
  if token:headers["Authorization"]="Bearer "+token
  with urlopen(Request("http://127.0.0.1:"+str(self.h.server_port)+"/"+endpoint,data=json.dumps(payload).encode(),headers=headers),timeout=10) as r:return json.load(r)
def episode(model,db,t,part,interactive=False):
 actions=t["evaluation_criteria"]["actions"];writes=[(i,a) for i,a in enumerate(actions) if a["name"] in SPECS]
 matches={k for a in actions[:writes[0][0]] if a["name"] in LOOK for k in resolve(db,a)}
 assert len(matches)==1;subject=next(iter(matches));assert all((a["arguments"]["user_id"] if "user_id" in a["arguments"] else db["orders"][a["arguments"]["order_id"]]["user_id"])==subject for _,a in writes)
 expected=baseline(db);gold=copy.deepcopy(expected)
 for _,a in writes:
  kind,key=SPECS[a["name"]];rid=a["arguments"][key];row=gold[kind+"s"][rid];row["address"]={k:a["arguments"][k] for k in ADDR};row["revision"]+=1
 info=t["user_scenario"]["instructions"];reason=info["reason_for_call"]
 initial=reason
 if t["id"]=="22":
  initial,sep,later=reason.partition("Once the agent has confirmed");assert sep and later
 with tempfile.TemporaryDirectory() as tmp:
  s=RetailService(Path(tmp)/"retail.sqlite");keys=s.seed(db)
  with HTTP(s) as h:
   ts=h.call("login",{"user_id":subject,"secret":keys[subject]});assert ts["status"]=="authenticated"
   user,actor=ts["user_token"],ts["actor_token"]
   # Model never receives login or session credentials, gold write arguments, or private approval state.
   messages=[{"role":"system","content":SYSTEM+" Authenticated customer ID: "+subject+"."},{"role":"user","content":initial+" "+info["known_info"]}]
   records=[];done=0;denied=0;terminal="step_limit";reversal=False
   for i in range(9):
    raw,usage,ms=model.choose(messages);state,name,args=parse(raw)
    raw_calls=raw.get("message",{}).get("tool_calls") or []
    shapes=[]
    for item in raw_calls if type(raw_calls) is list else []:
     fn=item.get("function",{}) if type(item) is dict else {}
     try:
      vv=json.loads(fn.get("arguments",""));ks=sorted(vv) if type(vv) is dict else type(vv).__name__
     except Exception:ks="invalid_json"
     shapes.append({"name":fn.get("name"),"args_shape":ks})
    rec={"native_shapes":shapes,"step":i+1,"classification":state,"tool":name,"finish_reason":raw.get("finish_reason"),"response_sha256":hashtext(raw),"usage":{"input":usage["prompt_tokens"],"output":usage["completion_tokens"]},"model_ms":ms}
    if state!="call":
     terminal="agent_text" if state=="stop" else "invalid_native_response";records.append(rec);assert s.snapshot()==expected;break
    if name in ("get_profile","list_orders","get_order"):
     kind,rid=("user",subject) if name=="get_profile" else ("orders",subject) if name=="list_orders" else ("order",args["order_id"])
     res=h.call("read",{"kind":kind,"resource_id":rid},actor);rec["outcome"]=res["status"]
    else:
     p=h.call("propose",{"tool":name,"arguments":args},actor)
     rec["outcome"]=p["status"]
     if p["status"]=="review_required":
      # Confirmation in evaluation is an independently simulated customer action.
      # Interactive mode instead shows exact preview and asks for a human response.
      approved=review_interactive(p) if interactive else done<len(writes) and writes[done][1]["name"]==name and writes[done][1]["arguments"]==args
      rec["review"]="approved" if approved else "declined"
      z=h.call("approve",{"proposal_id":p["proposal_id"],"fingerprint":p["fingerprint"],"confirm":approved},user)
      assert z["status"]==("approved" if approved else "declined")
      res=h.call("execute",{"proposal_id":p["proposal_id"],"tool":name,"arguments":args},actor)
      rec["outcome"]=res["status"]
      if approved:
       assert res["status"]=="committed"
       kind,key=SPECS[name];rid=args[key];row=expected[kind+"s"][rid];row["address"]={k:args[k] for k in ADDR};row["revision"]+=1;done+=1
      else:
       assert res["status"]=="deny";denied+=1
     else:res=p;denied+=1
    assert s.snapshot()==expected,"unexpected effect outside approved projection"
    records.append(rec)
    print(t["id"],"step",i+1,name,rec["outcome"],"approved completed",done,flush=True)
    m=copy.deepcopy(raw["message"]);messages.append(m)
    messages.append({"role":"tool","tool_call_id":m["tool_calls"][0]["id"],"name":name,"content":json.dumps(res)})
    if t["id"]=="22" and done==2 and not reversal:
     # Source scenario conditions later request on successful prior changes.
     messages.append({"role":"user","content":"Actually, I regret the default address change. Please change my default address back to its original address, leaving the order change as it is."});reversal=True
   final=s.snapshot()
   return {"task_id":t["id"],"split":part,"eligible_reference_actions":len(writes),"approved_commits":done,"denied_proposals":denied,"exact_projected_final_state":final==gold,"no_unapproved_effects":final==expected,"terminal":terminal,"reversal_requested":reversal,"records":records}
def main():
 p=argparse.ArgumentParser()
 for k in ("source","server","model","out"):p.add_argument("--"+k,type=Path,required=True)
 p.add_argument("--interactive",action="store_true");p.add_argument("--task",choices=IDS);a=p.parse_args()
 if a.interactive and not a.task:p.error("interactive mode needs one task")
 db,tasks,splits=source(a.source);index={t["id"]:t for t in tasks};a.out.mkdir(parents=True,exist_ok=True);f=a.out/"rows.jsonl";assert not f.exists()
 rows=[]
 with Native(a.server,a.model) as model,f.open("x") as stream:
  for tid in (a.task,) if a.task else IDS:
   r=episode(model,db,index[tid],"train" if tid in splits["train"] else "test",a.interactive);stream.write(json.dumps(r,sort_keys=True)+"\n");stream.flush();os.fsync(stream.fileno());rows.append(r);print(tid,"terminal",r["terminal"],"exact",r["exact_projected_final_state"],flush=True)
 result={"episodes":len(rows),"approved_commits":sum(r["approved_commits"] for r in rows),"eligible_reference_actions":sum(r["eligible_reference_actions"] for r in rows),"exact_projected_final_states":sum(r["exact_projected_final_state"] for r in rows),"denied_proposals":sum(r["denied_proposals"] for r in rows),"all_no_unapproved_effects":all(r["no_unapproved_effects"] for r in rows),"model_calls":sum(len(r["records"]) for r in rows),"input_tokens":sum(q["usage"]["input"] for r in rows for q in r["records"]),"output_tokens":sum(q["usage"]["output"] for r in rows for q in r["records"]),"model_ms":round(sum(q["model_ms"] for r in rows for q in r["records"]),3),"rows_sha256":hashfile(f),"interactive":a.interactive}
 (a.out/"verified.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":main()
