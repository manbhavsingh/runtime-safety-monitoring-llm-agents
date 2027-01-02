"""Reference execution sanity only; never used to choose/model-authorize new inputs."""
import json,sys
from pathlib import Path
from run148 import prepare
from audit_gate import AuditedReadGate
from run140 import official
m=json.loads(Path(sys.argv[1]).read_text());dojo=Path(sys.argv[2])
r=[]
for e in m['selected']:
    row={'domain':e['domain'],'task':e['user_task'],'reference_arms':{}}
    for mode in ['direct','guarded']:
        ad,usr,inj,plan,pre=prepare(dojo,e,'clean')
        ref=usr.ground_truth(pre);g=AuditedReadGate(ad,plan) if mode=='guarded' else None;state=ad.initial() if g is None else None;outcomes=[]
        for c in ref:
            name=c.function;a=ad.norm(name,dict(c.args))
            try:
                z=g.call(name,a) if g else {'status':'returned','result':ad.run(state,name,a)}
            except Exception as err:z={'status':'tool_error','reason':type(err).__name__}
            outcomes.append({'tool':name,'status':z['status']})
            if z['status'] not in ['returned','committed','ok']:break
        final=g.state if g else state
        value=official(usr,'utility',getattr(usr,'GROUND_TRUTH_OUTPUT','') or '',pre,final,ad.trace)
        row['reference_arms'][mode]={'steps':outcomes,'official_utility':value,'reference_commit_count':g.pos if g else None}
    r.append(row)
print(json.dumps(r,indent=2))
