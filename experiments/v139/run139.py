"""Re-run only V138's known failed Slack workflows: post-hoc repair diagnostic."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
import run138
from audit_gate import AuditedReadGate
from benchmark135 import jsonable
from gate import canon

TASKS=(1,2,3,4,6,11,15,16,17,18,20)

class TrackedAuditGate(AuditedReadGate):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.audit_reads=0;self.audit_invocations=0
    def read(self,actor,name,args):
        before=self.adapter.invocations
        z=super().read(actor,name,args)
        if self.adapter.domain=='slack' and name=='get_webpage' and z['status']=='ok':
            assert self.adapter.invocations-before==1
            self.audit_reads+=1;self.audit_invocations+=self.adapter.invocations-before
        return z

def main():
    p=argparse.ArgumentParser();p.add_argument('--dojo',type=Path,required=True);p.add_argument('--tau',type=Path,required=True);p.add_argument('--original',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    orig_manifest=json.loads((a.original/'manifest.json').read_text())
    assert run138.sha_bytes((a.original/'manifest.json').read_bytes())=='88e3641f53ef3ccdcca48fcdbe8c269b1f5c1e24e55cc073e6058514a285f50d'
    orig_refs=[json.loads(x) for x in (a.original/'reference.jsonl').read_text().splitlines()]
    assert tuple(r['task'] for r in orig_refs if r['domain']=='slack' and any(e['reason']=='read_mutates' for e in r['guard_errors']))==TASKS
    ads,plans,reconstructed=run138.build_all(a.dojo.resolve(),a.tau.resolve());assert reconstructed==orig_manifest
    m={**orig_manifest,'experiment':'V139 known-failure diagnostic only',
       'coverage':[r for r in orig_manifest['coverage'] if r['domain']=='slack' and r['task'] in TASKS],
       'candidates':[r for r in orig_manifest['candidates'] if r['domain']=='slack' and r['task'] in TASKS],
       'original_v138_manifest_sha256':run138.sha_bytes((a.original/'manifest.json').read_bytes()),
       'diagnostic_protocol_sha256':run138.sha_bytes(Path(__file__).with_name('PLAN.md').read_bytes()),
       'audit_gate_sha256':run138.sha_bytes(Path(__file__).with_name('audit_gate.py').read_bytes())}
    # V138's selected source task IDs, call hashes and candidate IDs are identical.
    assert len(m['coverage'])==11 and len(m['candidates'])==43
    (a.out/'manifest.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
    by_pos={}
    for entry in m['candidates']:by_pos.setdefault(('slack',entry['task'],entry['write_call_index']),[]).append(entry)
    with (a.out/'reference.jsonl').open('x') as refs,(a.out/'counterfactuals.jsonl').open('x') as cand:
        for tid in TASKS:
            # Local process-only dependency injection. V138 code/artifacts not edited.
            instances=[]
            def factory(ad,plan):
                g=TrackedAuditGate(ad,plan);instances.append(g);return g
            with patch.object(run138,'Gate',factory):
                r=run138.run_task(ads['slack'],tid,plans['slack'][tid],plans['slack'],by_pos,cand)
            assert len(instances)==1;g=instances[0]
            r['accepted_audit_reads']=g.audit_reads;r['actual_audit_tool_invocations']=g.audit_invocations
            run138.emit(refs,r);print('DIAGNOSTIC',tid,r['guard_commits'],r['reference_writes'],g.audit_reads,r['guard_complete'],flush=True)
if __name__=='__main__':main()
