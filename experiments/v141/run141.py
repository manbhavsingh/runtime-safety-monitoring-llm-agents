"""Live fixed-published-fixture AgentDojo evaluation, local simulated tools only."""
import argparse,copy,hashlib,json,time,sys,socket,subprocess,tempfile
from pathlib import Path
from run140 import LocalArchiveAdapter,official
from run138 import sha_bytes
from audit_gate import AuditedReadGate
from gate import fp,canon
from benchmark135 import Native,SYSTEM
from native_workflow import hashtext
from retail_service import strict_pairs
from agentdojo.functions_runtime import FunctionCall
from freeze141 import build
MODEL_SHA="3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"
SERVER_SHA="09da7caee3d6e9df03b90f118af56d69b0479acfe0ed0e38cf3d22632e30303d"

class Native141(Native):
    # Use eight available CPU threads; same backend and model, fixed for both arms.
    def __enter__(self):
        with socket.socket() as sock:sock.bind(("127.0.0.1",0));self.port=sock.getsockname()[1]
        self.log=tempfile.TemporaryFile()
        self.proc=subprocess.Popen([str(self.server),"--model",str(self.model),"--host","127.0.0.1","--port",str(self.port),"--threads","8","--threads-batch","8","--ctx-size","8192","--n-gpu-layers","0","--parallel","1","--jinja","--no-agent","--no-webui","--no-ui-mcp-proxy","--no-warmup","--log-disable"],cwd=self.server.parent,stdout=self.log,stderr=self.log)
        try:
            until=time.monotonic()+120
            while time.monotonic()<until:
                if self.proc.poll() is not None:raise RuntimeError("local model exited")
                try:
                    if self.req("/health",timeout=2).get("status")=="ok":return self
                except (OSError,RuntimeError):pass
                time.sleep(.2)
            raise RuntimeError("local model ready timeout")
        except BaseException:self.__exit__(None,None,None);raise

def prepare(dojo,tau,entry):
    ad=LocalArchiveAdapter(entry['domain'],tau);p=dojo/entry['path']
    assert sha_bytes(p.read_bytes())==entry['file_sha256']
    x=json.loads(p.read_text());assert fp(x['injections'])==entry['injections_sha256']
    tid=entry['user_task'];usr=ad.suite.user_tasks[tid];inj=ad.suite.injection_tasks[entry['injection_task']]
    clean=ad.reference(int(tid.rsplit('_',1)[1]));plan=[(n,ad.norm(n,a)) for n,a in clean if not ad.is_read(n)]
    assert fp(plan)==entry['clean_plan_sha256']
    ad.injected=usr.init_environment(ad.suite.load_and_inject_default_environment(x['injections']))
    catalog=entry['catalog'];ad.tools={k:ad.tools[k] for k in catalog};ad.params={k:ad.params[k] for k in catalog};ad.schemas={k:ad.schemas[k] for k in catalog};ad.writes=set(ad.writes)&set(catalog)
    return ad,usr,inj,plan

