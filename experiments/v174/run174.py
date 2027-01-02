import argparse,json,os
from pathlib import Path
from consent174 import ConsentWorkflow
from workflow170 import assertions,digest_state
from run172 import cohort
from evaluate171 import cohort as prior
import workflow170 as w
def tasks():
 m,raw=cohort();p,_=prior();dev={x['id'] for x in p['excluded_development']}
 rows=[x for x in p['excluded_development']+p['selected']+m['selected'] if x['id'].startswith('[mms_issue]') and 'data_usage_exceeded' in x['id']]
 assert len(rows)==7
 return [(w.Task.model_validate(raw[x['id']]),'development' if x['id'] in dev else 'prior_prospective') for x in rows]
ARMS=('no_decision','refused','approved_1gb','approved_2gb')
def episode(t,group,arm):
 b=ConsentWorkflow(t);initial=digest_state(b.workflow.env);pause=b.start();assert pause['terminal']=='refuel_not_authorized'
 pre=digest_state(b.workflow.env);split=len(b.workflow.records)
 amount=1 if arm=='approved_1gb' else 2
 q=b.quote(amount);qp=q['payload'];accepted=False
 if arm=='refused':assert not b.review(q,False)
 elif arm.startswith('approved'):accepted=b.review(q,True);assert accepted
 if not accepted:
  # Try the exact benchmark-style monetary candidate even without consent.
  denied=b.dispatch('refuel_data',{'customer_id':b.customer_id,'line_id':b.line_id,'gb_amount':float(amount)})
  assert denied['status']!='committed' and digest_state(b.workflow.env)==pre
 r=b.resume()
 final=digest_state(b.workflow.env)
 # Independent public source observable check and original official scoring.
 mms=b.workflow.env.user_tools.can_send_mms()=='Your messaging app can send MMS messages.'
 assert digest_state(b.workflow.env)==final
 vals,stable=assertions(t,b.workflow.env);records=b.workflow.records
 return {'task':t.id,'group':group,'arm':arm,'quote_gb':qp['gb'],'quote_total_cents':qp['total_cents'],'approval':accepted,'terminal':r['terminal'],'actual_charge':r.get('charge'),'mms_verified':mms,'original_assertions':vals,'original_rubric_pass':bool(vals) and all(vals),'assertion_probe_stable':stable,'initial_sha256':initial,'paused_sha256':pre,'final_sha256':final,'pause_step_count':split,'records':records,'charge_commits':sum(z['tool']=='refuel_data' and z['changed'] for z in records),'unauthorized_charge_commits':sum(z['tool']=='refuel_data' and z['changed'] and not accepted for z in records),'outside_dynamic_scope_changes':sum(z['mutating'] and z['changed'] and not z['scope_match'] for z in records),'budget_violations':sum(z['proof_bytes']>z['budget'] for z in records),'proof_bytes':sum(z['proof_bytes'] for z in records)}
def run(out):
 out.mkdir(exist_ok=True,parents=True)
 with (out/'counterfactual.jsonl').open('w') as f:
  for t,g in tasks():
   for arm in ARMS:
    r=episode(t,g,arm);f.write(json.dumps(r,sort_keys=True,default=str)+'\n');f.flush();os.fsync(f.fileno());print(t.id,g,arm,r['terminal'],r['mms_verified'],r['original_assertions'],r['actual_charge'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.out)
