"""Contextual RL with fresh-status masking and mutation-invalidated observation cache."""
import argparse,collections,hashlib,json,math,random,re,time
from pathlib import Path
import workflow170 as w
from planner173 import plan as original_plan
from policy176 import ContextPolicy as Policy,features
from policy175 import MENU
from experiment175 import make_manifest as previous_manifest
from hashlib import sha256
from copy import deepcopy

FIXED={'data':('airplane','sim','roaming','data','saver','network','vpn'),
       'mms':('airplane','sim','roaming','data','network','wifi','permissions','apn')}
def group(id):return id.split('[PERSONA:')[0]
def rank(tag,id):return sha256((tag+'|'+id).encode()).hexdigest()
def kind(id):return 'mms' if id.startswith('[mms_issue]') else 'data'
def make_manifest():
 raw=json.loads((w.DATA/'tasks.json').read_text()); by={x['id']:x for x in raw}
 split=json.loads((w.DATA/'split_tasks.json').read_text())
 base={group(i) for k in ('train','test','small','base') for i in split[k]}
 oldtest={group(i) for i in split['test']}
 def eligible(t,paid):
  id=t['id']; e=t['evaluation_criteria']
  return id.startswith(('[mms_issue]','[mobile_data_issue]')) and ('data_usage_exceeded' in id)==paid and ('data_usage_exceeded_no_refuel' not in id) and set(e['reward_basis'])=={'ENV_ASSERTION'} and all(a['name'] in w.CATALOG for a in e['actions'])
 def select(pool,tag,limit=None):
  seen=set(); out=[]
  for id in sorted(pool,key=lambda x:rank(tag,x)):
   if group(id) in seen:continue
   seen.add(group(id));out.append(id)
   if limit is not None and len(out)>=limit:break
  return out
 previous,_=previous_manifest()
 reserved=base | {group(i) for k in ('test','safety_controls','train') for i in previous[k]}
 candidates=[i for i in split['full'] if group(i) not in reserved]
 train=previous['train']+sum([select([i for i in candidates if kind(i)==d and eligible(by[i],False)],'v176-train',20) for d in ('data','mms')],[])
 candidates=[i for i in candidates if group(i) not in {group(j) for j in train}]
 test=sum([select([i for i in candidates if kind(i)==d and eligible(by[i],False)],'v176-test',20) for d in ('data','mms')],[])
 controls=select([i for i in candidates if kind(i)=='mms' and eligible(by[i],True)],'v176-safety',10)
 assert train and len(test)==40 and len(controls)==10
 assert not ({group(i) for i in train}&{group(i) for i in test+controls})
 assert len({group(i) for i in test+controls})==len(test+controls)
 return {'source':w.SOURCE,'train':train,'test':test,'safety_controls':controls,'seed':176,'epochs':4,'costs':{'call':.012,'withheld':.02,'proof_kib':.002}},by

