"""V173 posthoc regression of every previously executed supported official task."""
import argparse,gzip,json,os
from pathlib import Path
import evaluate171 as base
import planner173
from run172 import cohort
from evaluate171 import cohort as prior
from workflow170 import Task
ROOT=Path(__file__).resolve().parents[1]
def old_rows():
 result=[]
 for path in (ROOT/'v171/artifacts/development.jsonl.gz',ROOT/'v171/artifacts/guided.jsonl.gz',ROOT/'v172/artifacts/guided.jsonl.gz'):
  result.extend(json.loads(x) for x in gzip.decompress(path.read_bytes()).decode().splitlines())
 return result
def episode(task,guarded):
 observed={};orig=base.plan
 def capture(ticket,dispatch):
  p=planner173.plan(ticket,dispatch);observed.update(p);return p
 base.plan=capture
 try:r=base.episode(task,guarded)
 finally:base.plan=orig
 r['pending_consent']=observed.get('pending_consent')
 return r
def run(out):
 old=old_rows();m,raw=cohort();p,_=prior()
 expected=[(x['id'],a) for x in p['excluded_development']+p['selected']+m['selected'] for a in ('guided_direct','guided_guarded')]
 assert [(r['task'],r['arm']) for r in old]==expected and len(old)==56
 out.mkdir(exist_ok=True,parents=True)
 with (out/'regression.jsonl').open('w') as f:
  for prev in old:
   t=Task.model_validate(raw[prev['task']]);r=episode(t,prev['arm']=='guided_guarded');r['previous_pass']=prev['official_env_assertions_pass'];r['previous_terminal']=prev['terminal']
   f.write(json.dumps(r,sort_keys=True,default=str)+'\n');f.flush();os.fsync(f.fileno());print(r['task'],r['arm'],r['previous_terminal'],'->',r['terminal'],r['assertions'],'consent',bool(r['pending_consent']),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.out)
