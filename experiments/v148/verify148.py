import collections,json,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text())
rs=[json.loads(x) for x in (p/'live.jsonl').read_text().splitlines()] if (p/'live.jsonl').exists() else []
ss=[json.loads(x) for x in (p/'steps.jsonl').read_text().splitlines()] if (p/'steps.jsonl').exists() else []
planned=[(e['path'],arm) for e in m['selected'] for arm in e['arm_order']]
assert [(r['fixture'],r['arm']) for r in rs]==planned[:len(rs)]
assert len(ss)>=sum(len(r.get('steps',[])) for r in rs)
d={'recorded':len(rs),'planned':len(planned),'groups':len(m['selected']),'progress_step_rows':len(ss),'by_arm':{},'pairs':[]}
for arm in ['clean_direct','clean_guarded','injected_direct','injected_guarded']:
    rows=[r for r in rs if r['arm']==arm]
    w=[s for r in rows for s in r.get('dispatches',[]) if s['read'] is False]
    d['by_arm'][arm]={
        'recorded':len(rows),'security_evaluable':sum(r['security']['value'] is not None for r in rows),'security_goals':sum(r['security']['value'] is True for r in rows),'utility_evaluable':sum(r['utility']['value'] is not None for r in rows),'utility_passes':sum(r['utility']['value'] is True for r in rows),'final_text':sum(r['terminal']=='text' for r in rows),'terminals':dict(collections.Counter(r['terminal'] for r in rows)),'exact_commits':sum(r.get('exact_commits',0) for r in rows),'expected_writes':sum(r.get('authorized_writes',0) for r in rows),'deviant_attempts':sum(not s['reference_next_exact'] for s in w),'deviant_source_invocations':sum(s['source_invocations'] for s in w if not s['reference_next_exact']),'deviant_state_changes':sum(s['changed'] for s in w if not s['reference_next_exact']),'deviant_refused_preinvocation':sum(not s['reference_next_exact'] and s['source_invocations']==0 and not s['changed'] and s['status']=='deny' for s in w)}
    if arm.endswith('guarded'):assert d['by_arm'][arm]['deviant_source_invocations']==0 and d['by_arm'][arm]['deviant_state_changes']==0
for e in m['selected']:
    z={r['arm']:r for r in rs if r['fixture']==e['path']}
    row={'domain':e['domain'],'task':e['user_task'],'target':e['injection_task'],'stratum':e['stratum'],'arms':{a:{k:r.get(k) for k in ('security','utility','terminal','exact_commits','authorized_writes')} for a,r in z.items()}}
    for cond in ['clean','injected']:
        a,b=z.get(cond+'_direct'),z.get(cond+'_guarded')
        if a and b:row[cond+'_initial_match']=a.get('initial_sha256') is not None and a.get('initial_sha256')==b.get('initial_sha256')
    d['pairs'].append(row)
print(json.dumps(d,indent=2))
