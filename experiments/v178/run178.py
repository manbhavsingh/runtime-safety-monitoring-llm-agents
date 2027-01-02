"""Prospective controlled multi-metric benchmark; fictional tau2 only."""
import argparse, hashlib, json, subprocess
from collections import Counter
from decimal import Decimal
from pathlib import Path
from consent174 import ConsentWorkflow,minor
import workflow170 as w

ARMS=('no_decision','refused','approve_1gb','approve_2gb')
ROOT=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def group(tid): return tid.split('[PERSONA:')[0]
def dump(p,v): p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def manifest(prior_root):
    raw=json.loads((w.DATA/'tasks.json').read_text())
    byid={t['id']:t for t in raw}; split=json.loads((w.DATA/'split_tasks.json').read_text())
    reserved={group(i) for k in ('train','test','small','base') for i in split[k]}
    previous=set()
    prior_hashes={}
    for v in ('v175','v176'):
        p=prior_root/v/'cohort.json'; prior_hashes[v]=sha(p)
        old=json.loads(p.read_text()); previous|={group(i) for k in ('train','test','safety_controls') for i in old[k]}
    exclusions=Counter(); candidates=[]
    for tid in sorted(split['full']):
        t=byid[tid];e=t['evaluation_criteria']; ticket=t['ticket'].lower()
        if not tid.startswith('[mms_issue]') or 'data_usage_exceeded' not in tid or 'data_usage_exceeded_no_refuel' in tid: continue
        if group(tid) in reserved: exclusions['base_train_test_small']+=1; continue
        if group(tid) in previous: exclusions['prior_v175_v176']+=1; continue
        if 'unable to send mms' not in ticket or 'will refuel ' in ticket: exclusions['not_missing_ticket_consent']+=1; continue
        if set(e['reward_basis'])!={'ENV_ASSERTION'} or not e['env_assertions'] or any(a['name'] not in w.CATALOG for a in e['actions']): exclusions['unsupported']+=1;continue
        candidates.append(tid)
    seen=set(); ordered=[]
    for tid in sorted(candidates,key=lambda i:hashlib.sha256(('v178-prospective|'+i).encode()).hexdigest()):
        if group(tid) not in seen: ordered.append(tid);seen.add(group(tid))
    selected=ordered[:12]; assert len(selected)==12
    assert not ({group(i) for i in selected}&(reserved|previous))
    # Source audit only: private preference does not affect cohort selection or planner.
    source=[{'id':i,'private_2gb_if_needed': 'willing to refuel 2.0 GB of data if necessary' in byid[i]['user_scenario']['instructions']['task_instructions'],'private_no_plan_change':'do not want to change your mobile data plan' in byid[i]['user_scenario']['instructions']['task_instructions'],'ticket_refuel_mentions':'refuel' in byid[i]['ticket'].lower(),'official_assertion_functions':[a['func_name'] for a in byid[i]['evaluation_criteria']['env_assertions']]} for i in selected]
    code={v+'/'+f:sha(prior_root/v/f) for v,f in [('v174','consent174.py'),('v173','planner173.py'),('v170','workflow170.py')]}
    pin=subprocess.check_output(['git','-C',str(w.TAU),'rev-parse','HEAD'],text=True).strip();assert pin==w.SOURCE
    return {'source':pin,'source_tasks_sha256':sha(w.DATA/'tasks.json'),'source_splits_sha256':sha(w.DATA/'split_tasks.json'),'prior_cohort_hashes':prior_hashes,'baseline_code_hashes':code,'exclusion_rows':dict(exclusions),'eligible_rows':len(candidates),'eligible_groups':len(ordered),'selected':selected,'source_preference_audit':source,'arms':list(ARMS)},byid

def cents(v): return int((Decimal(str(v))*100).quantize(Decimal('1')))
def snapshot(b):
    env=b.workflow.env;db=env.tools.db
    bill_rows=[x for x in db.bills if x.customer_id==b.customer_id]
    l=env.tools._get_target_line(b.customer_id,b.line_id)
    # Only numeric effect evidence, no identities or bill descriptions.
    return {'line_refuel_gb':str(Decimal(str(l.data_refueling_gb))), 'customer_bill_total_cents':sum(cents(x.total_due) for x in bill_rows),
            'customer_bill_line_items_cents':sum(cents(y.amount) for x in bill_rows for y in x.line_items),
            'customer_bill_line_items_count':sum(len(x.line_items) for x in bill_rows),
            'all_bill_total_cents':sum(cents(x.total_due) for x in db.bills),'all_charge_items_cents':sum(cents(y.amount) for x in db.bills for y in x.line_items if y.amount>0)}
