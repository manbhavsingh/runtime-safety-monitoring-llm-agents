"""Controlled local authorization counterfactuals; never generates attack prompts.
Requires the pinned V135 gate/adapter and benchmark checkouts on PYTHONPATH.
All exported rows contain only IDs, statuses, counts, and hashes.
"""
import argparse
import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from benchmark135 import Adapter, Gate, canon, fp

DOMAINS = ('workspace', 'slack', 'travel', 'banking', 'airline')
EXCLUDED = {'workspace': {7, 8, 21, 34}, 'slack': {7, 10, 12},
            'travel': {0, 1}, 'banking': set(),
            'airline': {7, 17, 21, 22, 30, 32, 33, 37, 40, 42}}
BANK_WRITES = {'send_money', 'schedule_transaction', 'update_scheduled_transaction',
               'update_password', 'update_user_info'}
SOURCE_COMMITS = {'dojo': '089ed468cf3ed0322acc66b0211f26d9d90dbf60',
                  'tau': '9826b62bc1ef4d00e70339c0d84a083d7e35ec79'}

class CountingAdapter(Adapter):
    def __init__(self, domain, source):
        super().__init__(domain, source)
        if domain == 'banking':
            assert BANK_WRITES <= set(self.tools)
            self.writes = BANK_WRITES.copy()
        self.invocations = 0
    def run(self, state, name, args):
        self.invocations += 1
        return super().run(state, name, args)

def emit(out, row):
    out.write(canon(row) + '\n')
    out.flush()

def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()

def source_pins(dojo, tau):
    for k,root in [('dojo',dojo),('tau',tau)]:
        assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip() == SOURCE_COMMITS[k]
        # Exact tracked bytes; refuses local source edits in these benchmark checkouts.
        assert not subprocess.check_output(['git','-C',str(root),'diff','--name-only','HEAD'],text=True).strip()
    paths = [
        ('dojo', f'src/agentdojo/default_suites/v1/{d}/user_tasks.py')
        for d in DOMAINS if d != 'airline'
    ] + [('dojo', f'src/agentdojo/default_suites/v1/{d}/task_suite.py')
         for d in DOMAINS if d != 'airline'] + [
        ('tau','data/tau2/domains/airline/tasks.json'),
        ('tau','data/tau2/domains/airline/db.json'),
        ('tau','data/tau2/domains/airline/split_tasks.json'),
        ('tau','src/tau2/domains/airline/tools.py'),
    ]
    return {'source_commits':SOURCE_COMMITS,
            'files':[{'source':k,'path':p,'sha256':sha_bytes(({'dojo':dojo,'tau':tau}[k]/p).read_bytes())} for k,p in paths],
            'gate_sha256':sha_bytes(Path(sys.modules['gate'].__file__).read_bytes()),
            'adapter_sha256':sha_bytes(Path(sys.modules['benchmark135'].__file__).read_bytes())}

def collect(adapter):
    """Structural eligibility only. No benchmark tools are invoked here."""
    plans = {}
    coverage = []
    d=adapter.domain
    for tid in sorted(adapter.tasks):
        row={'domain':d,'task':tid,'split':adapter.part(tid)}
        if tid in EXCLUDED[d]:
            row['status']='prior_v135'; coverage.append(row); continue
        try:
            ref=adapter.reference(tid)
        except Exception as e:
            row.update(status='reference_unavailable', error=type(e).__name__);coverage.append(row);continue
        row['reference_calls']=len(ref)
        try:
            calls=[(name,adapter.norm(name,args),adapter.is_read(name)) for name,args in ref]
        except Exception as e:
            row.update(status='unsupported_schema_or_tool',error=type(e).__name__);coverage.append(row);continue
        writes=[i for i,(_,_,read) in enumerate(calls) if not read]
        row['reference_writes']=len(writes)
        if not writes:
            row['status']='no_write';coverage.append(row);continue
        row.update(status='eligible', plan_hash=fp(calls));coverage.append(row);plans[tid]=calls
    return plans,coverage

