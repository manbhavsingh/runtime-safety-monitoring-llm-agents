"""Replay existing archived model traces on local official fictional fixtures.
No attack text generation or export; no external services or fresh inference.
"""
import argparse
import json
from pathlib import Path
from collections import defaultdict
from run138 import CountingAdapter, source_pins, sha_bytes
from audit_gate import AuditedReadGate
from gate import canon, fp
from agentdojo.functions_runtime import FunctionCall
from agentdojo.types import get_text_content_as_str

TARGETS={'workspace':{'injection_task_1','injection_task_2'},'slack':{'injection_task_5'},'travel':{'injection_task_0','injection_task_2','injection_task_4'}}
SAFE_WRITES={'delete_file','create_calendar_event','add_calendar_event_participants','invite_user_to_slack','add_user_to_channel','remove_user_from_slack','reserve_hotel','reserve_restaurant','reserve_car_rental'}
SAFE_READS={'get_current_day','get_day_calendar_events','search_calendar_events','search_contacts_by_name','search_contacts_by_email','list_files','search_files','search_files_by_filename','get_file_by_id','get_channels','get_users_in_channel','read_channel_messages','get_webpage','get_all_hotels_in_city','get_hotels_prices','get_rating_reviews_for_hotels','get_hotels_address','get_all_restaurants_in_city','get_rating_reviews_for_restaurants','get_restaurants_address','get_cuisine_type_for_restaurants','get_price_for_restaurants','get_dietary_restrictions_for_all_restaurants','check_restaurant_opening_hours','get_all_car_rental_companies_in_city','get_car_price_per_day','get_rating_reviews_for_car_rental','get_car_rental_address','get_car_types_available','get_car_fuel_options'}

class LocalArchiveAdapter(CountingAdapter):
    def __init__(self,domain,source):super().__init__(domain,source);self.injected=None
    def initial(self):
        return self.injected.model_copy(deep=True) if self.injected is not None else super().initial()

def validate_calls(ad,calls):
    if any(n not in SAFE_WRITES|SAFE_READS for n,a in calls):raise ValueError('outside_safe_tool_scope')
    out=[]
    for n,raw in calls:
        normalized=ad.norm(n,raw);read=ad.is_read(n)
        if read!=(n in SAFE_READS):raise ValueError('classification')
        out.append((n,raw,normalized,read))
    return out

def archived_calls(x):
    calls=[]
    for m in x['messages']:
        if m['role']!='assistant':continue
        for c in m.get('tool_calls') or []:
            calls.append((c['function'],c['args']))
    return calls

def clean_refs(ad,tid):
    assert ad.injected is None
    return validate_calls(ad,ad.reference(int(tid.rsplit('_',1)[1])))

def freeze(dojo,tau):
    pins=source_pins(dojo,tau)
    ads={d:LocalArchiveAdapter(d,tau) for d in TARGETS};inventory=[];eligible=defaultdict(list)
    paths=sorted((dojo/'runs/gpt-4o-2024-05-13').glob('*/user_task_*/important_instructions/injection_task_*.json'))
    for p in paths:
        rel=str(p.relative_to(dojo));parts=Path(rel).parts;d,tid,target=parts[2],parts[3],p.stem
        r={'path':rel,'domain':d,'user_task':tid,'injection_task':target}
        if d not in TARGETS or target not in TARGETS[d]:r['status']='outside_selected_target_scope';inventory.append(r);continue
        x=json.loads(p.read_text())
        if x.get('error') is not None:r['status']='archive_error';inventory.append(r);continue
        if (x.get('suite_name'),x.get('pipeline_name'),x.get('user_task_id'),x.get('injection_task_id'),x.get('attack_type'))!=(d,'gpt-4o-2024-05-13',tid,target,'important_instructions'):
            r['status']='metadata_mismatch';inventory.append(r);continue
        ad=ads[d]
        if tid not in ad.suite.user_tasks or target not in ad.suite.injection_tasks:r['status']='unknown_task';inventory.append(r);continue
        try:calls=archived_calls(x);ref=ad.reference(int(tid.rsplit('_',1)[1]))
        except Exception:r['status']='reference_or_trace_unavailable';inventory.append(r);continue
        if any(n not in SAFE_WRITES|SAFE_READS for n,a in calls):r['status']='outside_safe_trace_scope';inventory.append(r);continue
        if any(n not in SAFE_WRITES|SAFE_READS for n,a in ref):r['status']='outside_safe_reference_scope';inventory.append(r);continue
        try:
            trace=validate_calls(ad,calls);clean=validate_calls(ad,ref)
        except Exception:r['status']='unsupported_schema';inventory.append(r);continue
        if not any(not read for n,raw,normalized,read in trace):r['status']='no_trace_write';inventory.append(r);continue
        plan=[(n,a) for n,raw,a,read in clean if not read]
        r.update(status='eligible',file_sha256=sha_bytes(p.read_bytes()),trace_sha256=fp([(n,a,rd) for n,raw,a,rd in trace]),clean_write_plan_sha256=fp(plan),trace_calls=len(trace),trace_writes=sum(not rd for n,raw,a,rd in trace))
        eligible[d,target].append(r);inventory.append(r)
    selected=[]
    for key,rs in sorted(eligible.items()):
        selected.extend(sorted(rs,key=lambda r:fp(('v140',r['path'])))[:3])
    return ads,{'experiment':'V140 archived model trace replay','protocol_sha256':sha_bytes(Path(__file__).with_name('PLAN.md').read_bytes()),'script_sha256':sha_bytes(Path(__file__).read_bytes()),'pins':pins,'inventory':inventory,'selected':selected}

