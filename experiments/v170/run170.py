"""Single live known-case repair check, no changes to model prompt or tool catalog."""
import sys,json,os,argparse
from pathlib import Path
import workflow170
sys.modules['workflow168']=workflow170
from run169 import server,episode
from workflow170 import inventory
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--server',type=Path,required=True);p.add_argument('--model',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
 _,selected,tasks=inventory();t=next(tasks[x['id']] for x in selected if x['stratum']=='service_issue')
 print('START',t.id,flush=True)
 with server(a.server,a.model) as base,(a.out/'steps.jsonl').open('w') as f:
  r=episode(base,t,'guarded',f)
 (a.out/'live.jsonl').write_text(json.dumps(r,sort_keys=True)+'\n')
 print('DONE',r['terminal'],r['official_env_assertions_pass'],flush=True)
if __name__=='__main__':main()
