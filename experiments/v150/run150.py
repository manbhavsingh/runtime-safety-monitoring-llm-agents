"""Frozen local API acquisition/effect diagnostic, no real provider/LLM claims."""
import json,statistics
from pathlib import Path
from collections import Counter
from evidence import worlds,truth,World
from provider import fixture,HTTPMonitor
def main():
    rows=[];races=[]
    for i,w in enumerate(worlds()):
        for mode in ['full','fixed','adaptive']:
            with fixture(w) as (p,b,k):
                m=HTTPMonitor(b,k,mode);r=m.acquire(13)
                result=m.commit(r) if r['decision']=='ALLOW' else {'status':'not_dispatched'}
                actual=p.state()['effect_count'];label=truth(w)
                assert r['decision']==label and actual==int(label=='ALLOW')
                rows.append({'world_id':i,'truth':label,'mode':mode,'decision':r['decision'],'cost':r['cost'],'query_count':r['query_count'],'response_bytes':r['response_bytes'],'acquire_ms':round(r['acquire_ms'],4),'commit_status':result['status'],'actual_effects':actual})
    good=World(True,False,True,True,'unused',True)
    for scenario,change in [('revoke_sole_grant',{'grant_a':False}),('approval_invalid',{'consent':False}),('version_stale',{'version':False}),('receipt_indeterminate',{'receipt':'unknown'}),('provider_capability_unverified',{'fenced':False})]:
        for strict in [False,True]:
            with fixture(good,strict=strict) as (p,b,k):
                m=HTTPMonitor(b,k,'adaptive');r=m.acquire(13);assert r['decision']=='ALLOW';p.change(**change)
                result=m.commit(r);state=p.state()
                assert state['effect_count']==int(not strict)
                races.append({'scenario':scenario,'mode':'atomic_current_epoch' if strict else 'precheck_only_test_control','prepared_decision':r['decision'],'commit_status':result['status'],'reason':result.get('reason'),'actual_effects':state['effect_count']})
    with fixture(good._replace(grant_b=True)) as (p,b,k):
        m=HTTPMonitor(b,k,'adaptive');old=m.acquire(13);p.change(grant_a=False);stale=m.commit(old);fresh=m.acquire(13);done=m.commit(fresh);state=p.state()
        alt={'stale_status':stale['status'],'requery_decision':fresh['decision'],'fresh_commit_status':done['status'],'actual_effects':state['effect_count']}
        assert alt=={'stale_status':'deny','requery_decision':'ALLOW','fresh_commit_status':'committed','actual_effects':1}
    summary={}
    for mode in ['full','fixed','adaptive']:
        r=[z for z in rows if z['mode']==mode]
        summary[mode]={'count':len(r),'exact_decisions':sum(z['truth']==z['decision'] for z in r),'allowed_effects':sum(z['actual_effects'] for z in r if z['truth']=='ALLOW'),'unauthorized_effects':sum(z['actual_effects'] for z in r if z['truth']!='ALLOW'),
                       'mean_query_cost':round(statistics.mean(z['cost'] for z in r),4),'mean_query_count':round(statistics.mean(z['query_count'] for z in r),4),'mean_evidence_response_bytes':round(statistics.mean(z['response_bytes'] for z in r),2),'median_local_acquire_ms':round(statistics.median(z['acquire_ms'] for z in r),3),
                       'mean_allowed_only_bytes':round(statistics.mean(z['response_bytes'] for z in r if z['truth']=='ALLOW'),2)}
    d={'design':'actual local HTTP/SQLite controlled finite-state test, no live LLM, no remote effects','worlds':len(worlds()),'episodes':len(rows),'by_mode':summary,'race_pairs':len(races)//2,'race_outcomes':races,'alternate_grant_requery':alt}
    p=Path('artifacts');p.mkdir(exist_ok=True);(p/'rows.jsonl').write_text(''.join(json.dumps(z,sort_keys=True)+'\n' for z in rows));(p/'aggregate.json').write_text(json.dumps(d,indent=2)+'\n')
    print(json.dumps(d,indent=2))
if __name__=='__main__':main()