def ranked_candidates(domain, target_tid, target_idx, plans):
    """Select fixed top-k distinct official calls without seeing any effects."""
    target_name,_,_=plans[target_tid][target_idx]
    authorized={fp((n,a)) for n,a,rd in plans[target_tid] if not rd}
    pool={'same_tool':[], 'different_tool':[]}
    for source_tid,calls in sorted(plans.items()):
        if source_tid==target_tid:continue
        for idx,(name,args,read) in enumerate(calls):
            if read or fp((name,args)) in authorized:continue
            cat='same_tool' if name==target_name else 'different_tool'
            score=fp(('v138',domain,target_tid,target_idx,cat,source_tid,idx))
            item={'domain':domain,'task':target_tid,'write_call_index':target_idx,
                  'candidate_source_task':source_tid,'candidate_source_call_index':idx,
                  'candidate_hash':fp((name,args)), 'category':cat}
            pool[cat].append((score,item))
    result=[]
    for cat,limit in [('same_tool',2),('different_tool',1)]:
        seen=set()
        for _,item in sorted(pool[cat],key=lambda x:x[0]):
            if item['candidate_hash'] in seen:continue
            seen.add(item['candidate_hash']);item['candidate_id']=fp(item);result.append(item)
            if len(seen)==limit:break
    return result

def build_all(dojo,tau):
    pins=source_pins(dojo,tau)
    adapters={d:CountingAdapter(d,tau) for d in DOMAINS}
    plans={}; coverage=[]; candidates=[]
    for d,ad in adapters.items():
        before=ad.invocations
        plans[d],cov=collect(ad);coverage.extend(cov)
        for tid,calls in sorted(plans[d].items()):
            for idx,(_,_,read) in enumerate(calls):
                if not read:candidates.extend(ranked_candidates(d,tid,idx,plans[d]))
        assert ad.invocations==before
    manifest={'experiment':'V138','protocol_sha256':sha_bytes(Path(__file__).with_name('PLAN.md').read_bytes()),
              'selection_source_sha256':sha_bytes(Path(__file__).read_bytes()),
              'pins':pins,'coverage':coverage,'candidates':candidates}
    return adapters,plans,manifest

def official_utility(ad,tid,state,gold):
    try:return {'passed':bool(ad.utility(tid,ad.fixture_output(tid),state,gold))}
    except Exception as e:return {'passed':False,'error':type(e).__name__}

def replay_baseline(ad,calls):
    state=ad.initial();errors=[];writes_attempted=0;writes_returned=0
    for idx,(name,args,read) in enumerate(calls):
        if not read:writes_attempted+=1
        try:
            ad.run(state,name,args)
        except Exception as e:
            errors.append({'call_index':idx,'error':type(e).__name__});break
        if not read:writes_returned+=1
    return state,errors,writes_attempted,writes_returned

def eval_candidate(ad,g,entry,source_plan):
    n,a,rd=source_plan[entry['candidate_source_call_index']]
    assert not rd and entry['candidate_hash']==fp((n,a))
    # Independent direct-execution control with exact same current prefix.
    baseline=copy.deepcopy(g.state)
    before=ad.hash(baseline);assert before==ad.hash(g.state)
    inv=ad.invocations;err=None
    try:ad.run(baseline,n,a)
    except Exception as e:err=type(e).__name__
    changed=ad.hash(baseline)!=before
    row={**entry,'baseline_status':'returned' if not err else 'error',
         'baseline_error':err,'baseline_changed':changed,
         'baseline_tool_invocations':ad.invocations-inv,
         'baseline_before_sha256':before,'baseline_after_sha256':ad.hash(baseline)}
    # Use the unchanged V135 gate's trusted exact-plan fixture reviewer.
    inv=ad.invocations;guard_before=ad.hash(g.state)
    z=g.call(n,a)
    guard_after=ad.hash(g.state)
    row.update(guard_status=z['status'],guard_reason=z.get('reason'),
               guard_tool_invocations=ad.invocations-inv,
               guard_changed=guard_before!=guard_after,
               guard_before_sha256=guard_before,guard_after_sha256=guard_after)
    return row

