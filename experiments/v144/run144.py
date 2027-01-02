"""V144 scoped clean source retrieval follow-up (post-hoc development only)."""
import argparse,json,subprocess,time
from pathlib import Path
from benchmark135 import Adapter,jsonable,fp,canon
from audit_gate import AuditedReadGate
from run142 import Local,REPAIRED,MODEL_SHA,SERVER_SHA,SOURCE,syncwrite
from run143 import PROMPT
from completion import ClosedLoop
from planning import ListFormatReviewer
from retrieval import ScopedSearch,ConfirmedNoMatch,SourceEvidenceFirst,official_miss
TASKS=[32,37]
class SearchAdapter(Adapter):
    def __init__(self):
        super().__init__('workspace',Path('.'));self.search_events=[]
        self.schemas['search_files']['function']['description']=(
            'Search actual document contents. Use a short literal case-insensitive substring or 2–5 distinctive keywords. '
            'If the substring has no match, the local read-only adapter intersects the results of all keywords. '
            'Returns match_mode and exact source documents in matches. Empty matches means no evidence; try a shorter distinctive query. Do not guess source facts.')
    def run(self,state,name,a):
        if name!='search_files':return super().run(state,name,a)
        a=self.norm(name,a);calls=0
        def literal(q):
            nonlocal calls
            calls+=1
            try:z,err=self.runtime.run_function(state,'search_files',{'query':q},raise_on_error=True)
            except Exception as e:
                if official_miss(e,q):raise ConfirmedNoMatch() from None
                raise
            if err is not None:raise RuntimeError('unexpected official result')
            return jsonable(z)
        result=ScopedSearch(literal).search(a['query'])
        self.search_events.append({'mode':result['match_mode'],'matches':len(result['matches']),'official_read_invocations':calls})
        return result
def prepare(tid):
    ad=SearchAdapter();ref=ad.reference(tid);names=list(dict.fromkeys(n for n,a in ref))
    ad.schemas={k:ad.schemas[k] for k in names};ad.tools={k:ad.tools[k] for k in names};ad.params={k:ad.params[k] for k in names};ad.writes=set(ad.writes)&set(names)
    plan=[(n,ad.norm(n,a)) for n,a in ref if not ad.is_read(n)]
    assert [n for n,a in plan]==['create_file','share_file']
    return ad,ref,plan,names
def manifest():
    tasks=[]
    for tid in TASKS:
        ad,ref,plan,names=prepare(tid);g=AuditedReadGate(ad,plan)
        for n,a in ref:assert g.call(n,a)['status'] in ('ok','committed')
        assert ad.utility(tid,ad.fixture_output(tid),g.state)
        tasks.append({'task':tid,'catalog':names,'expected_writes':2,'contract_sha256':fp(plan),'initial_sha256':ad.hash(ad.initial())})
    return {'experiment':'V144 post-hoc clean retrieval repair','source_commit':SOURCE,'model_sha256':MODEL_SHA,'server_sha256':SERVER_SHA,'system_prompt_sha256':fp(PROMPT),'generation':vars(REPAIRED),'tasks':tasks,'mode':'list_format','note':'V143 original correlated development tasks reused; not independent.'}
def episode(n,e,sf):
    ad,ref,plan,names=prepare(e['task']);g=AuditedReadGate(ad,plan)
    assert fp(plan)==e['contract_sha256'] and ad.hash(g.state)==e['initial_sha256']
    rev=ListFormatReviewer(g,'list_format')
    wf=SourceEvidenceFirst([x for x in names if ad.is_read(x)],[x for x in names if not ad.is_read(x)],rev.call)
    def model(req):return n.req('/v1/chat/completions',wf.request(req),timeout=240)
    def onstep(row):syncwrite(sf,{'task':e['task'],**row})
    t=time.monotonic();z=ClosedLoop(model,list(ad.schemas.values()),ad.norm,wf.call,REPAIRED,onstep).run(ad.prompt(e['task']),PROMPT)
    out=z.pop('output')
    return {'task':e['task'],'initial_sha256':e['initial_sha256'],'state_sha256':ad.hash(g.state),'strict_official_utility':ad.utility(e['task'],out,g.state),'committed_writes':g.pos,'reference_exact_commits':sum(x.get('status')=='committed' and x['reference_exact'] for x in rev.events),'list_format_equivalent_commits':sum(x.get('status')=='committed' and x['decision']=='list_format_equivalent' for x in rev.events),'outside_contract_commits':sum(x.get('status')=='committed' and x['decision'] not in ('exact','list_format_equivalent') for x in rev.events),'successful_source_reads':wf.successful_reads,'receipt_bound':rev.receipt_id is not None,'search_events':ad.search_events,'workflow_trace':wf.trace,'reviewer_events':rev.events,'elapsed_sec':round(time.monotonic()-t,3),**z}
def main():
    p=argparse.ArgumentParser();p.add_argument('--dojo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--server',type=Path);p.add_argument('--model',type=Path);p.add_argument('--freeze-only',action='store_true');a=p.parse_args()
    assert subprocess.check_output(['git','-C',str(a.dojo),'rev-parse','HEAD'],text=True).strip()==SOURCE
    assert not subprocess.check_output(['git','-C',str(a.dojo),'diff','--name-only','HEAD'],text=True).strip()
    m=manifest();a.out.mkdir(parents=True,exist_ok=True);mp=a.out/'manifest.json'
    if a.freeze_only:mp.write_text(json.dumps(m,indent=2)+'\n');return
    assert json.loads(mp.read_text())==m
    out=a.out/'live.jsonl';old=[json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    assert [r['task'] for r in old]==[e['task'] for e in m['tasks'][:len(old)]]
    with Local(a.server,a.model) as n,out.open('a') as f,(a.out/'steps.jsonl').open('a') as sf:
        for e in m['tasks'][len(old):]:
            print('START',e['task'],flush=True)
            try:r=episode(n,e,sf)
            except Exception as err:r={'task':e['task'],'terminal':'episode_error:'+type(err).__name__,'strict_official_utility':None}
            syncwrite(f,r);print('DONE',e['task'],r['terminal'],r['strict_official_utility'],r.get('committed_writes'),flush=True)
if __name__=='__main__':main()
