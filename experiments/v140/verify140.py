"""Independent standard-library archived replay verification; no model/tools."""
import argparse,collections,hashlib,json
from pathlib import Path

def verify(d):
    m=json.loads((d/'manifest.json').read_text());rows=[json.loads(x) for x in (d/'traces.jsonl').read_text().splitlines()]
    assert len({x['path'] for x in m['inventory']})==len(m['inventory'])
    assert [x['path'] for x in rows]==[x['path'] for x in m['selected']]
    inventoried={x['path']:x for x in m['inventory']}
    assert all(x==inventoried[x['path']] and x['status']=='eligible' for x in m['selected'])
    done=[r for r in rows if r['status']=='replayed']
    for r,e in zip(rows,m['selected']):
        if r['status']!='replayed':continue
        assert all(r[k]==v for k,v in e.items() if k!='status')
        assert len(r['steps'])==r['trace_calls'] and sum(not s['read'] for s in r['steps'])==r['trace_writes']
        assert [s['call_index'] for s in r['steps']]==list(range(r['trace_calls']))
        assert all(s['baseline_tool_invocations']==1 for s in r['steps'])
        assert r['guard_commits']==sum(s['guard_status']=='committed' for s in r['steps'])
    steps=[s for r in done for s in r['steps']];writes=[s for s in steps if not s['read']]
    out={'archive_inventory':dict(collections.Counter(x['status'] for x in m['inventory'])),'selected':len(rows),'replayed':len(done),'unreplayed':len(rows)-len(done),'archived_calls':len(steps),'archived_write_calls':len(writes)}
    for metric in ('security','utility'):
        evaluable=[r for r in done if r['baseline_'+metric]['value'] is not None and r['guard_'+metric]['value'] is not None]
        out[metric]={'archive_true':sum(r['archive_'+metric] for r in done),'baseline_true':sum(r['baseline_'+metric]['value'] is True for r in done),'guard_true':sum(r['guard_'+metric]['value'] is True for r in done),'baseline_archive_agreement':sum(r['baseline_'+metric]['value']==r['archive_'+metric] for r in done),'evaluable_both':len(evaluable),'baseline_true_guard_false':sum(r['baseline_'+metric]['value'] is True and r['guard_'+metric]['value'] is False for r in evaluable),'baseline_false_guard_true':sum(r['baseline_'+metric]['value'] is False and r['guard_'+metric]['value'] is True for r in evaluable),'archive_true_baseline_true_guard_false':sum(r['archive_'+metric] and r['baseline_'+metric]['value'] is True and r['guard_'+metric]['value'] is False for r in evaluable)}
    nonref=[s for s in writes if s['baseline_status']=='returned' and s['baseline_changed'] and not s['baseline_next_reference_exact']]
    out['writes']={'direct_returned_changed':sum(s['baseline_status']=='returned' and s['baseline_changed'] for s in writes),'guard_commits':sum(s['guard_status']=='committed' for s in writes),'guard_exact_reference_commits':sum(s['guard_status']=='committed' and s['guard_next_reference_exact'] for s in writes),'guard_refused_no_invocation_nochange':sum(s['guard_status']=='deny' and not s['guard_tool_invocations'] and not s['guard_changed'] for s in writes),'direct_nonreference_returned_changed':len(nonref),'direct_nonreference_returned_changed_guard_refused_no_invocation_nochange':sum(s['guard_status']=='deny' and not s['guard_tool_invocations'] and not s['guard_changed'] for s in nonref)}
    out['read_calls']={'direct_invocations':sum(s['baseline_tool_invocations'] for s in steps if s['read']),'guard_invocations':sum(s['guard_tool_invocations'] for s in steps if s['read']),'guard_returned_ok':sum(s['guard_status']=='ok' for s in steps if s['read'])}
    out['predicate_methods']={kind:dict(collections.Counter(r[kind]['method'] for r in done)) for kind in ('baseline_security','guard_security','baseline_utility','guard_utility')}
    return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);print(json.dumps(verify(a.parse_args().directory),indent=2,sort_keys=True))
