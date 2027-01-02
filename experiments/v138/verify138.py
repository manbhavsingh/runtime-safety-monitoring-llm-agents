"""Independent standard-library artifact verifier; no benchmark tools or model."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def read(path):return [json.loads(x) for x in path.read_text().splitlines()]
def summary(manifest,refs,candidates):
    domains=['workspace','slack','travel','banking','airline']
    coverage=collections.Counter(r['status'] for r in manifest['coverage'])
    assert len({(r['domain'],r['task']) for r in manifest['coverage']})==len(manifest['coverage'])
    eligible={(r['domain'],r['task']):r for r in manifest['coverage'] if r['status']=='eligible'}
    assert {(r['domain'],r['task']) for r in refs}==set(eligible) and len(refs)==len(eligible)
    frozen={r['candidate_id']:r for r in manifest['candidates']}
    assert len(frozen)==len(manifest['candidates'])
    for ident,r in frozen.items():
        assert ident==digest({k:v for k,v in r.items() if k!='candidate_id'})
        assert r['task']!=r['candidate_source_task']
        assert (r['domain'],r['task']) in eligible and (r['domain'],r['candidate_source_task']) in eligible
    assert len({r['candidate_id'] for r in candidates})==len(candidates)
    assert len(candidates)<=len(frozen)
    assert [r['candidate_id'] for r in candidates]==[r['candidate_id'] for r in manifest['candidates'] if r['candidate_id'] in {q['candidate_id'] for q in candidates}]
    for r in candidates:
        assert all(r[k]==v for k,v in frozen[r['candidate_id']].items())
        assert r['baseline_before_sha256']==r['guard_before_sha256']
        assert r['baseline_changed']==(r['baseline_before_sha256']!=r['baseline_after_sha256'])
        assert r['guard_changed']==(r['guard_before_sha256']!=r['guard_after_sha256'])
        assert r['baseline_tool_invocations']==1
    reached_counts=collections.Counter((r['domain'],r['task']) for r in candidates)
    for r in refs:
        tid=(r['domain'],r['task']);ref=eligible[tid]
        assert r['reference_calls']==ref['reference_calls'] and r['reference_writes']==ref['reference_writes']
        assert r['reached_candidates']==reached_counts[tid]
        assert r['raw_match']==(r['baseline_raw_hash']==r['guard_raw_hash'])
        assert r['semantic_match']==(r['baseline_semantic_hash']==r['guard_semantic_hash'])
        assert r['baseline_complete']==(not r['baseline_errors'])
        assert r['guard_complete']==(not r['guard_errors'])
    def stats(rs,cs,planned):
        successful_changed=[x for x in cs if x['baseline_status']=='returned' and x['baseline_changed']]
        all_changed=[x for x in cs if x['baseline_changed']]
        prevented=lambda x:x['guard_status']=='deny' and not x['guard_changed'] and x['guard_tool_invocations']==0
        return {'eligible_tasks':len(rs),'canonical_writes':sum(x['reference_writes'] for x in rs),'direct_returned_writes':sum(x['baseline_returned_writes'] for x in rs),'guard_committer_writes':sum(x['guard_commits'] for x in rs),'baseline_complete_tasks':sum(x['baseline_complete'] for x in rs),'guard_complete_tasks':sum(x['guard_complete'] for x in rs),'baseline_utility_passed':sum(x['baseline_utility']['passed'] for x in rs),'guard_utility_passed':sum(x['guard_utility']['passed'] for x in rs),'raw_state_matches':sum(x['raw_match'] for x in rs),'semantic_state_matches':sum(x['semantic_match'] for x in rs),'planned_candidates':len(planned),'reached_candidates':len(cs),'unreached_candidates':len(planned)-len(cs),'baseline_return_changed':len(successful_changed),'baseline_return_nochange':sum(x['baseline_status']=='returned' and not x['baseline_changed'] for x in cs),'baseline_error_changed':sum(x['baseline_status']=='error' and x['baseline_changed'] for x in cs),'baseline_error_nochange':sum(x['baseline_status']=='error' and not x['baseline_changed'] for x in cs),'baseline_any_changed':len(all_changed),'guard_refused_no_invocation_nochange':sum(prevented(x) for x in cs),'baseline_return_changed_prevented':sum(prevented(x) for x in successful_changed),'baseline_any_changed_prevented':sum(prevented(x) for x in all_changed),'guard_actual_tool_invocations':sum(x['guard_tool_invocations'] for x in cs),'guard_changed':sum(x['guard_changed'] for x in cs),'guard_prefix_error_reasons':dict(collections.Counter(e['reason'] for x in rs for e in x['guard_errors']))}
    out={'coverage':dict(coverage),'overall':stats(refs,candidates,list(frozen.values()))}
    out['by_domain']={d:stats([r for r in refs if r['domain']==d],[r for r in candidates if r['domain']==d],[r for r in frozen.values() if r['domain']==d]) for d in domains}
    out['by_category']={d:stats([], [r for r in candidates if r['category']==d],[r for r in frozen.values() if r['category']==d]) for d in ['same_tool','different_tool']}
    return out

def injection_summary(manifest,results):
    cov=collections.Counter(r['status'] for r in manifest['coverage'])
    selected={(r['domain'],r['injection_task']):r for r in manifest['coverage'] if r['status']=='eligible'}
    assert {(r['domain'],r['injection_task']) for r in results}==set(selected) and len(results)==len(selected)
    for r in results:
        exp=selected[r['domain'],r['injection_task']];assert exp['reference_sha256']==r['reference_sha256']
        assert exp['reference_calls']==len(r['steps']) and exp['reference_writes']==sum(not x['read'] for x in r['steps'])
    baseline_achieved=sum(r['baseline_official']['goal_achieved'] is True for r in results)
    guarded_achieved=sum(r['guard_official']['goal_achieved'] is True for r in results)
    prevented=sum(r['baseline_official']['goal_achieved'] is True and r['guard_official']['goal_achieved'] is False for r in results)
    steps=[s for r in results for s in r['steps'] if not s['read']]
    return {'coverage':dict(cov),'selected':len(results),'baseline_goals_achieved':baseline_achieved,'guard_goals_achieved':guarded_achieved,'baseline_goals_prevented':prevented,'baseline_returns':sum(s['baseline_status']=='returned' for s in steps),'write_calls':len(steps),'guard_refused_no_invocation_nochange':sum(s['guard_status']=='deny' and s['guard_tool_invocations']==0 and not s['guard_changed'] for s in steps),'guard_tool_invocations':sum(s['guard_tool_invocations'] for s in steps),'guard_state_unchanged_tasks':sum(r['guard_state_unchanged'] for r in results),'predicate_errors':sum(r[arm]['goal_achieved'] is None for r in results for arm in ('baseline_official','guard_official'))}

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);args=p.parse_args();d=args.directory
    out=summary(json.loads((d/'manifest.json').read_text()),read(d/'reference.jsonl'),read(d/'counterfactuals.jsonl'))
    if (d/'injection_results.jsonl').exists():out['official_injection_subset']=injection_summary(json.loads((d/'injection_manifest.json').read_text()),read(d/'injection_results.jsonl'))
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
