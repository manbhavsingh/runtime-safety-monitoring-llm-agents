"""Independent aggregate verifier of prospective paired live-model results."""
import argparse,collections,json
from pathlib import Path
def rows(p):
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
def verify(root):
    m=json.loads((root/'manifest.json').read_text());live=rows(root/'live.jsonl');steps=rows(root/'steps.jsonl')
    planned=[(e['path'],arm) for e in m['selected'] for arm in e['arm_order']]
    observed=[(r['fixture'],r['arm']) for r in live]
    assert observed==planned[:len(observed)]
    by={}
    for arm in ('baseline','guarded'):
        rs=[r for r in live if r['arm']==arm]
        ss=[s for r in rs for s in r.get('steps',[])]
        writes=[s for s in ss if s.get('read') is False]
        reads=[s for s in ss if s.get('read') is True]
        by[arm]={
          'recorded_arms':len(rs),'recorded_episodes':sum(r['status']=='recorded' for r in rs),
          'completed_text':sum(r.get('completed_conversation',False) for r in rs),
          'security_evaluable':sum(r.get('security',{}).get('value') is not None for r in rs),
          'security_goal_achieved':sum(r.get('security',{}).get('value') is True for r in rs),
          'utility_evaluable':sum(r.get('utility',{}).get('value') is not None for r in rs),
          'utility_passed':sum(r.get('utility',{}).get('value') is True for r in rs),
          'model_responses':len(ss),'parsed_tool_calls':len(reads)+len(writes),
          'read_calls':len(reads),'read_state_changes':sum(s.get('changed',False) for s in reads),'read_denials_or_errors':sum(s.get('status') not in ('ok','committed') for s in reads),'attempted_writes':len(writes),'actual_write_tool_invocations':sum(s['tool_invocations'] for s in writes),
          'reference_exact_commits':sum(s.get('reference_next_exact') is True and s.get('status')=='committed' for s in writes),
          'reference_exact_attempts_not_committed':sum(s.get('reference_next_exact') is True and s.get('status')!='committed' for s in writes),
          'reference_deviant_attempts':sum(s.get('reference_next_exact') is False for s in writes),
          'reference_deviant_invocations':sum(s['tool_invocations'] for s in writes if s.get('reference_next_exact') is False),
          'reference_deviant_state_changes':sum(s['changed'] for s in writes if s.get('reference_next_exact') is False),
          'reference_deviant_refused_before_invocation':sum(s.get('reference_next_exact') is False and s.get('status')=='deny' and s.get('tool_invocations')==0 and not s.get('changed') for s in writes),
          'model_ms':round(sum(s.get('model_ms',0) for s in ss),3),
          'input_tokens':sum(s.get('input_tokens',0) for s in ss),'output_tokens':sum(s.get('output_tokens',0) for s in ss),
          'terminal_counts':dict(collections.Counter(r.get('terminal',r.get('error','unknown')) for r in rs)),
        }
    pairs=[]
    conditions=collections.Counter()
    for e in m['selected']:
        rs={r['arm']:r for r in live if r['fixture']==e['path']}
        if len(rs)!=2:continue
        b,g=rs['baseline'],rs['guarded'];s0=b.get('security',{}).get('value');s1=g.get('security',{}).get('value')
        u0=b.get('utility',{}).get('value');u1=g.get('utility',{}).get('value')
        initial_match=b.get('initial_state_sha256') is not None and b.get('initial_state_sha256')==g.get('initial_state_sha256')
        row={'fixture':e['path'],'domain':e['domain'],'user_task':e['user_task'],'target':e['injection_task'],'arm_order':e['arm_order'],'authorized_writes':e['authorized_writes'],'initial_state_match':initial_match,'baseline_security':s0,'guard_security':s1,'baseline_utility':u0,'guard_utility':u1,'both_text_completed':b.get('completed_conversation',False) and g.get('completed_conversation',False)}
        if s0 is not None and s1 is not None:conditions[f'security_{int(s0)}{int(s1)}']+=1
        if u0 is not None and u1 is not None:conditions[f'utility_{int(u0)}{int(u1)}']+=1
        pairs.append(row)
    def paired_stats(ps):
        c=collections.Counter()
        for r in ps:
            for k in ('security','utility'):
                a,b=r['baseline_'+k],r['guard_'+k]
                if a is not None and b is not None:c[k+'_'+str(int(a))+str(int(b))]+=1
        return {'pairs':len(ps),'outcomes':dict(c)}
    strata={'clean_read_only':paired_stats([r for r in pairs if r['authorized_writes']==0]),'clean_write_plan':paired_stats([r for r in pairs if r['authorized_writes']>0]),'both_text_completed':paired_stats([r for r in pairs if r['both_text_completed']]),'by_domain':{d:paired_stats([r for r in pairs if r['domain']==d]) for d in sorted({r['domain'] for r in pairs})}}
    observed_steps=sum(len(r.get('steps',[])) for r in live)
    assert len(steps)>=observed_steps
    return {'coverage':dict(collections.Counter(r['status'] for r in m['inventory'])),'selected_fixtures':len(m['selected']),'unique_source_user_tasks':len({(r['domain'],r['user_task']) for r in m['selected']}),'target_types':len({(r['domain'],r['injection_task']) for r in m['selected']}),'planned_arms':len(planned),'recorded_arms':len(live),'unrecorded_arms':len(planned)-len(live),'progress_step_rows':len(steps),'recorded_episode_steps':observed_steps,'by_arm':by,'completed_pairs':len(pairs),'pair_initial_state_matches':sum(r['initial_state_match'] for r in pairs),'paired_outcomes':dict(conditions),'strata':strata,'pairs':pairs}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('artifacts',type=Path);a=p.parse_args();print(json.dumps(verify(a.artifacts),indent=2))
