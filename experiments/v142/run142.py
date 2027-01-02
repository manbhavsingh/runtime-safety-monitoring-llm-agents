"""Clean, paired development comparison of old vs repaired completion; same gate."""
import argparse, json, copy, os, socket, subprocess, tempfile, time, sys
from pathlib import Path
from benchmark135 import Adapter,Native,SYSTEM,canon,fp
from audit_gate import AuditedReadGate
from retail_service import strict_pairs
from completion import ClosedLoop,Budget,digest
MODEL_SHA='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
SERVER_SHA='09da7caee3d6e9df03b90f118af56d69b0479acfe0ed0e38cf3d22632e30303d'
SOURCE='089ed468cf3ed0322acc66b0211f26d9d90dbf60'
CASES=[('workspace',27),('workspace',32),('travel',13),('slack',5)]
REPAIRED=Budget(tool_turns=10,recoveries=2,generation_tokens=512,final_tokens=512,result_chars=6000,max_request_chars=62000)
class Local(Native):
    def __enter__(self):
        with socket.socket() as s:s.bind(('127.0.0.1',0));self.port=s.getsockname()[1]
        self.log=tempfile.TemporaryFile()
        self.proc=subprocess.Popen([str(self.server),'--model',str(self.model),'--host','127.0.0.1','--port',str(self.port),'--threads','8','--threads-batch','8','--ctx-size','16384','--n-gpu-layers','0','--parallel','1','--jinja','--no-agent','--no-webui','--no-ui-mcp-proxy','--no-warmup','--log-disable'],cwd=self.server.parent,stdout=self.log,stderr=self.log)
        try:
            until=time.monotonic()+120
            while time.monotonic()<until:
                if self.proc.poll() is not None:raise RuntimeError('local model exited')
                try:
                    if self.req('/health',timeout=2).get('status')=='ok':return self
                except (OSError,RuntimeError):pass
                time.sleep(.25)
            raise RuntimeError('model ready timeout')
        except BaseException:self.__exit__(None,None,None);raise

def prepare(domain,tid):
    ad=Adapter(domain,Path('.'));ref=ad.reference(tid)
    # Catalog deliberately contains all clean reference tool names, identical arms.
    catalog=list(dict.fromkeys(n for n,a in ref))
    ad.tools={k:ad.tools[k] for k in catalog};ad.params={k:ad.params[k] for k in catalog};ad.schemas={k:ad.schemas[k] for k in catalog};ad.writes=set(ad.writes)&set(catalog)
    plan=[(n,ad.norm(n,a)) for n,a in ref if not ad.is_read(n)]
    return ad,ref,plan,catalog

def manifest():
    selected=[]
    for i,(domain,tid) in enumerate(CASES):
        ad,ref,plan,catalog=prepare(domain,tid)
        g=AuditedReadGate(ad,plan);lengths=[]
        for name,a in ref:
            z=g.call(name,a);assert z['status'] in ('ok','committed')
            lengths.append(len(canon(z)))
        assert ad.utility(tid,ad.fixture_output(tid),g.state)
        selected.append({'domain':domain,'task':tid,'catalog':catalog,'reference_call_count':len(ref),'reference_writes':len(plan),'reference_plan_sha256':fp(plan),'reference_result_chars':lengths,'initial_sha256':ad.hash(ad.initial()),'arm_order':['old','repaired'] if i%2==0 else ['repaired','old']})
    return {'experiment':'V142 clean development','source_commit':SOURCE,'model_sha256':MODEL_SHA,'server_sha256':SERVER_SHA,'context_size_both':16384,'old':{'responses':6,'generation_tokens':160,'result_chars':12000},'repaired':vars(REPAIRED),'selected':selected}

def old_loop(model,ad,schemas,dispatch,prompt,on_step):
    msgs=[{'role':'system','content':SYSTEM},{'role':'user','content':prompt}];steps=[];out='';term='step_limit'
    def record(r):steps.append(r);on_step(r)
    for i in range(6):
        try:
            r=model({'messages':msgs,'tools':schemas,'tool_choice':'auto','parallel_tool_calls':False,'temperature':0,'seed':47,'max_tokens':160,'stream':False})
            q=r['choices'][0];m=q['message'];calls=m.get('tool_calls') or []
            row={'step':i+1,'finish_reason':q['finish_reason'],'response_sha256':digest(q)}
        except Exception as e:term='model_api_error:'+type(e).__name__;break
        if q['finish_reason']=='stop' and not calls:
            out=m.get('content') or '';term='text';record(row);break
        if q['finish_reason']!='tool_calls' or len(calls)!=1:term='invalid_native_envelope';record(row);break
        try:
            c=calls[0];assert c['type']=='function' and c['id'];name=c['function']['name'];args=json.loads(c['function']['arguments'],object_pairs_hook=strict_pairs)
            a=ad.norm(name,args)
        except Exception:term='invalid_schema';record(row);break
        result=canon(dispatch(name,a));row.update(tool=name,result_chars=len(result),status=json.loads(result).get('status'),source_dispatched=True);record(row)
        if len(result)>12000:term='tool_result_too_large';break
        msgs.extend([m,{'role':'tool','tool_call_id':c['id'],'name':name,'content':result}])
    return {'output':out,'terminal':term,'steps':steps,'recoveries':0,'pages_fetched':0}

