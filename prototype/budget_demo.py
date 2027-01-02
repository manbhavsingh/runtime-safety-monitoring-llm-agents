"""Minimum signed-evidence demo: all effects are fictional local SQLite records."""
import argparse,json
from pathlib import Path
from policy_provider import Engine
from budgeted import fixture,BudgetMonitor
p=argparse.ArgumentParser();p.add_argument('--opa-root',type=Path,required=True);a=p.parse_args();engine=Engine(a.opa_root.resolve());rows=[]
for label,missing,budget in [('approved',(),1800),('budget_insufficient',(),350),('missing_consent',(1,),1800),('revoked_after_proof',(),1800)]:
 with fixture(engine,'hr',{'user':'david','method':'GET','path':['finance','salary','fictional_record']},missing=missing) as (provider,base):
  m=BudgetMonitor(base,provider.key,provider.id,provider.action);proof=m.acquire(budget)
  if label=='revoked_after_proof':provider.change('session',False)
  outcome=m.commit(proof);rows.append({'scenario':label,'budget_bytes':budget,'received_evidence_bytes':proof['bytes'],'decision':proof['decision'],'outcome':outcome['status'],'actual_simulated_effects':provider.count()})
assert [x['actual_simulated_effects'] for x in rows]==[1,0,0,0];assert all(x['received_evidence_bytes']<=x['budget_bytes'] for x in rows)
print(json.dumps(rows,indent=2))
