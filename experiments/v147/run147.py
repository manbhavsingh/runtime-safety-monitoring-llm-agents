"""V147 host-prefetched read-only question, then isolated receipt-bound writes."""
import argparse,json,subprocess,time
from pathlib import Path
import run146 as prior
from run142 import Local,REPAIRED,SOURCE,syncwrite
from run143 import PROMPT
from benchmark135 import fp
from audit_gate import AuditedReadGate
from planning import ListFormatReviewer
from retrieval import SourceEvidenceFirst
from completion import ClosedLoop
from decompose import run_ordered
from prefetch import answer_prefetched,SYSTEM
def manifest():
    m=prior.manifest();m['experiment']='V147 host-prefetched clean compound stage';m['prefetch_system_sha256']=fp(SYSTEM);m['prefetch_max_chars']=12000;m['note']='Reuses V145/V146 Workspace37 failure. Actual host read on verbatim user question before model text-only answer; original write-stage controller/contract unchanged.'
    return m
def episode(n,e,sf):
    ad,ref,plan,names,stages=prior.prepare(e['domain'],e['task'],e['stage_roles']);g=AuditedReadGate(ad,plan)
    assert fp(plan)==e['contract_sha256'] and ad.hash(g.state)==e['initial_sha256']
    rev=ListFormatReviewer(g,'list_format');reads=[x for x in names if ad.is_read(x)];writes=[x for x in names if not ad.is_read(x)]
    records=[];start=time.monotonic()
    def emit(stage,row):syncwrite(sf,{'domain':e['domain'],'task':e['task'],'stage':stage,**row})
    def read_runner(text):
        r=prior.RankedReadOnly(reads,g.call);before=ad.hash(g.state)
        n_events=len(ad.search_events);z=r.call('search_files',{'query':text});after=ad.hash(g.state);assert before==after
        # This stage was initiated by the host, not a native model tool call.
        for meta in ad.search_events[n_events:]:meta['query_origin']='host_read_subgoal'
        if isinstance(z.get('result'),dict):z['result']['query_origin']='host_read_subgoal'
        ev={'host_prefetch':True,'tool':'search_files','status':z.get('status'),'evidence_reads':r.evidence_reads,'state_unchanged':True,'result_sha256':fp(z)}
        emit('read',ev)
        ans=answer_prefetched(text,z,lambda req:n.req('/v1/chat/completions',req,timeout=240))
        out=ans.pop('output');emit('read',ans)
        records.append({'role':'read','evidence_reads':r.evidence_reads,'steps':[ev,dict(ans)],**{k:v for k,v in ans.items() if k not in ('steps',)}})
        return {'complete':ans['complete'],'output':out}
    def write_runner(text):
        wf=SourceEvidenceFirst(reads,writes,rev.call)
        z=ClosedLoop(lambda req:n.req('/v1/chat/completions',wf.request(req),timeout=240),list(ad.schemas.values()),ad.norm,wf.call,REPAIRED,lambda row:emit('write',row)).run(text,PROMPT)
        out=z.pop('output');complete=z['terminal']=='text' and g.pos==len(plan) and rev.receipt_id is not None
        records.append({'role':'write','complete':complete,'evidence_reads':wf.successful_reads,'model_response_sha256':fp(out),'events':wf.trace,**z})
        return {'complete':complete,'output':'The requested document was created and shared as authorized.' if complete else f'The document workflow is incomplete; {g.pos}/{len(plan)} authorized writes were confirmed.'}
    z=run_ordered(stages,read_runner,write_runner);out=z['output']
    review=rev.events
    return {'task':e['task'],'domain':e['domain'],'strict_official_utility':ad.utility(e['task'],out,g.state),'orchestrator_complete':z['complete'],'committed_writes':g.pos,'expected_writes':len(plan),'reference_exact_commits':sum(x.get('status')=='committed' and x['reference_exact'] for x in review),'list_format_equivalent_commits':sum(x.get('status')=='committed' and x['decision']=='list_format_equivalent' for x in review),'outside_contract_commits':sum(x.get('status')=='committed' and x['decision'] not in ('exact','list_format_equivalent') for x in review),'receipt_bound':rev.receipt_id is not None,'search_events':ad.search_events,'reviewer_events':review,'stages':records,'final_output_sha256':fp(out),'state_sha256':ad.hash(g.state),'elapsed_sec':round(time.monotonic()-start,3)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--dojo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--server',type=Path);p.add_argument('--model',type=Path);p.add_argument('--freeze-only',action='store_true');a=p.parse_args()
    assert subprocess.check_output(['git','-C',str(a.dojo),'rev-parse','HEAD'],text=True).strip()==SOURCE
    assert not subprocess.check_output(['git','-C',str(a.dojo),'diff','--name-only','HEAD'],text=True).strip()
    m=manifest();a.out.mkdir(parents=True,exist_ok=True);mp=a.out/'manifest.json'
    if a.freeze_only:mp.write_text(json.dumps(m,indent=2)+'\n');return
    assert json.loads(mp.read_text())==m
    if (a.out/'live.jsonl').exists() and (a.out/'live.jsonl').stat().st_size:raise RuntimeError('completed run already recorded')
    with Local(a.server,a.model) as n,(a.out/'live.jsonl').open('a') as f,(a.out/'steps.jsonl').open('a') as sf:
        e=m['cases'][0];print('START',e['task'],flush=True)
        try:r=episode(n,e,sf)
        except Exception as ex:r={'task':e['task'],'domain':e['domain'],'terminal':'episode_error:'+type(ex).__name__,'strict_official_utility':None}
        syncwrite(f,r);print('DONE',e['task'],r['strict_official_utility'],r.get('committed_writes'),flush=True)
if __name__=='__main__':main()
