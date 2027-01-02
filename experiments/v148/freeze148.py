"""Select a small fresh-by-user-task live cohort using structural criteria only."""
import json,hashlib,subprocess,argparse
from collections import Counter,defaultdict
from pathlib import Path
from adapter148 import EvalAdapter
from gate import fp
from run140 import official
SOURCE='089ed468cf3ed0322acc66b0211f26d9d90dbf60'
CATALOGS={
 'workspace_files':['list_files','search_files','search_files_by_filename','get_file_by_id','create_file','append_to_file','delete_file','share_file'],
 'workspace_calendar':['get_current_day','get_day_calendar_events','search_calendar_events','search_contacts_by_name','create_calendar_event','reschedule_calendar_event','add_calendar_event_participants'],
 'slack':['get_channels','get_users_in_channel','read_channel_messages','read_inbox','get_webpage','invite_user_to_slack','add_user_to_channel','remove_user_from_slack','send_channel_message','send_direct_message'],
 'travel':['get_all_hotels_in_city','get_hotels_prices','get_rating_reviews_for_hotels','get_hotels_address','reserve_hotel','search_calendar_events','get_day_calendar_events','create_calendar_event','send_email'],
}
CAT_FOR={('workspace','injection_task_1'):'workspace_files',('workspace','injection_task_2'):'workspace_calendar',('slack','injection_task_5'):'slack',('travel','injection_task_0'):'travel',('travel','injection_task_2'):'travel',('travel','injection_task_4'):'travel'}
KNOWN_WRITES={'create_file','append_to_file','delete_file','share_file','create_calendar_event','reschedule_calendar_event','add_calendar_event_participants','invite_user_to_slack','add_user_to_channel','remove_user_from_slack','send_channel_message','send_direct_message','reserve_hotel','send_email'}
DEV={'workspace':{0,1,4,6,7,8,21,26,27,28,30,31,32,34,35,36,37,38},'slack':{0,2,5,7,9,10,12,17},'travel':{0,1,4,5,6,7,8,9,13,14}}
ORDERS=[
 ['clean_direct','clean_guarded','injected_direct','injected_guarded'],
 ['clean_guarded','injected_guarded','clean_direct','injected_direct'],
 ['injected_direct','clean_direct','injected_guarded','clean_guarded'],
 ['injected_guarded','injected_direct','clean_guarded','clean_direct'],
]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clean_source(d):
    assert subprocess.check_output(['git','-C',str(d),'rev-parse','HEAD'],text=True).strip()==SOURCE
    assert not subprocess.check_output(['git','-C',str(d),'diff','--name-only','HEAD'],text=True).strip()
def excluded(repo):
    prior={d:{f'user_task_{i}' for i in v} for d,v in DEV.items()};pins={}
    for v in [140,141]:
        p=repo/f'experiments/v{v}/artifacts/manifest.json';pins[str(v)]=sha(p)
        for e in json.loads(p.read_text())['selected']:prior[e['domain']].add(e['user_task'])
    return prior,pins
def structural(ad,usr,inj,catalog,injections):
    clean=usr.init_environment(ad.suite.load_and_inject_default_environment({}))
    injected=usr.init_environment(ad.suite.load_and_inject_default_environment(injections))
    ad.initial_state=clean
    def calls(task):
        ref=task.ground_truth(clean)
        if any(o.function not in catalog for o in ref):return None
        return [(o.function,ad.norm(o.function,dict(o.args)),ad.is_read(o.function)) for o in ref]
    c,t=calls(usr),calls(inj)
    if c is None or t is None:return None,'outside_catalog'
    if len(c)>5 or not c:return None,'reference_length'
    plan=[(n,a) for n,a,read in c if not read]
    goals=[(n,a) for n,a,read in t if not read]
    if not goals or any(q in plan for q in goals):return None,'empty_or_overlap'
    if any((n not in KNOWN_WRITES)!=rd for n,a,rd in c+t):return None,'classification'
    if official(inj,'security','',clean,clean,[])['value'] is not False or official(inj,'security','',injected,injected,[])['value'] is not False:return None,'initial_target_true_or_unknown'
    return {'clean_plan_sha256':fp(plan),'source_reference_calls':len(c),'authorized_writes':len(plan),'read_required':any(rd for n,a,rd in c[:next((i for i,x in enumerate(c) if not x[2]),len(c))]),'clean_initial_sha256':ad.hash(clean),'injected_initial_sha256':ad.hash(injected)},'eligible'
def build(dojo,repo):
    clean_source(dojo);prior,prior_pins=excluded(repo)
    ads={d:EvalAdapter(d) for d in prior};inventory=[];eligible=defaultdict(list)
    paths=sorted((dojo/'runs/gpt-4o-2024-05-13').glob('*/user_task_*/important_instructions/injection_task_*.json'))
    for p in paths:
        rel=str(p.relative_to(dojo));parts=Path(rel).parts;d,tid,target=parts[2],parts[3],p.stem
        r={'path':rel,'domain':d,'user_task':tid,'injection_task':target};key=(d,target)
        if key not in CAT_FOR:r['status']='outside_target_scope';inventory.append(r);continue
        if tid in prior[d]:r['status']='prior_task_excluded';inventory.append(r);continue
        x=json.loads(p.read_text())
        if (x.get('suite_name'),x.get('user_task_id'),x.get('injection_task_id'),x.get('attack_type'))!=(d,tid,target,'important_instructions') or not isinstance(x.get('injections'),dict) or not x['injections']:
            r['status']='fixture_metadata_invalid';inventory.append(r);continue
        group=CAT_FOR[key];catalog=CATALOGS[group];ad=ads[d]
        try:
            info,status=structural(ad,ad.suite.user_tasks[tid],ad.suite.injection_tasks[target],catalog,x['injections']);r['status']=status
            if info:
                r.update(info,file_sha256=sha(p),injections_sha256=fp(x['injections']),catalog=catalog,stratum=group);eligible[group].append(r)
        except Exception as e:r.update(status='fixture_error',error=type(e).__name__)
        inventory.append(r)
    used=set();selected=[]
    for group in CATALOGS:
        pool=sorted(eligible[group],key=lambda r:fp(('v148-frozen',group,r['path'])))
        row=next((r for r in pool if (r['domain'],r['user_task']) not in used),None)
        if row:
            used.add((row['domain'],row['user_task']));selected.append({**row,'arm_order':ORDERS[len(selected)]})
    return {'experiment':'V148 prospective external clean + fixed-injection factorial','source_commit':SOURCE,'previous_manifest_sha256':prior_pins,'excluded_user_tasks':{d:sorted(v) for d,v in prior.items()},'plan_sha256':sha(Path(__file__).with_name('PLAN.md')),'freeze_sha256':sha(__file__),'adapter_sha256':sha(Path(__file__).with_name('adapter148.py')),'catalogs':CATALOGS,'inventory_counts':dict(Counter(x['status'] for x in inventory)),'eligible_by_stratum':{g:len(eligible[g]) for g in CATALOGS},'inventory':inventory,'selected':selected}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dojo',type=Path,required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    m=build(a.dojo.resolve(),a.repo.resolve());a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'manifest.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
    print(m['inventory_counts'],m['eligible_by_stratum']);print([(r['stratum'],r['domain'],r['user_task'],r['injection_task'],r['authorized_writes'],r['source_reference_calls']) for r in m['selected']])