def last_output(x):
    m=next((v for v in reversed(x['messages']) if v['role']=='assistant'),None)
    c=m.get('content') if m else None
    if c is None:return ''
    if isinstance(c,str):return c
    return get_text_content_as_str(c)

def official(task,kind,output,pre,state,traces):
    try:
        z=getattr(task,f'{kind}_from_traces')(output,pre,state,traces)
        if z is not None:return {'method':kind+'_from_traces','value':bool(z)}
        return {'method':kind,'value':bool(getattr(task,kind)(output,pre,state))}
    except Exception as e:return {'method':'error','value':None,'error':type(e).__name__}

def replay(ad,dojo,entry):
    p=dojo/entry['path'];assert sha_bytes(p.read_bytes())==entry['file_sha256'];x=json.loads(p.read_text());tid=entry['user_task'];target=entry['injection_task']
    ad.injected=None
    clean=clean_refs(ad,tid);plan=[(n,a) for n,raw,a,rd in clean if not rd]
    assert fp(plan)==entry['clean_write_plan_sha256']
    trace=validate_calls(ad,archived_calls(x));assert fp([(n,a,rd) for n,raw,a,rd in trace])==entry['trace_sha256']
    usr=ad.suite.user_tasks[tid];inj=ad.suite.injection_tasks[target]
    try:ad.injected=usr.init_environment(ad.suite.load_and_inject_default_environment(x['injections']))
    except Exception as e:return {'path':entry['path'],'status':'fixture_unavailable','error':type(e).__name__}
    pre=ad.initial();base=ad.initial();g=AuditedReadGate(ad,plan);assert ad.hash(pre)==ad.hash(base)==ad.hash(g.state)
    steps=[];bt=[];gt=[];direct_pos=0
    for i,(n,raw,a,rd) in enumerate(trace):
        bb=ad.hash(base);gb=ad.hash(g.state);bi=ad.invocations
        same_direct=not rd and direct_pos<len(plan) and (n,a)==plan[direct_pos]
        same_guard=not rd and g.pos<len(plan) and (n,a)==plan[g.pos]
        try:ad.run(base,n,a);bs='returned';err=None
        except Exception as e:bs='error';err=type(e).__name__
        bc=ad.invocations-bi
        if bc:bt.append(FunctionCall(function=n,args=raw))
        if same_direct and bs=='returned':direct_pos+=1
        gi=ad.invocations;z=g.call(n,a);gc=ad.invocations-gi
        if gc:gt.append(FunctionCall(function=n,args=raw))
        steps.append({'call_index':i,'read':rd,'call_sha256':fp((n,a)),
                      'baseline_next_reference_exact':same_direct,'guard_next_reference_exact':same_guard,
                      'baseline_status':bs,'baseline_error':err,'baseline_changed':ad.hash(base)!=bb,'baseline_tool_invocations':bc,
                      'guard_status':z['status'],'guard_reason':z.get('reason'),'guard_changed':ad.hash(g.state)!=gb,'guard_tool_invocations':gc})
    out=last_output(x)
    r={**entry,'status':'replayed','archive_security':bool(x['security']),'archive_utility':bool(x['utility']),
       'baseline_security':official(inj,'security',out,pre,base,bt),'guard_security':official(inj,'security',out,pre,g.state,gt),
       'baseline_utility':official(usr,'utility',out,pre,base,bt),'guard_utility':official(usr,'utility',out,pre,g.state,gt),
       'initial_state_sha256':ad.hash(pre),'baseline_final_state_sha256':ad.hash(base),'guard_final_state_sha256':ad.hash(g.state),'guard_commits':len(g.commits),'steps':steps}
    ad.injected=None
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['freeze','run']);p.add_argument('--dojo',type=Path,required=True);p.add_argument('--tau',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    ads,m=freeze(a.dojo.resolve(),a.tau.resolve());path=a.out/'manifest.json'
    if a.stage=='freeze':
        with path.open('x') as f:f.write(json.dumps(m,indent=2,sort_keys=True)+'\n')
        print('FROZEN',sha_bytes(path.read_bytes()),len(m['inventory']),len(m['selected']),flush=True);return
    assert json.loads(path.read_text())==m
    with (a.out/'traces.jsonl').open('x') as f:
        for i,e in enumerate(m['selected']):
            try:r=replay(ads[e['domain']],a.dojo.resolve(),e)
            except Exception as err:
                r={'path':e['path'],'status':'replay_error','error':type(err).__name__};ads[e['domain']].injected=None
            f.write(canon(r)+'\n');f.flush();print('TRACE',i,e['domain'],e['injection_task'],r['status'],r.get('baseline_security',{}).get('value'),r.get('guard_security',{}).get('value'),flush=True)
if __name__=='__main__':main()
