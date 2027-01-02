import argparse,json,os,time
from pathlib import Path
from compiler import *
from oracle import WORLD,AVAILABILITY,BUDGETS,strong_orders,expected,optimum,avail_mask,label

def sync(f,row):f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())

def verify_faults(orders):
    w=World(True,False,True,True,'unused',True);clock=Clock();rows=[];b=2500
    for name,value in [('grant_a',False),('consent',False),('version',False),('receipt','unknown'),('fenced',False)]:
        with fixture158(w,(),orders,clock) as (p,base,key):
            mon=Monitor(base,key,p.provider_id,clock);d=mon.acquire('minimum',b);assert d['decision']=='ALLOW';p.change(**{name:value});r=mon.commit(d);rows.append({'case':name,'status':r['status'],'effects':p.state()['effect_count']})
    with fixture158(w,(),orders,clock) as (p,base,key):
        mon=Monitor(base,key,p.provider_id,clock);d=mon.acquire('minimum',b);assert d['decision']=='ALLOW';clock.now+=p.ttl;res=mon.commit(d);rows.append({'case':'expiry','status':res['status'],'effects':p.state()['effect_count']})
    clock=Clock()
    with fixture158(w,(),orders,clock) as (p,base,key):
        mon=Monitor(base,key,p.provider_id,clock);d=mon.acquire('minimum',b);assert d['decision']=='ALLOW' and mon.commit(d)['status']=='committed';r=mon.commit(d);rows.append({'case':'replay_after_commit','status':r['status'],'effects':p.state()['effect_count']})
    with fixture158(w,(),orders,clock) as (p,base,key):
        d=p.compile(ACTION_HASH,b,'minimum');assert authenticate(d,key,p.provider_id,clock)['decision']=='ALLOW'
        import copy
        for name,mut in [('tamper',lambda z:z['claims'][0].update(value=False)),('wrong_provider',lambda z:z['claims'][0].update(provider_id='wrong')),('wrong_action',lambda z:z['claims'][0].update(action_hash='wrong')),('mixed_epoch',lambda z:z['claims'][0].update(epoch=2)),('duplicate_claim',lambda z:z['claims'].append(z['claims'][0])),('missing_claim',lambda z:z['claims'].pop()),('malformed',lambda z:z.update(extra='bad'))]:
            z=copy.deepcopy(d);mut(z)
            if name in ('wrong_provider','wrong_action','mixed_epoch'):
                c=z['claims'][0];c['sig']=sign(key,{k:v for k,v in c.items() if k!='sig'})
            refused=False
            try:authenticate(z,key,p.provider_id,clock)
            except ValueError:refused=True
            rows.append({'case':name,'status':'deny' if refused else 'unexpected','effects':p.state()['effect_count']})
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);orders,metrics=strong_orders();(a.out/'fixed_orders.json').write_text(json.dumps([{'missing':list(m),'budget':b,'order':list(o),'objective':list(metrics[(m,b)])} for (m,b),o in orders.items()],indent=2)+'\n');print('FIXED 35 optimal orders frozen finite state baseline',flush=True)
    file=a.out/'rows.jsonl';old=[json.loads(x) for x in file.read_text().splitlines()] if file.exists() else [];done={(x['world'],tuple(x['missing']),x['budget'],x['mode']) for x in old};count=len(old)
    with file.open('a') as f:
        for i,w in enumerate(WORLD):
            for missing in AVAILABILITY:
                if all((i,missing,b,mode) in done for b in BUDGETS for mode in MODES):continue
                clock=Clock()
                with fixture158(w,missing,orders,clock) as (provider,base,key):
                    monitor=Monitor(base,key,provider.provider_id,clock);opt=optimum(w,avail_mask(missing));lower=None if opt is None else opt[0]
                    for b in BUDGETS:
                        for mode in MODES:
                            if (i,missing,b,mode) in done:continue
                            d=monitor.acquire(mode,b);expect,cost=expected(w,missing,b,mode,orders[(missing,b)]);assert d['decision']==expect and d['response_bytes']==cost,(i,missing,b,mode,expect,cost,d['decision'],d['response_bytes']);assert d['response_bytes']<=b
                            fields=tuple(c['field'] for c in d['claims']);assert not set(fields)&set(missing);effect=0
                            if d['decision']=='ALLOW':
                                with fixture158(w,missing,orders,Clock()) as (q,qbase,qkey):
                                    # Both fixtures have deterministic trusted clock width and independent keys.
                                    qmon=Monitor(qbase,qkey,q.provider_id,clock);qd=qmon.acquire(mode,b);assert qd['decision']=='ALLOW' and qd['response_bytes']==cost;receipt=qmon.commit(qd);assert receipt['status']=='committed';effect=q.state()['effect_count'];assert effect==1
                            assert provider.state()['effect_count']==0
                            sync(f,{'world':i,'missing':list(missing),'budget':b,'mode':mode,'truth':label(w),'decision':d['decision'],'response_bytes':d['response_bytes'],'minimum_possible_bytes':lower,'fields':list(fields),'effect_count':effect});count+=1
            if i%8==0:print('ROWS',count,flush=True)
    faults=verify_faults(orders);(a.out/'faults.json').write_text(json.dumps(faults,indent=2)+'\n');print('COMPLETE',count,'FAULTS',len(faults),flush=True)
if __name__=='__main__':main()