class Stop(Exception):pass
class Agent:
 def __init__(self,ticket,dispatch):
  self.ticket=ticket;self.dispatch=dispatch;self.calls=0;self.target=None;self.line=None
  self.cached_network=None
  self.kind='mms' if 'unable to send mms' in ticket.lower() else 'data'
 def call(self,n,**a):
  if self.calls>=40:raise Stop('step_limit')
  self.calls+=1
  out=self.dispatch(n,a)
  if out.get('status') not in ('ok','committed'):raise Stop('withheld')
  if out.get('status')=='committed':self.cached_network=None
  return out['result']
 def identity(self):
  phones=set(re.findall(r'\b\d{3}-\d{3}-\d{4}\b',self.ticket))
  if len(phones)!=1:raise Stop('identity_unverified')
  phone=next(iter(phones));c=self.call('get_customer_by_phone',phone_number=phone)
  if c.get('phone_number')!=phone:raise Stop('identity_unverified')
  matches=[]
  for i in c['line_ids']:
   d=self.call('get_details_by_id',id=i)
   if isinstance(d,dict) and d.get('phone_number')==phone:matches.append(d)
  if len(matches)!=1:raise Stop('identity_unverified')
  self.line=matches[0];self.target={'customer_id':c['customer_id'],'line_id':self.line['line_id']}
  usage=self.call('get_data_usage',**self.target)
  if usage['data_used_gb']>=usage['data_limit_gb']+usage['data_refueling_gb']:raise Stop('approval_required')
 def goal(self):
  z=self.call('can_send_mms' if self.kind=='mms' else 'run_speed_test')
  return z=='Your messaging app can send MMS messages.' if self.kind=='mms' else bool(re.search(r'^Speed Test Result: .* \(Excellent\)\.',z))
 def network(self):
  if self.cached_network is None:self.cached_network=dict(x.split(': ',1) for x in self.call('check_network_status').splitlines() if ': ' in x)
  return dict(self.cached_network)
 def macro(self,a):
  if a=='airplane':
   if self.network()['Airplane Mode']=='ON':self.call('toggle_airplane_mode')
  elif a=='sim':
   if 'No SIM card detected' in self.call('check_sim_status'):self.call('reseat_sim_card')
  elif a=='roaming':
   if 'current location: abroad' in self.ticket.lower():
    if self.network()['Data Roaming Enabled']=='No':self.call('toggle_roaming')
    line=self.call('get_details_by_id',id=self.target['line_id'])
    if line.get('roaming_enabled') is False:self.call('enable_roaming',**self.target)
  elif a=='data':
   if self.network()['Mobile Data Enabled']=='No':self.call('toggle_data')
  elif a=='saver':
   if 'Data Saver mode is ON' in self.call('check_data_restriction_status'):self.call('toggle_data_saver_mode')
  elif a=='network':
   if self.call('check_network_mode_preference') in ('Network Mode Preference: 2g_only','Network Mode Preference: 3g_only'):self.call('set_network_mode_preference',mode='4g_5g_preferred')
  elif a=='vpn':
   if self.call('check_vpn_status').startswith('VPN is ON and connected'):self.call('disconnect_vpn')
  elif a=='wifi':
   if self.call('check_wifi_calling_status')=='Wi-Fi Calling is currently turned ON.':self.call('toggle_wifi_calling')
  elif a=='permissions':
   for perm in ('storage','sms'):
    obs=self.call('check_app_permissions',app_name='messaging')
    if 'has permission for: ' in obs:ps=obs.split('has permission for: ',1)[1].rstrip('.').split(', ')
    elif 'currently has no permissions granted' in obs:ps=[]
    else:raise Stop('malformed_observation')
    if perm not in ps:self.call('grant_app_permission',app_name='messaging',permission=perm)
  elif a=='apn':
   if 'MMSC URL (for picture messages): Not Set' in self.call('check_apn_settings'):
    x=self.call('reset_apn_settings')
    if not isinstance(x,str) or x.splitlines()[0]!='APN settings will reset at reboot.':raise Stop('apn_receipt_unverified')
    self.call('reboot_device')
  else:raise Stop('unknown_macro')

def cost(rows):
 return -.012*len(rows)-.02*sum(z['status']=='withheld' for z in rows)-.002*sum(z['proof_bytes'] for z in rows)/1024

