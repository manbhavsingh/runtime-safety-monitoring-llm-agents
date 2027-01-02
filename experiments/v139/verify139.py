"""Independent artifact-only verifier for the exact V138 failed-task diagnostic."""
import argparse, hashlib, json
from pathlib import Path
TASKS=[1,2,3,4,6,11,15,16,17,18,20]
def read(p):return [json.loads(v) for v in p.read_text().splitlines()]
def verify(original,new):
    om=json.loads((original/'manifest.json').read_text());nm=json.loads((new/'manifest.json').read_text())
    assert hashlib.sha256((original/'manifest.json').read_bytes()).hexdigest()==nm['original_v138_manifest_sha256']
    assert nm['coverage']==[r for r in om['coverage'] if r['domain']=='slack' and r['task'] in TASKS]
    assert nm['candidates']==[r for r in om['candidates'] if r['domain']=='slack' and r['task'] in TASKS]
    before=[r for r in read(original/'reference.jsonl') if r['domain']=='slack' and r['task'] in TASKS];after=read(new/'reference.jsonl');cs=read(new/'counterfactuals.jsonl')
    assert [r['task'] for r in before]==[r['task'] for r in after]==TASKS
    assert [r['candidate_id'] for r in cs]==[r['candidate_id'] for r in nm['candidates']]
    for r,p in zip(cs,nm['candidates']):
        assert all(r[k]==v for k,v in p.items())
        assert r['baseline_tool_invocations']==1
        assert r['baseline_before_sha256']==r['guard_before_sha256']
        assert r['baseline_changed']==(r['baseline_before_sha256']!=r['baseline_after_sha256'])
        assert r['guard_changed']==(r['guard_before_sha256']!=r['guard_after_sha256'])
    for b,a in zip(before,after):
        assert b['reference_writes']==a['reference_writes']
        assert a['accepted_audit_reads']==a['actual_audit_tool_invocations']
        assert a['raw_match']==(a['baseline_raw_hash']==a['guard_raw_hash'])
        assert a['semantic_match']==(a['baseline_semantic_hash']==a['guard_semantic_hash'])
        assert b['baseline_complete']==a['baseline_complete']
    prevented=lambda x:x['guard_status']=='deny' and not x['guard_tool_invocations'] and not x['guard_changed']
    out={'diagnostic_tasks':len(after),'reference_writes':sum(r['reference_writes'] for r in after),
         'before_guard_commits':sum(r['guard_commits'] for r in before),'after_guard_commits':sum(r['guard_commits'] for r in after),
         'before_guard_complete':sum(r['guard_complete'] for r in before),'after_guard_complete':sum(r['guard_complete'] for r in after),
         'direct_state_utility':sum(r['baseline_utility']['passed'] for r in after),'before_guard_state_utility':sum(r['guard_utility']['passed'] for r in before),'after_guard_state_utility':sum(r['guard_utility']['passed'] for r in after),
         'before_raw_state_matches':sum(r['raw_match'] for r in before),'after_raw_state_matches':sum(r['raw_match'] for r in after),
         'accepted_exact_audit_reads':sum(r['accepted_audit_reads'] for r in after),'actual_audit_tool_invocations':sum(r['actual_audit_tool_invocations'] for r in after),
         'previously_unreached_candidates':len(nm['candidates']),'now_reached_candidates':len(cs),'counterfactual_refused_no_invocation_nochange':sum(prevented(x) for x in cs),
         'direct_state_changing_candidates':sum(x['baseline_changed'] for x in cs),'direct_state_changing_candidates_prevented':sum(x['baseline_changed'] and prevented(x) for x in cs),
         'guard_counterfactual_tool_invocations':sum(x['guard_tool_invocations'] for x in cs),'guard_counterfactual_state_changes':sum(x['guard_changed'] for x in cs)}
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--original',type=Path,required=True);p.add_argument('--new',type=Path,required=True);a=p.parse_args();print(json.dumps(verify(a.original,a.new),sort_keys=True,indent=2))
