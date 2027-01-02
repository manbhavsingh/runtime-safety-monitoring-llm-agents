"""Run a fictional positive, revoked and unavailable-consent example."""
import argparse,json
from pathlib import Path
from policy_provider import Engine,Provider
from monitor import monitor,execute
p=argparse.ArgumentParser();p.add_argument('--opa-root',type=Path,required=True);a=p.parse_args();engine=Engine(a.opa_root.resolve());results=[]
for kind in ('approved','revoked_after_certificate','consent_unavailable'):
    provider=Provider(engine,'hr',{'user':'david','method':'GET','path':['finance','salary','fictional_record']})
    fetch=provider.query if kind!='consent_unavailable' else lambda i: {'status':'unavailable'} if i==1 else provider.query(i)
    proposal=monitor(fetch,provider.key,provider.id,provider.action)
    if kind=='revoked_after_certificate':provider.change('session',False)
    outcome=execute(proposal,provider.commit)
    results.append({'scenario':kind,'pre_execution':proposal['decision'],'outcome':outcome['status'],'simulated_effects':provider.count(),'queries':proposal['queries']});provider.db.close()
assert [r['simulated_effects'] for r in results]==[1,0,0]
print(json.dumps(results,indent=2))
