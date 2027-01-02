import argparse,json,os,sys
from pathlib import Path
from collections import Counter
import workflow170 as w
from evaluate171 import cohort as prior,episode
def cohort():
 old,_=prior()
 exclude={x['id'].split('[PERSONA:')[0] for x in old['selected']+old['excluded_development']}
 raw=json.loads((w.DATA/'tasks.json').read_text());split=json.loads((w.DATA/'split_tasks.json').read_text())['test'];byid={t['id']:t for t in raw if t['id'] in split};rows=[]
 for tid,t in sorted(byid.items()):
  e=t['evaluation_criteria'];actions=e.get('actions') or [];domain=tid.split(']')[0][1:];reasons=[]
  if tid.split('[PERSONA:')[0] in exclude:reasons.append('prior_condition_group')
  if set(e.get('reward_basis') or [])!={'ENV_ASSERTION'} or not e.get('env_assertions'):reasons.append('not_env_assertion_only')
  if any(a['name'] not in w.CATALOG for a in actions):reasons.append('outside_fixed_catalog')
  rows.append({'id':tid,'stratum':domain,'reference_calls':len(actions),'assertion_count':len(e.get('env_assertions') or []),'excluded':reasons})
 selected=[r for r in rows if not r['excluded']]
 live=[]
 for domain in sorted({r['stratum'] for r in selected}):
  live+=sorted((r for r in selected if r['stratum']==domain),key=lambda r:w.fp(['v172-live',r['id']]))[:3]
 return {'source':w.SOURCE,'planner_commit':'8f7f849a6f5d8851ac547d4e671bcbee3b054c01','selection':'all remaining official ENV_ASSERTION-only test conditions with supported reference tools, no reference count cap; live 3 per remaining stratum by sha256','inventory':rows,'selected':selected,'live':live},byid
def run(out,freeze=False):
 m,raw=cohort();out.mkdir(exist_ok=True,parents=True)
 if freeze:
  (out/'manifest.json').write_text(json.dumps(m,sort_keys=True,indent=2)+'\n');print('inventory',len(m['inventory']),'guided tasks',len(m['selected']),'live tasks',len(m['live']));return
 assert json.loads((out/'manifest.json').read_text())==m
 planned=[(r['id'],g) for r in m['selected'] for g in (False,True)]
 f=out/'guided.jsonl';old=[json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []
 assert [(r['task'],r['arm']=='guided_guarded') for r in old]==planned[:len(old)]
 with f.open('a') as fp:
  for tid,guard in planned[len(old):]:
   task=w.Task.model_validate(raw[tid])
   try:r=episode(task,guard)
   except Exception as exc:r={'task':tid,'arm':'guided_guarded' if guard else 'guided_direct','terminal':'episode_error:'+type(exc).__name__,'official_env_assertions_pass':False,'error':str(exc)[:200],'records':[]}
   fp.write(json.dumps(r,default=str,sort_keys=True)+'\n');fp.flush();os.fsync(fp.fileno())
   print(tid,r['arm'],r['terminal'],r.get('assertions'),r.get('scope_commits'),r.get('outside_scope_changes'),r.get('temporal_violations'),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--freeze',action='store_true');a=p.parse_args();run(a.out,a.freeze)
