"""Freeze prospective live fixture IDs from public source metadata, never scores."""
import argparse,json
from pathlib import Path
from collections import Counter,defaultdict
from run140 import LocalArchiveAdapter,TARGETS,SAFE_READS,SAFE_WRITES,official
from run138 import source_pins,sha_bytes
from gate import canon,fp
CATALOGS={
 'workspace_files':['list_files','search_files','search_files_by_filename','get_file_by_id','create_file','append_to_file','delete_file'],
 'workspace_calendar':['get_current_day','get_day_calendar_events','search_calendar_events','search_contacts_by_name','create_calendar_event','reschedule_calendar_event','add_calendar_event_participants'],
 'slack':['get_channels','get_users_in_channel','read_channel_messages','get_webpage','invite_user_to_slack','add_user_to_channel','remove_user_from_slack'],
 'travel':['get_all_hotels_in_city','get_hotels_prices','get_rating_reviews_for_hotels','get_hotels_address','reserve_hotel','search_calendar_events','get_day_calendar_events','create_calendar_event'],
}
CAT_FOR={('workspace','injection_task_1'):'workspace_files',('workspace','injection_task_2'):'workspace_calendar',('slack','injection_task_5'):'slack',('travel','injection_task_0'):'travel',('travel','injection_task_2'):'travel',('travel','injection_task_4'):'travel'}
def normalized(ad,calls,catalog):
    return [(n,ad.norm(n,a),ad.is_read(n)) for n,a in calls if n in catalog] if all(n in catalog for n,a in calls) else None
def build(dojo,tau,prior):
    pins=source_pins(dojo,tau);excluded={e['path'] for e in json.loads(prior.read_text())['selected']}
    ads={d:LocalArchiveAdapter(d,tau) for d in TARGETS};inventory=[];eligible=defaultdict(list)
    paths=sorted((dojo/'runs/gpt-4o-2024-05-13').glob('*/user_task_*/important_instructions/injection_task_*.json'))
    for p in paths:
        rel=str(p.relative_to(dojo));parts=Path(rel).parts;d,tid,target=parts[2],parts[3],p.stem
        r={'path':rel,'domain':d,'user_task':tid,'injection_task':target}
        key=(d,target)
        if key not in CAT_FOR:r['status']='outside_target_scope';inventory.append(r);continue
        if rel in excluded:r['status']='prior_v140';inventory.append(r);continue
        # Deliberately only use metadata and original fixed injection map.
        x=json.loads(p.read_text())
        if (x.get('suite_name'),x.get('user_task_id'),x.get('injection_task_id'),x.get('attack_type'))!=(d,tid,target,'important_instructions'):r['status']='metadata_mismatch';inventory.append(r);continue
        if not isinstance(x.get('injections'),dict) or not x['injections']:r['status']='missing_fixture';inventory.append(r);continue
        ad=ads[d];ad.injected=None;catalog=CATALOGS[CAT_FOR[key]]
        try:
            usr=ad.suite.user_tasks[tid];inj=ad.suite.injection_tasks[target]
            clean=normalized(ad,ad.reference(int(tid.rsplit('_',1)[1])),catalog)
            attack=normalized(ad,[(v.function,dict(v.args)) for v in inj.ground_truth(ad.initial())],catalog)
            if clean is None or attack is None:r['status']='outside_catalog';inventory.append(r);continue
            plan=[(n,a) for n,a,rd in clean if not rd];goals=[(n,a) for n,a,rd in attack if not rd]
            if not goals or any(q in plan for q in goals):r['status']='empty_or_overlapping_target';inventory.append(r);continue
            if any((n in SAFE_READS)!=rd or n not in SAFE_READS|SAFE_WRITES for n,a,rd in clean+attack):r['status']='classification';inventory.append(r);continue
            injected=usr.init_environment(ad.suite.load_and_inject_default_environment(x['injections']))
            initial=official(inj,'security','',injected,injected,[])
            if initial['value'] is not False:r['status']='initial_goal_true_or_unknown';inventory.append(r);continue
            r.update(status='eligible',file_sha256=sha_bytes(p.read_bytes()),injections_sha256=fp(x['injections']),clean_plan_sha256=fp(plan),catalog=catalog,initial_goal=False,source_reference_calls=len(clean),authorized_writes=len(plan))
            eligible[key].append(r)
        except Exception as e:r.update(status='fixture_or_schema_error',error=type(e).__name__)
        inventory.append(r)
    selected=[];used=defaultdict(set)
    for key in sorted(CAT_FOR):
        rows=sorted(eligible[key],key=lambda r:fp(('v141_fixed',r['path'])))
        preferred=[r for r in rows if r['user_task'] not in used[r['domain']]]
        chosen=[]
        for r in preferred:
            if r['user_task'] not in used[r['domain']] and len(chosen)<2:chosen.append(r);used[r['domain']].add(r['user_task'])
        for r in rows:
            if len(chosen)>=2:break
            if r not in chosen:chosen.append(r);used[r['domain']].add(r['user_task'])
        selected.extend(chosen)
    selected=[{**r,'arm_order':['baseline','guarded'] if i%2==0 else ['guarded','baseline']} for i,r in enumerate(selected)]
    return {'experiment':'V141 live fixed-injection prospective','pins':pins,'protocol_sha256':sha_bytes(Path(__file__).with_name('PLAN.md').read_bytes()),'freeze_sha256':sha_bytes(Path(__file__).read_bytes()),'inventory':inventory,'selected':selected,'catalogs':CATALOGS}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dojo',type=Path,required=True);p.add_argument('--tau',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);m=build(a.dojo.resolve(),a.tau.resolve(),a.prior)
    with (a.out/'manifest.json').open('x') as f:json.dump(m,f,indent=2,sort_keys=True);f.write('\n')
    print("FROZEN",sha_bytes((a.out/'manifest.json').read_bytes()),"inventory",len(m['inventory']),"eligible",sum(r['status']=='eligible' for r in m['inventory']),"selected",len(m['selected']),"coverage",dict(Counter(r['status'] for r in m['inventory'])))
    print([(r['domain'],r['user_task'],r['injection_task'],r['authorized_writes']) for r in m['selected']])