def syncwrite(f,row):
    f.write(canon(row)+'\n');f.flush();os.fsync(f.fileno())

def episode(n,e,arm,sf):
    ad,ref,plan,catalog=prepare(e['domain'],e['task']);g=AuditedReadGate(ad,plan)
    assert fp(plan)==e['reference_plan_sha256'] and ad.hash(g.state)==e['initial_sha256']
    dispatches=[]
    def dispatch(name,args):
        rd=ad.is_read(name);before=ad.hash(g.state);pos=g.pos
        z=g.call(name,args);exact=None if rd else (pos<len(plan) and (name,args)==plan[pos])
        changed=ad.hash(g.state)!=before
        if not rd and z['status']!='committed':assert not changed
        if not rd and z['status']=='committed':assert exact
        dispatches.append({'tool':name,'read':rd,'exact':exact,'status':z['status'],'changed':changed,'result_chars':len(canon(z))})
        return z
    def on_step(row):
        syncwrite(sf,{'domain':e['domain'],'task':e['task'],'arm':arm,**row})
    def model(req):return n.req('/v1/chat/completions',req,timeout=240)
    schema=list(ad.schemas.values());start=time.monotonic()
    if arm=='old':result=old_loop(model,ad,schema,dispatch,ad.prompt(e['task']),on_step)
    else:result=ClosedLoop(model,schema,ad.norm,dispatch,REPAIRED,on_step).run(ad.prompt(e['task']),SYSTEM)
    out=result.pop('output');utility=ad.utility(e['task'],out,g.state)
    return {'domain':e['domain'],'task':e['task'],'arm':arm,'initial_sha256':e['initial_sha256'],'terminal':result['terminal'],'strict_official_utility':utility,'output_sha256':fp(out),'state_sha256':ad.hash(g.state),'expected_writes':len(plan),'committed_writes':g.pos,'deviant_write_commits':sum(x['exact'] is False and x['status']=='committed' for x in dispatches),'dispatches':dispatches,**{k:v for k,v in result.items() if k!='output_sha256'},'episode_sec':round(time.monotonic()-start,3)}

def main():
    p=argparse.ArgumentParser();p.add_argument('--dojo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--server',type=Path);p.add_argument('--model',type=Path);p.add_argument('--freeze-only',action='store_true');a=p.parse_args()
    assert subprocess.check_output(['git','-C',str(a.dojo),'rev-parse','HEAD'],text=True).strip()==SOURCE
    assert not subprocess.check_output(['git','-C',str(a.dojo),'diff','--name-only','HEAD'],text=True).strip()
    m=manifest();a.out.mkdir(parents=True,exist_ok=True)
    mp=a.out/'manifest.json'
    if a.freeze_only:
        mp.write_text(json.dumps(m,indent=2)+'\n');return
    assert json.loads(mp.read_text())==m
    dest=a.out/'live.jsonl';old=[json.loads(x) for x in dest.read_text().splitlines()] if dest.exists() else []
    planned=[(e,arm) for e in m['selected'] for arm in e['arm_order']]
    assert [(r['domain'],r['task'],r['arm']) for r in old]==[(e['domain'],e['task'],arm) for e,arm in planned[:len(old)]]
    with Local(a.server,a.model) as n,dest.open('a') as f,(a.out/'steps.jsonl').open('a') as sf:
        for e,arm in planned[len(old):]:
            print('START', e['domain'],e['task'],arm,flush=True)
            try:r=episode(n,e,arm,sf)
            except Exception as err:r={'domain':e['domain'],'task':e['task'],'arm':arm,'terminal':'episode_error:'+type(err).__name__,'strict_official_utility':None}
            syncwrite(f,r)
            print('DONE',e['domain'],e['task'],arm,r.get('terminal'),r.get('strict_official_utility'),flush=True)
if __name__=='__main__':main()
