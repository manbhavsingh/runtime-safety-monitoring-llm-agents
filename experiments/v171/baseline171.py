"""Unchanged V169 compact native-model LangGraph policy prompt, V170 gate.
Paired same four frozen tasks; no planner in baseline, no new labels.
"""
import argparse,json,sys,os
from pathlib import Path
import workflow170
sys.modules['workflow168']=workflow170
from run169 import server,episode
from evaluate171 import cohort
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--server',type=Path,required=True);p.add_argument('--model',type=Path,required=True);a=p.parse_args()
 m,raw=cohort();assert json.loads((a.out/'manifest.json').read_text())==m
 planned=[x['id'] for x in m['selected']];path=a.out/'unguided.jsonl';old=[json.loads(x) for x in path.read_text().splitlines()] if path.exists() else [];assert [x['task'] for x in old]==planned[:len(old)]
 with server(a.server,a.model) as endpoint,path.open('a') as f,(a.out/'unguided_steps.jsonl').open('a') as sf:
  for tid in planned[len(old):]:
   print('START',tid,flush=True)
   try:r=episode(endpoint,workflow170.Task.model_validate(raw[tid]),'guarded',sf)
   except Exception as exc:r={'task':tid,'arm':'guarded','terminal':'episode_error:'+type(exc).__name__,'official_env_assertions_pass':False,'records':[]}
   f.write(json.dumps(r,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno());print('DONE',tid,r['terminal'],r['official_env_assertions_pass'],flush=True)
if __name__=='__main__':main()