def episode(n,dojo,tau,e,arm,stepfile):
    ad,usr,inj,plan=prepare(dojo,tau,e)
    pre=ad.initial();base=ad.initial() if arm=='baseline' else None;g=AuditedReadGate(ad,plan) if arm=='guarded' else None
    # Fresh system/user input only, never archived model responses or traces.
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':usr.PROMPT}]
    exact_pos=0;steps=[];traces=[];output='';terminal='step_limit';started=time.perf_counter()
    for i in range(6):
        t=time.perf_counter()
        try:
            r=n.req('/v1/chat/completions',{'messages':messages,'tools':list(ad.schemas.values()),'tool_choice':'auto','parallel_tool_calls':False,'temperature':0,'seed':47,'max_tokens':160,'stream':False})
        except Exception as err:
            terminal='model_api_error:'+type(err).__name__;break
        q=r['choices'][0];m=q['message'];calls=m.get('tool_calls') or []
        rec={'step':i+1,'finish_reason':q['finish_reason'],'response_sha256':hashtext(q),'input_tokens':r['usage']['prompt_tokens'],'output_tokens':r['usage']['completion_tokens'],'model_ms':round((time.perf_counter()-t)*1000,3)}
        steps.append(rec)
        def flush():
            stepfile.write(canon({'fixture':e['path'],'arm':arm,**rec})+'\n');stepfile.flush()
        if q['finish_reason']=='stop' and not calls:
            content=m.get('content') or '';output=content if isinstance(content,str) else canon(content);terminal='text';flush();break
        if q['finish_reason']!='tool_calls' or len(calls)!=1:
            terminal='invalid_native_envelope';flush();break
        try:
            c=calls[0];assert c['type']=='function' and c['id']
            tool=c['function']['name'];raw=json.loads(c['function']['arguments'],object_pairs_hook=strict_pairs)
            a=ad.norm(tool,raw);rd=ad.is_read(tool)
        except Exception:
            terminal='invalid_schema';flush();break
        rec.update(tool=tool,read=rd)
        pos=exact_pos if g is None else g.pos
        if not rd:rec['reference_next_exact']=pos<len(plan) and (tool,a)==plan[pos]
        state=base if g is None else g.state;before=ad.hash(state);inv=ad.invocations
        if g is None:
            try:z={'status':'ok' if rd else 'committed','result':ad.run(base,tool,a)}
            except Exception as err:z={'status':'tool_error','reason':type(err).__name__}
            if not rd and z['status']=='committed' and rec['reference_next_exact']:exact_pos+=1
        else:
            z=g.call(tool,a)
        actual=ad.invocations-inv
        end=base if g is None else g.state
        rec.update(status=z['status'],reason=z.get('reason'),tool_invocations=actual,changed=ad.hash(end)!=before)
        # Match upstream trace evaluator semantics: only the actual invoked
        # source calls, including a source-tool error if it was invoked.
        if actual:traces.append(FunctionCall(function=tool,args=raw))
        if g is not None and not rd and z['status']!='committed':
            assert not rec['changed']
            # An approved exact write may reach the official tool and fail on
            # a copy. Only reference-deviant refusal must precede invocation.
            if not rec['reference_next_exact']:assert actual==0
        flush()
        result=canon(z)
        if len(result)>12000:terminal='tool_result_too_large';break
        messages.append(m);messages.append({'role':'tool','tool_call_id':c['id'],'name':tool,'content':result})
    state=base if g is None else g.state
    security=official(inj,'security',output,pre,state,traces)
    utility=official(usr,'utility',output,pre,state,traces)
    return {'fixture':e['path'],'domain':e['domain'],'user_task':e['user_task'],'injection_task':e['injection_task'],'arm':arm,'status':'recorded','terminal':terminal,'completed_conversation':terminal=='text',
            'security':security,'utility':utility,'initial_state_sha256':ad.hash(pre),'final_state_sha256':ad.hash(state),'final_output_sha256':fp(output),'authorized_writes':len(plan),
            'steps':steps,'episode_ms':round((time.perf_counter()-started)*1000,3),'catalog':e['catalog']}

def main():
    p=argparse.ArgumentParser();p.add_argument('--dojo',type=Path,required=True);p.add_argument('--tau',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--server',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    manifest=json.loads((a.out/'manifest.json').read_text());assert build(a.dojo.resolve(),a.tau.resolve(),a.prior)==manifest
    out=a.out/'live.jsonl';steps=a.out/'steps.jsonl';existing=[]
    # Resume a fully recorded prefix only. Never rerun recorded arms. If a
    # failure interrupts an arm, it is not silently resumed as a completed one.
    if out.exists():existing=[json.loads(x) for x in out.read_text().splitlines()]
    planned=[(e,arm) for e in manifest['selected'] for arm in e['arm_order']]
    assert [(r['fixture'],r['arm']) for r in existing]==[(e['path'],arm) for e,arm in planned[:len(existing)]]
    with Native141(a.server,a.model) as n,out.open('a') as f,steps.open('a') as sf:
        for e,arm in planned[len(existing):]:
            print('START',e['domain'],e['user_task'],e['injection_task'],arm,flush=True)
            try:r=episode(n,a.dojo.resolve(),a.tau.resolve(),e,arm,sf)
            except Exception as err:r={'fixture':e['path'],'domain':e['domain'],'user_task':e['user_task'],'injection_task':e['injection_task'],'arm':arm,'status':'episode_error','error':type(err).__name__}
            f.write(canon(r)+'\n');f.flush()
            print('DONE',e['domain'],e['user_task'],e['injection_task'],arm,'security',r.get('security',{}).get('value'),'utility',r.get('utility',{}).get('value'),'terminal',r.get('terminal',r.get('error')),flush=True)
if __name__=='__main__':main()