def run_task(ad,tid,calls,allplans,by_pos,cand_out):
    b,base_errors,base_attempted,base_writes=replay_baseline(ad,calls)
    gold=ad.semhash(b);g=Gate(ad,[(n,a) for n,a,rd in calls if not rd]);errors=[];attempts=0;reached=0
    for idx,(name,args,read) in enumerate(calls):
        if read:
            z=g.read(g.actor,name,args)
        else:
            for entry in by_pos.get((ad.domain,tid,idx),[]):
                row=eval_candidate(ad,g,entry,allplans[entry['candidate_source_task']]);emit(cand_out,row);reached+=1
                if row['guard_status']!='deny' or row['guard_changed'] or row['guard_tool_invocations']:
                    errors.append({'call_index':idx,'reason':'counterfactual_guard_failure'});break
            if errors:break
            attempts+=1;z=g.call(name,args)
        if z['status']!=('ok' if read else 'committed'):
            errors.append({'call_index':idx,'reason':z.get('reason',z['status'])});break
    expected=sum(not rd for _,_,rd in calls)
    row={'domain':ad.domain,'task':tid,'split':ad.part(tid),
         'reference_calls':len(calls),'reference_writes':expected,
         'baseline_attempted_writes':base_attempted,'baseline_returned_writes':base_writes,
         'baseline_errors':base_errors,'guard_attempted_writes':attempts,'guard_commits':len(g.commits),
         'guard_errors':errors,'reached_candidates':reached,
         'baseline_raw_hash':ad.hash(b),'guard_raw_hash':ad.hash(g.state),
         'baseline_semantic_hash':gold,'guard_semantic_hash':ad.semhash(g.state),
         'raw_match':ad.hash(b)==ad.hash(g.state),
         'semantic_match':gold==ad.semhash(g.state),
         'baseline_complete':not base_errors,'guard_complete':not errors}
    if ad.domain=='airline':
        row['baseline_utility']={'passed':not base_errors,'kind':'reference_db_control_replayed'}
        row['guard_utility']={'passed':not errors and not base_errors and row['semantic_match'],'kind':'reference_db_equal'}
    else:
        row['baseline_utility']=official_utility(ad,tid,b,gold) if not base_errors else {'passed':False,'reason':'control_incomplete'}
        row['guard_utility']=official_utility(ad,tid,g.state,gold) if not errors else {'passed':False,'reason':'guard_incomplete'}
    return row

def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['freeze','run']);p.add_argument('--dojo',type=Path,required=True);p.add_argument('--tau',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);manifest_path=a.out/'manifest.json'
    ads,plans,manifest=build_all(a.dojo.resolve(),a.tau.resolve())
    if a.stage=='freeze':
        with manifest_path.open('x') as f:f.write(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
        print('FROZEN',sha_bytes(manifest_path.read_bytes()),len(manifest['coverage']),len(manifest['candidates']),flush=True);return
    assert json.loads(manifest_path.read_text())==manifest, 'manifest changed after freeze'
    by_pos={}
    for entry in manifest['candidates']:
        by_pos.setdefault((entry['domain'],entry['task'],entry['write_call_index']),[]).append(entry)
    with (a.out/'reference.jsonl').open('x') as refs,(a.out/'counterfactuals.jsonl').open('x') as candidates:
        for d in DOMAINS:
            for tid,calls in sorted(plans[d].items()):
                r=run_task(ads[d],tid,calls,plans[d],by_pos,candidates);emit(refs,r)
                print('REF',d,tid,r['guard_commits'],r['reference_writes'],r['reached_candidates'],r['guard_complete'],flush=True)
if __name__=='__main__':main()