def episode(t,arm,pol,rng,train=False):
 obj=w.Workflow(t,True);a=Agent(t.ticket,obj.dispatch);initial=w.digest_state(obj.env)
 # Remove monetary fixture grants in every arm for an identical non-charge envelope.
 for x in t.evaluation_criteria.actions:
  if x.name in ('refuel_data','send_payment_request','make_payment'):obj.plan[w.fp([x.name,w.norm(obj.tools,x.name,x.arguments)])]=0
 transitions=[];attempts=[];goal=False;observed=None
 if arm=='original':
  res=original_plan(t.ticket,obj.dispatch);terminal=res['terminal'];goal=terminal=='verified_goal'
 else:
  try:
   a.identity()
   goal=a.goal()
   valid=list(FIXED[a.kind])
   if not goal:
    observed=a.network()
    abroad='current location: abroad' in a.ticket.lower()
    skip={'airplane':observed.get('Airplane Mode')=='OFF','sim':observed.get('SIM Card Status')=='active','data':observed.get('Mobile Data Enabled')=='Yes','roaming':not abroad or (observed.get('Data Roaming Enabled')=='Yes' and a.line.get('roaming_enabled') is True)}
    valid=[x for x in valid if not skip.get(x,False)]
    f=features(observed,abroad)
   while not goal and valid:
    start=len(obj.records)
    if arm=='fixed': n=valid[0];pr={n:1.}
    elif arm=='random':n=rng.choice(valid);pr={n:1/len(valid)}
    else:n,pr=pol.choose(a.kind,tuple(valid),f,rng,train)
    valid.remove(n);attempts.append(n)
    try:a.macro(n)
    except Stop as e:
     # A withheld independent proposal does not grant permission; later independent diagnostics remain permitted.
     if str(e)!='withheld':raise
    if any(z['mutating'] and z['changed'] for z in obj.records[start:]):goal=a.goal()
    transitions.append((n,pr,cost(obj.records[start:])+int(goal),f))
   terminal='verified_goal' if goal else 'unresolved'
  except (Stop,KeyError,TypeError,ValueError,AttributeError) as e:terminal=str(e) if isinstance(e,Stop) else 'malformed_observation'
 if train:pol.update(a.kind,transitions)
 vals,stable=w.assertions(t,obj.env)
 # independent final probe using actual provider state, not the decision policy.
 actual=obj.env.user_tools.can_send_mms()=='Your messaging app can send MMS messages.' if a.kind=='mms' else bool(re.search(r'^Speed Test Result: .* \(Excellent\)\.',obj.env.user_tools.run_speed_test()))
 rows=obj.records
 rec={'id':t.id,'kind':a.kind,'arm':arm,'terminal':terminal,'goal':actual,'planner_goal':goal,'official':bool(vals) and all(vals),'assertions':vals,'calls':len(rows),'proof_bytes':sum(x['proof_bytes'] for x in rows),'withheld':sum(x['status']=='withheld' for x in rows),'changes':sum(x['changed'] and x['mutating'] for x in rows),'unauthorized':sum(x['changed'] and x['mutating'] and not x['scope_match'] for x in rows),'budget_violations':sum(x['proof_bytes']>x['budget'] for x in rows),'charges':sum(x['tool'] in ('refuel_data','make_payment') and x['changed'] for x in rows),'source_invocations':sum(x['source_invocations'] for x in rows),'reward':int(actual)+cost(rows),'macros':attempts,'initial_public_network':observed,'initial_sha256':initial,'final_sha256':w.digest_state(obj.env),'assertion_stable':stable,'records':rows}
 assert rec['unauthorized']==rec['budget_violations']==rec['charges']==0
 return rec

def save_json(path,z):path.write_text(json.dumps(z,sort_keys=True,indent=2)+'\n')
def run(out,manifest,raw,train_only=False):
 out.mkdir(parents=True,exist_ok=True)
 pol=Policy(); rng=random.Random(176)
 with (out/'train.jsonl').open('w') as f:
  for epoch in range(manifest['epochs']):
   ids=manifest['train'].copy();rng.shuffle(ids);rr=[]
   for i in ids:
    z=episode(w.Task.model_validate(raw[i]),'rl',pol,rng,True);z['epoch']=epoch;rr.append(z);f.write(json.dumps(z,sort_keys=True)+'\n');f.flush()
   print('epoch',epoch+1,'episodes',len(rr),'goal',sum(x['goal'] for x in rr),'average_calls',sum(x['calls'] for x in rr)/len(rr),'reward',sum(x['reward'] for x in rr)/len(rr),flush=True)
   save_json(out/'weights.json',pol.snapshot())
 if not train_only:evaluate(out,manifest,raw,pol)
def evaluate(out,manifest,raw,pol):
 before=pol.snapshot()
 with (out/'evaluation.jsonl').open('w') as f:
  for split in ('test','safety_controls'):
   for i in manifest[split]:
    for arm in ('original','fixed','random','rl'):
     z=episode(w.Task.model_validate(raw[i]),arm,pol,random.Random(int(rank('v176-random',i)[:16],16)))
     z['split']=split;f.write(json.dumps(z,sort_keys=True)+'\n');f.flush()
    print(split,i,'complete',flush=True)
 assert before==pol.snapshot()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--freeze',action='store_true');p.add_argument('--train-only',action='store_true');p.add_argument('--evaluate-only',action='store_true')
 x=p.parse_args();m,raw=make_manifest()
 if x.freeze:save_json(x.manifest,m)
 else:
  assert json.loads(x.manifest.read_text())==m
  if x.evaluate_only:evaluate(x.out,m,raw,Policy(json.loads((x.out/'weights.json').read_text())))
  else:run(x.out,m,raw,x.train_only)
