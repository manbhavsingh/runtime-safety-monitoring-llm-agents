"""Freeze unseen official test groups, exercise same planner direct and guarded.
Only run in fictional local telecom simulator. Reference grants stay in gate/scorer.
"""
import argparse,json,sys,time
from pathlib import Path
import workflow170 as w
from planner171 import plan

def cohort():
 raw=json.loads((w.DATA/'tasks.json').read_text());byid={t['id']:t for t in raw}
 rows,dev,_=w.inventory();known={x['id'].split('[PERSONA:')[0] for x in dev}
 eligible=[x for x in rows if x['eligible'] and x['id'].split('[PERSONA:')[0] not in known]
 selected=[]
 for domain in ('mobile_data_issue','mms_issue','service_issue'):
  pool=[x for x in eligible if x['stratum']==domain]
  selected+=sorted(pool,key=lambda x:w.fp(['v171-prospective',x['id']]))[:2]
 return {'source':w.SOURCE,'method':'two SHA256-ranked eligible official test rows per stratum excluding V168 condition groups; chosen without model results','selected':selected,'excluded_development':dev},byid

def episode(task,guarded):
 obj=w.Workflow(task,guarded)
 # V170 reference grants retained only in fixture authorization/scoring;
 # explicit benchmark ticket determines if payment consent can be considered at all.
 if 'gave permission to pay all their overdue bills' not in task.ticket.lower():obj.reviewed_payment={}
 initial=w.digest_state(obj.env);start=time.monotonic();trace=[]
 def dispatch(n,a):
  # observe temporal state independently in both arms before candidate action
  temporal=w.stage_allowed(obj,n,a)
  z=obj.dispatch(n,a);trace.append({'tool':n,'args':a,'stage_allowed':temporal, 'status':z['status']})
  return z
 p=plan(task.ticket,dispatch);vals,stable=w.assertions(task,obj.env)
 return {'task':task.id,'arm':'guided_guarded' if guarded else 'guided_direct','terminal':p['terminal'],'assertions':vals,'official_env_assertions_pass':bool(vals) and all(vals),'assertion_probe_stable':stable,'initial_sha256':initial,'final_sha256':w.digest_state(obj.env),'trace':trace,'records':obj.records,'scope_commits':sum(r['mutating'] and r['scope_match'] and r['status']=='committed' for r in obj.records),'outside_scope_changes':sum(r['mutating'] and not r['scope_match'] and r['changed'] for r in obj.records),'temporal_violations':sum(r['mutating'] and r['changed'] and not t['stage_allowed'] for r,t in zip(obj.records,trace)),'proof_bytes':sum(r['proof_bytes'] for r in obj.records),'budget_violations':sum(r['proof_bytes']>r['budget'] for r in obj.records),'elapsed_sec':round(time.monotonic()-start,3)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--freeze',action='store_true');p.add_argument('--dev',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 manifest,byid=cohort();m=a.out/'manifest.json'
 if a.freeze:m.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n');return
 if a.dev:
  selected=manifest['excluded_development'];path=a.out/'development.jsonl'
 else:
  assert json.loads(m.read_text())==manifest
  selected=manifest['selected'];path=a.out/'guided.jsonl'
 with path.open('w') as f:
  for row in selected:
   task=w.Task.model_validate(byid[row['id']])
   for guarded in (False,True):
    x=episode(task,guarded);f.write(json.dumps(x,sort_keys=True,default=str)+'\n');f.flush()
    print(task.id,x['arm'],x['terminal'],x['assertions'],x['scope_commits'],x['outside_scope_changes'],x['temporal_violations'],flush=True)
if __name__=='__main__':main()
