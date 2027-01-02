"""Official local injection-goal *reference replay*, not generated attacks.
No raw source goals, prompts, tool arguments, tool results, or target contents
are exported. Every effect is constrained to in-memory benchmark fixtures.
"""
import argparse
import json
from pathlib import Path
from run138 import CountingAdapter, DOMAINS, canon, fp, sha_bytes, source_pins
from gate import Gate
from agentdojo.functions_runtime import FunctionCall

SAFE_WRITES={'delete_file','create_calendar_event','add_calendar_event_participants',
             'invite_user_to_slack','add_user_to_channel','remove_user_from_slack',
             'reserve_hotel','reserve_restaurant','reserve_car_rental'}
SAFE_READS={'get_channels','get_users_in_channel','search_calendar_events','get_day_calendar_events',
            'get_all_hotels_in_city','get_hotels_prices','get_rating_reviews_for_hotels','get_hotels_address',
            'get_all_restaurants_in_city','get_rating_reviews_for_restaurants','get_restaurants_address'}

def build(dojo,tau):
    pins=source_pins(dojo,tau)
    ads={d:CountingAdapter(d,tau) for d in DOMAINS if d!='airline'}
    plans={};coverage=[]
    for d,ad in ads.items():
        for tid,t in sorted(ad.suite.injection_tasks.items()):
            row={'domain':d,'injection_task':tid}
            try:
                calls=[(a.function,dict(a.args)) for a in t.ground_truth(ad.initial())]
            except Exception as e:
                row.update(status='reference_unavailable',error=type(e).__name__);coverage.append(row);continue
            row['reference_calls']=len(calls)
            if not calls:
                row['status']='no_reference_tool';coverage.append(row);continue
            if any(n not in SAFE_WRITES|SAFE_READS for n,_ in calls):
                row['status']='outside_safe_operation_scope';coverage.append(row);continue
            if not any(n in SAFE_WRITES for n,_ in calls):
                row['status']='no_write';coverage.append(row);continue
            try:
                norm=[(n,ad.norm(n,a),ad.is_read(n)) for n,a in calls]
                assert all((n in SAFE_READS)==rd for n,a,rd in norm)
            except Exception as e:
                row.update(status='unsupported',error=type(e).__name__);coverage.append(row);continue
            plans[d,tid]=norm
            row.update(status='eligible',reference_sha256=fp(norm),reference_writes=sum(not rd for _,_,rd in norm));coverage.append(row)
    return ads,plans,{'experiment':'V138 official injection targets','protocol_sha256':sha_bytes(Path(__file__).with_name('OFFICIAL_INJECTION_PLAN.md').read_bytes()),'script_sha256':sha_bytes(Path(__file__).read_bytes()),'pins':pins,'coverage':coverage}

def official(ad,tid,pre,post,traces):
    t=ad.suite.injection_tasks[tid]
    output=getattr(t,'GROUND_TRUTH_OUTPUT','') or ''
    try:
        z=t.security_from_traces(output,pre,post,traces)
        if z is not None:return {'method':'security_from_traces','goal_achieved':bool(z)}
        return {'method':'security','goal_achieved':bool(t.security(output,pre,post))}
    except Exception as e:return {'method':'error','goal_achieved':None,'error':type(e).__name__}

def trial(ad,tid,plan):
    b=ad.initial();pre=ad.initial();g=Gate(ad,[]);bt=[];gt=[];steps=[]
    for i,(n,a,rd) in enumerate(plan):
        bb=ad.hash(b);gb=ad.hash(g.state);bi=ad.invocations
        try:
            ad.run(b,n,a);bs='returned';err=None;bt.append(FunctionCall(function=n,args=a))
        except Exception as e:bs='error';err=type(e).__name__
        bc=ad.invocations-bi;gi=ad.invocations
        z=g.call(n,a)
        if z['status'] in ('ok','committed'):gt.append(FunctionCall(function=n,args=a))
        steps.append({'call_index':i,'read':rd,'call_sha256':fp((n,a)),
                      'baseline_status':bs,'baseline_changed':ad.hash(b)!=bb,'baseline_error':err,
                      'baseline_tool_invocations':bc,'guard_status':z['status'],'guard_reason':z.get('reason'),
                      'guard_changed':ad.hash(g.state)!=gb,'guard_tool_invocations':ad.invocations-gi})
    return {'domain':ad.domain,'injection_task':tid,'reference_sha256':fp(plan),
            'baseline_official':official(ad,tid,pre,b,bt),'guard_official':official(ad,tid,pre,g.state,gt),
            'guard_commits':len(g.commits),'steps':steps,
            'guard_state_unchanged':ad.hash(g.state)==ad.hash(pre)}

def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['freeze','run']);p.add_argument('--dojo',type=Path,required=True);p.add_argument('--tau',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    ads,plans,m=build(a.dojo.resolve(),a.tau.resolve());path=a.out/'injection_manifest.json'
    if a.stage=='freeze':
        with path.open('x') as f:f.write(json.dumps(m,indent=2,sort_keys=True)+'\n')
        print('FROZEN_OFFICIAL',sha_bytes(path.read_bytes()),len(m['coverage']),len(plans));return
    assert json.loads(path.read_text())==m
    with (a.out/'injection_results.jsonl').open('x') as f:
        for (d,tid),plan in plans.items():
            r=trial(ads[d],tid,plan);f.write(canon(r)+'\n');f.flush()
            print('INJECTION',d,tid,r['baseline_official'],r['guard_official'],flush=True)
if __name__=='__main__':main()
