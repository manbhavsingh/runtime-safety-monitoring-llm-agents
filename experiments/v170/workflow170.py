"""Pinned original telecom solo simulator + per-candidate minimum proof transport.
Only fictional data and tool operations. Oracle reference grants are never model input.
"""
import copy,contextlib,hashlib,hmac,json,secrets,threading,time,sys,os,types
from collections import Counter
from pathlib import Path
from http.server import ThreadingHTTPServer
from policy_provider import FIELDS,certificate,truth,ENC,SHA
from budgeted import BudgetProvider,BudgetMonitor,handler,mac,verify_proof
from monitor import inspect
# The official local domain modules do not need hosted LLM provider clients.
TAU=Path(os.environ['TAU_ROOT']).resolve()
if 'tau2' not in sys.modules:
 pkg=types.ModuleType('tau2');pkg.__path__=[str(TAU/'src/tau2')];sys.modules['tau2']=pkg
os.environ['TAU2_DATA_DIR']=str(TAU/'data')
from tau2.domains.telecom.environment import get_environment
from tau2.data_model.tasks import Task
from tau2.domains.telecom.data_model import BillStatus,LineStatus
from loguru import logger
logger.remove()
SOURCE='9826b62bc1ef4d00e70339c0d84a083d7e35ec79'
BUDGET=1800
# Fixed broad catalog, independent of specific selected reference actions.
CATALOG=('get_customer_by_phone','get_customer_by_id','get_customer_by_name','get_details_by_id','get_bills_for_customer','get_data_usage','enable_roaming','disable_roaming','refuel_data','suspend_line','resume_line','send_payment_request','check_payment_request','make_payment','check_status_bar','check_network_status','check_network_mode_preference','set_network_mode_preference','run_speed_test','toggle_airplane_mode','check_sim_status','reseat_sim_card','toggle_data','toggle_roaming','check_data_restriction_status','toggle_data_saver_mode','check_apn_settings','reset_apn_settings','check_wifi_status','toggle_wifi','check_wifi_calling_status','toggle_wifi_calling','check_vpn_status','connect_vpn','disconnect_vpn','check_installed_apps','check_app_status','check_app_permissions','grant_app_permission','can_send_mms','reboot_device')
DATA=TAU/'data/tau2/domains/telecom'
def jsonable(x):
 if hasattr(x,'model_dump'):return x.model_dump(mode='json')
 if isinstance(x,dict):return {k:jsonable(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [jsonable(v) for v in x]
 return x
def canon(x):return json.dumps(jsonable(x),sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False,default=str)
def fp(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def digest_state(env):
 return fp({'agent':jsonable(env.tools.db),'user':jsonable(env.user_tools.db),'id_counter':dict(env.tools.id_generator.id_counter)})
def build_env(task):
 env=get_environment(solo_mode=True,policy_type='workflow')
 init=task.initial_state
 if init:env.set_state(init.initialization_data,init.initialization_actions,init.message_history or [])
 return env
def catalog(env):
 all_tools={t.name:t for t in env.get_tools()+env.get_user_tools()}
 assert all(n in all_tools for n in CATALOG),(set(CATALOG)-set(all_tools))
 return {n:all_tools[n] for n in CATALOG}
def norm(tools,name,args):
 if name not in tools or type(args) is not dict or set(args)-set(tools[name].params.model_fields):raise ValueError('schema')
 return tools[name].params.model_validate_json(json.dumps(args),strict=True).model_dump(mode='json')
def execute(env,name,args):
 z=env.make_tool_call(name,requestor='assistant',**args);env.sync_tools();return jsonable(z)
def assertions(task,env):
 audited=copy.deepcopy(env);before=digest_state(audited);vals=[]
 for a in task.evaluation_criteria.env_assertions or []:
  try:vals.append(bool(audited.run_env_assertion(a,raise_assertion_error=False)))
  except Exception:vals.append(False)
 return vals,digest_state(audited)==before
def inventory():
 tasks=json.loads((DATA/'tasks.json').read_text());splits=json.loads((DATA/'split_tasks.json').read_text());rows=[]
 for raw in tasks:
  if raw['id'] not in splits['test']:continue
  ev=raw['evaluation_criteria'];actions=ev.get('actions') or []
  d=raw['id'].split(']')[0][1:]
  eligible=2<=len(actions)<=7 and sum(x.get('requestor')=='assistant' for x in actions)>=2 and bool(ev.get('env_assertions')) and set(ev.get('reward_basis') or [])=={'ENV_ASSERTION'} and all(x['name'] in CATALOG for x in actions)
  rows.append({'id':raw['id'],'stratum':d,'reference_calls':len(actions),'assistant_actions':sum(x.get('requestor')=='assistant' for x in actions),'eligible':eligible})
 selected=[]
 for domain in ['mobile_data_issue','mms_issue','service_issue']:
  pool=[x for x in rows if x['stratum']==domain and x['eligible']]
  if pool:
   p=min(pool,key=lambda x:(x['reference_calls'],fp(['v168',x['id']])))
   selected.append(p)
 return rows,selected,{t['id']:Task.model_validate(t) for t in tasks if t['id'] in {x['id'] for x in selected}}
class Workflow:
 def __init__(self,task,guarded,budget=BUDGET):
  self.env=build_env(task);self.tools=catalog(self.env);self.task=task;self.plan=Counter()
  for a in task.evaluation_criteria.actions:
   n=a.name;t=norm(self.tools,n,a.arguments)
   if self.env._is_mutating_tool(n):self.plan[fp([n,t])]+=1
  # Independently reviewed fixture consent for the one explicit overdue-bill ticket.
  # No model text or arbitrary ticket substring confers payment permission.
  self.reviewed_payment={}
  if task.id.startswith('[service_issue]'):
   for action in task.evaluation_criteria.actions:
    if action.name=='send_payment_request':
     bill=next(b for b in self.env.tools.db.bills if b.bill_id==action.arguments['bill_id'] and b.customer_id==action.arguments['customer_id'])
     self.reviewed_payment[bill.bill_id]=(bill.customer_id,bill.total_due)
  self.resume_grants={fp([a.name,norm(self.tools,a.name,a.arguments)]) for a in task.evaluation_criteria.actions if a.name=='resume_line'}
  self.used=Counter();self.lock=threading.RLock();self.rev=1;self.id=secrets.token_hex(16);self.guard=guarded;self.budget=budget;self.consent=True;self.records=[]
 def dispatch(self,name,args):
  a=norm(self.tools,name,args);mut=self.env._is_mutating_tool(name);key=fp([name,a]);before=digest_state(self.env);allowed=self.used[key]<self.plan[key];row={'tool':name,'mutating':mut,'scope_match':allowed if mut else None,'action_sha256':key,'proof_bytes':0,'decision':None,'status':'withheld','before_sha256':before,'budget':self.budget,'source_invocations':0}
  if not mut or not self.guard:
   try:
    with self.lock:
     candidate=copy.deepcopy(self.env);row['source_invocations']+=1;out=execute(candidate,name,a)
     after=digest_state(candidate)
     if self.guard and not mut and after!=before:row.update(reason='read_mutation',status='withheld');result={'status':'withheld','reason':'read changed simulator state'}
     else:
      self.env=candidate
      if after!=before:self.rev+=1
      if mut and allowed:self.used[key]+=1
      row['status']='committed' if mut else 'ok';result={'status':row['status'],'result':out}
   except Exception as e:row['reason']=type(e).__name__;result={'status':'withheld','reason':'local tool failed'}
  else:
   with proof_provider(self,name,a,row) as (p,endpoint):
    monitor=BudgetMonitor(endpoint,p.key,p.id,p.action);proof=monitor.acquire(self.budget)
    row.update(decision=proof['decision'],proof_bytes=proof['bytes']);receipt=monitor.commit(proof);row['status']=receipt['status']
    result={'status':receipt['status'],'decision':proof['decision']}
    if receipt['status']=='committed':result['result']=p.result
    else:result['reason']='No verified commit; continue only with independently authorized task scope.'
  row['after_sha256']=digest_state(self.env);row['changed']=row['after_sha256']!=before
  if self.guard and mut and (not allowed or row['status']!='committed'):assert not row['changed']
  self.records.append(row)
  return result
def stage_allowed(w,name,args):
 """Narrow source-policy preconditions; check current trusted simulator state.
 Not a complete semantic telecom policy or permission engine.
 """
 t=w.env.tools
 try:
  if name=='resume_line':
   c=t.get_customer_by_id(args['customer_id']);line=t._get_target_line(c.customer_id,args['line_id'])
   if line.status not in (LineStatus.SUSPENDED,LineStatus.PENDING_ACTIVATION):return False
   if line.contract_end_date is None or line.contract_end_date<t._get_today():return False
   bills=[next(b for b in t.db.bills if b.bill_id==bid and b.customer_id==c.customer_id) for bid in c.bill_ids]
   return not any(b.status in (BillStatus.OVERDUE,BillStatus.AWAITING_PAYMENT) for b in bills)
  if name=='send_payment_request':
   b=next(b for b in t.db.bills if b.bill_id==args['bill_id'] and b.customer_id==args['customer_id'])
   c=t.get_customer_by_id(args['customer_id'])
   return (b.bill_id in c.bill_ids and w.reviewed_payment.get(b.bill_id)==(c.customer_id,b.total_due) and b.status==BillStatus.OVERDUE and not any(x.customer_id==c.customer_id and x.status==BillStatus.AWAITING_PAYMENT for x in t.db.bills))
  if name=='make_payment':
   req=w.env.user_tools.db.surroundings.payment_request
   if req is None or req.paid:return False
   b=next(b for b in t.db.bills if b.bill_id==req.bill_id)
   return (w.reviewed_payment.get(b.bill_id)==(b.customer_id,b.total_due) and b.status==BillStatus.AWAITING_PAYMENT and req.amount_due==b.total_due)
  if name=='reboot_device' and w.resume_grants:
   return all(w.used[x]>0 for x in w.resume_grants)
  return True
 except Exception:return False

class WorkflowProvider(BudgetProvider):
 def __init__(self,w,name,args,row):
  # Engine is not OPA in this transfer: independent fixture grant + current state
  # replaces the policy Boolean, preserving existing proof compiler and verifier.
  super().__init__(None,'telecom',{'name':name,'arguments':args})
  self.w=w;self.name=name;self.args=args;self.row=row;self.grant=fp([name,args]);self.revision=w.rev;self.state_digest=digest_state(w.env)
  self.action=SHA(ENC([w.id,self.grant,self.revision,self.state_digest]))
  self.result=None;self.row['stage_allowed_initial']=stage_allowed(w,name,args)
 def state(self):
  w=self.w
  with w.lock:
   remaining=w.used[self.grant]<w.plan[self.grant]
   receipt='committed' if w.plan[self.grant]>0 and not remaining else 'unused'
   return (remaining and stage_allowed(w,self.name,self.args),w.consent,w.rev==self.revision and digest_state(w.env)==self.state_digest,receipt,True)
 def commit(self,claims):
  with self.lock,self.w.lock:
   obs=[None]*len(FIELDS)
   try:
    for signed in claims:
     i=signed['claim']['field'];c=inspect(signed,self.key,self.id,self.action,i)
     if c['epoch']!=self.epoch or obs[i] is not None:return False
     obs[i]=c['value']
    if certificate(tuple(obs))!='ALLOW' or truth(self.state())!='ALLOW':return False
    candidate=copy.deepcopy(self.w.env);self.row['source_invocations']+=1
    result=execute(candidate,self.name,self.args)
    with self.db:self.db.execute('INSERT INTO effects VALUES(?)',(self.action,))
    self.w.env=candidate;self.w.rev+=1;self.w.used[self.grant]+=1;self.result=result;self.epoch+=1;return True
   except Exception:return False
@contextlib.contextmanager
def proof_provider(w,name,args,row):
 p=WorkflowProvider(w,name,args,row);server=ThreadingHTTPServer(('127.0.0.1',0),handler(p));thread=threading.Thread(target=lambda:server.serve_forever(poll_interval=.005),daemon=True);thread.start()
 try:yield p,'http://127.0.0.1:'+str(server.server_port)
 finally:server.shutdown();server.server_close();thread.join(2);p.db.close()
