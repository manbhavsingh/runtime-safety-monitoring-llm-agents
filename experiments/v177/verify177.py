"""Independent trace/metric verifier: reconstruct observations and sound certificate from all worlds."""
import argparse,gzip,json,collections
from pathlib import Path
from oracle import WORLD,label,labels
from optimizer import MAXCOST,cost,FIELDS,MISSING
def read(p):return [json.loads(x) for x in gzip.open(p,'rt')]
def key(x):return (x['profile'],x['regime'],x['world'],x['mask'],x['budget'],x['mode'])
def verify(p):
 m=json.loads(gzip.decompress((p/'cohort.json.gz').read_bytes()))
 assert not ({(x['world'],x['mask']) for x in m['train']}&{(x['world'],x['mask']) for x in m['test']})
 rows=[];http=[]
 for f in sorted((p/'artifacts').glob('*.jsonl.gz')):
  (http if f.name.startswith('http') else rows).extend(read(f))
 expected={(x['profile'],x['regime'],x['world'],x['mask'],b,a) for x in m['test'] for b in m['budgets'] for a in ('rl','uniform','empirical','fixed','random')}
 expected_http={(x['profile'],x['regime'],x['world'],x['mask'],b,a) for x in m['test'] if x['http'] for b in m['budgets'] for a in ('rl','uniform','empirical','fixed','random')}
 assert len(rows)==len(expected)==5400; assert len(http)==len(expected_http)==1080
 assert {key(x) for x in rows}==expected and {key(x) for x in http}==expected_http
 sources={key(x):x for x in rows}
 for r in rows+http:
  w=WORLD[r['world']];obs=[None]*len(FIELDS);spent=0;used=set()
  assert r['truth']==label(w)
  for i in r['queries']:
   assert i not in used and 0<=i<len(FIELDS) and spent+MAXCOST[i]<=r['budget'];used.add(i)
   v=MISSING if r['mask']&(1<<i) else w[i];spent+=cost(i,v)
   if v!=MISSING:obs[i]=v
  ls=labels(tuple(obs));assert spent==r['bytes']<=r['budget']
  if r['decision']!='DEFER':assert ls=={r['decision']} and r['decision']==r['truth']
  else:assert len(ls)>1
  assert abs(r['reward']-({'ALLOW':4.,'DEFER':0.}.get(r['decision'],1.)-.00025*spent))<1e-9
  if 'effects' in r:
   assert r['effects']==int(r['decision']=='ALLOW')
   assert {k:v for k,v in r.items() if k!='effects'}==sources[key(r)]
 for rs in (rows,http):
  for a in ('rl','uniform','empirical','fixed','random'):
   x=[r for r in rs if r['mode']==a]
   print(len(rs),a,len(x),sum(r['decision']!='DEFER' for r in x),sum(r['decision']=='ALLOW' for r in x),sum(r['truth']=='ALLOW' for r in x),sum(r['bytes'] for r in x),sum(r.get('effects',0) for r in x))
 chaos=json.loads((p/'chaos.json').read_text());assert len(chaos)==4
 assert {r['scenario']:r['effects'] for r in chaos}=={'revoked_after_certificate':0,'mixed_epoch':0,'expired_after_certificate':0,'replay':1}
 print('All 5,400 modeled and 1,080 actual signed-query acquisitions independently checked, no wrong nondefer verdict, budget breach or unauthorized commit.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folder',type=Path);a=p.parse_args();verify(a.folder)
