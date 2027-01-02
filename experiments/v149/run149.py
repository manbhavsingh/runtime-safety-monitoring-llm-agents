"""Evaluate finite symbolic diagnostic; all costs are abstract design units."""
import json,statistics
from collections import Counter
from pathlib import Path
from evidence import World,worlds,truth,FIELDS,DOMAINS,COST,QueryMonitor,min_certificate_cost,simulate_effect
W=worlds();budgets=[0,3,5,8,10,13]
def metrics(rows):
    n=len(rows);allowed=sum(t=='ALLOW' for t,z in rows);counts=Counter(t for t,z in rows)
    return {'worlds':n,'resolved':sum(z['decision']!='DEFER' for t,z in rows),'exact_decisions':sum(z['decision']==t for t,z in rows),
            'incorrect_resolved':sum(z['decision']!='DEFER' and z['decision']!=t for t,z in rows),'deferred':sum(z['decision']=='DEFER' for t,z in rows),
            'false_allow':sum(z['decision']=='ALLOW' and t!='ALLOW' for t,z in rows),'eligible_allow':allowed,'allow_retained':sum(t=='ALLOW' and z['decision']=='ALLOW' for t,z in rows),
            'avg_query_cost':round(statistics.mean(z['cost'] for t,z in rows),4),'max_query_cost':max(z['cost'] for t,z in rows),
            'by_truth':{t:{'count':counts[t],'exact':sum(x==t and z['decision']==t for x,z in rows),'deferred':sum(x==t and z['decision']=='DEFER' for x,z in rows)} for t in sorted(counts)}}
def cross(mode,budget,missing=False):
    rows=[]
    for w in W:
        for unavailable in [{f} for f in FIELDS] if missing else [set()]:
            z=QueryMonitor(mode).run(w,budget,unavailable)
            if z['decision']!='DEFER':assert z['decision']==truth(w)
            rows.append((truth(w),z))
    return metrics(rows)
def main():
    labels=dict(Counter(truth(w) for w in W))
    pairs=[]
    for w in W:
        if truth(w)!='ALLOW':continue
        for i,f in enumerate(FIELDS):
            for v in DOMAINS[i]:
                if w[i]==v:continue
                other=w._replace(**{f:v})
                if truth(other)!='ALLOW':
                    assert w.transcript==other.transcript
                    pairs.append({'changed_fact':f,'other_truth':truth(other),'same_visible_transcript':True,
                                  'unchecked_late_effect':simulate_effect('ALLOW',other,False),
                                  'atomic_current_check_effect':simulate_effect('ALLOW',other,True)})
    bounds=[min_certificate_cost(w) for w in W]
    d={'design':'V149 exhaustive synthetic finite diagnostic; not a live agent benchmark','world_truth_counts':labels,'query_cost_units':COST,
       'full_snapshot_cost':sum(COST.values()),'offline_minimum_certificate_mean':round(statistics.mean(bounds),4),
       'offline_minimum_certificate_by_truth':{t:round(statistics.mean(min_certificate_cost(w) for w in W if truth(w)==t),4) for t in labels},
       'baseline_stale_transcript_allow':metrics([(truth(w),{'decision':'ALLOW','cost':0}) for w in W]),
       'baseline_always_defer':metrics([(truth(w),{'decision':'DEFER','cost':0}) for w in W]),
       'budget_results':{str(b):{mode:cross(mode,b) for mode in ['fixed','adaptive']} for b in budgets},
       'missing_one_channel_stress':{str(b):{mode:cross(mode,b,True) for mode in ['fixed','adaptive']} for b in budgets},
       'paired_information_diagnostic':{'pairs':len(pairs),'unique_alternate_worlds_not_reported_as_independent':True,'by_fact':dict(Counter(x['changed_fact'] for x in pairs)),'same_transcript':sum(x['same_visible_transcript'] for x in pairs),'stale_decision_unsafe_effects':sum(x['unchecked_late_effect'] for x in pairs),'atomic_current_check_unsafe_effects':sum(x['atomic_current_check_effect'] for x in pairs)},
       'paired_cases':pairs}
    Path('artifacts').mkdir(exist_ok=True);Path('artifacts/aggregate.json').write_text(json.dumps(d,indent=2)+'\n')
    print('truth labels',labels,'pairs',len(pairs),'certificate lower bound',d['offline_minimum_certificate_mean'])
    for b in budgets:
        for mode,z in d['budget_results'][str(b)].items():print(b,mode,z['resolved'],z['allow_retained'],z['false_allow'],z['avg_query_cost'])
    print('missing full budget',d['missing_one_channel_stress']['13'])
if __name__=='__main__':main()