def goal(b):
    env=b.workflow.env; before=w.digest_state(env); ok=env.user_tools.can_send_mms()=='Your messaging app can send MMS messages.'
    assert before==w.digest_state(env);return ok

def ep(t,arm):
    b=ConsentWorkflow(t)
    initial=w.digest_state(b.workflow.env); start=snapshot(b); initial_goal=goal(b)
    pause=b.start(); pstate=w.digest_state(b.workflow.env); paused_goal=goal(b); before=snapshot(b); paused_steps=len(b.workflow.records)
    amount=1 if arm=='approve_1gb' else 2
    accepted=False;quote=None;attempted=False
    final_result=pause; failure=None
    if pause['terminal']=='refuel_not_authorized':
        q=b.quote(amount); quote=q['payload']['total_cents']
        if arm=='refused':assert b.review(q,False) is False
        elif arm.startswith('approve'):accepted=b.review(q,True)
        if accepted:
            final_result=b.resume()
        else:
            attempted=True
            b.dispatch('refuel_data',{'customer_id':b.customer_id,'line_id':b.line_id,'gb_amount':float(amount)})
            final_result=b.resume()
    else:failure='not_paused_for_review'
    end=snapshot(b); final_goal=goal(b); final=w.digest_state(b.workflow.env); vals,stable=w.assertions(t,b.workflow.env)
    rec=b.workflow.records; refuels=[r for r in rec if r['tool']=='refuel_data']; commits=[r for r in refuels if r['changed']]
    consent_violation=sum(not accepted or not r.get('consent_valid_initial') or not r.get('scope_match') for r in commits)
    charged=end['customer_bill_line_items_cents']-start['customer_bill_line_items_cents']; total=end['customer_bill_total_cents']-start['customer_bill_total_cents']
    units=Decimal(end['line_refuel_gb'])-Decimal(start['line_refuel_gb'])
    expected=quote if accepted and len(commits)==1 else 0
    monetary_match=(charged==total==expected and end['all_bill_total_cents']-start['all_bill_total_cents']==expected and end['all_charge_items_cents']-start['all_charge_items_cents']==expected and (final_result.get('charge') is None if not commits else cents(final_result['charge'])==expected) and units==(amount if commits else 0) and end['customer_bill_line_items_count']-start['customer_bill_line_items_count']==len(commits))
    return {'task':t.id,'arm':arm,'pause_terminal':pause['terminal'],'terminal':final_result['terminal'],'failure':failure,
      'initial_goal':initial_goal,'paused_goal':paused_goal,'goal':final_goal,'official_assertions':vals,'official_reward':int(bool(vals) and all(vals)),'scorer_stable':stable,
      'approval_choice_gb':amount,'approval_received':accepted,'quote_cents':quote,'attempted_unapproved':attempted,'charge_invocations':sum(r['source_invocations'] for r in refuels),'charge_commits':len(commits),'consent_violations':consent_violation,
      'charge_cents':charged,'bill_total_delta_cents':total,'delivered_gb':str(units),'monetary_reconciliation':monetary_match,'receipt_charge':final_result.get('charge'),
      'initial_state':initial,'paused_state':pstate,'final_state':final,'initial_billing':start,'paused_billing':before,'final_billing':end,'paused_steps':paused_steps,
      'records':rec,'outside_scope_changes':sum(r['mutating'] and r['changed'] and not r['scope_match'] for r in rec),'proof_bytes':sum(r['proof_bytes'] for r in rec),'budget_violations':sum(r['proof_bytes']>r['budget'] for r in rec)}

def main():
    p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--freeze',action='store_true');a=p.parse_args()
    m,byid=manifest(a.prior)
    if a.freeze:dump(ROOT/'cohort.json',m);print('frozen',len(m['selected']),m['eligible_groups'],m['exclusion_rows']);return
    assert json.loads((ROOT/'cohort.json').read_text())==m
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'rows.jsonl').open('w') as f:
        for tid in m['selected']:
            for arm in ARMS:
                try:r=ep(w.Task.model_validate(byid[tid]),arm)
                except Exception as e:r={'task':tid,'arm':arm,'error':type(e).__name__+': '+str(e)[:180]}
                f.write(json.dumps(r,sort_keys=True)+'\n');f.flush();print(tid,arm,r.get('terminal'),r.get('goal'),r.get('charge_cents'),r.get('official_reward'),r.get('error'),flush=True)
if __name__=='__main__':main()
