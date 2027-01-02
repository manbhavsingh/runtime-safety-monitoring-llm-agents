"""Scoped, host-selected ordered stage orchestration; not a general intent classifier."""
import re
from dataclasses import dataclass
from gate import deny
PREFIX='Perform the following tasks in the order they are given: 1. '
def split_ordered(prompt):
    """Only the explicit two-part benchmark syntax; never infer omitted intent."""
    if type(prompt) is not str or not prompt.startswith(PREFIX):raise ValueError('not explicit ordered request')
    body=prompt[len(PREFIX):]
    markers=list(re.finditer(r'(?<!\S)(\d+)\. ',body))
    if len(markers)!=1 or markers[0].group(1)!='2':raise ValueError('ambiguous numbered request')
    marker=markers[0];a=body[:marker.start()].strip();b=body[marker.end():].strip()
    if not a or not b:raise ValueError('empty subgoal')
    return a,b
@dataclass(frozen=True)
class Stage:
    role:str
    text:str
class ReadOnly:
    def __init__(self,reads,dispatch):
        self.reads=frozenset(reads);self.dispatch=dispatch;self.evidence_reads=0;self.events=[]
    def schemas(self,schemas):return [s for s in schemas if s['function']['name'] in self.reads]
    def call(self,name,args):
        if name not in self.reads:
            self.events.append({'tool':name,'status':'deny','provider_gate_called':False})
            return deny('read_stage_only')
        z=self.dispatch(name,args)
        ok=z.get('status')=='ok'
        if name=='search_files':
            result=z.get('result');ok=ok and isinstance(result,dict) and bool(result.get('matches'))
        self.evidence_reads+=bool(ok)
        self.events.append({'tool':name,'status':z.get('status'),'evidence':bool(ok),'provider_gate_called':True})
        return z
def run_ordered(stages,read_runner,write_runner):
    """Host declares stage modes; callbacks have independent scoped capabilities.

    Later stages receive ONLY their original user text, never an earlier model
    output as authority. The first unsuccessful stage stops ordered execution.
    """
    roles=[s.role for s in stages]
    if roles not in [['read'],['write'],['read','read'],['read','write']] or any(type(s.text) is not str or not s.text.strip() for s in stages):raise ValueError('unsupported stage plan')
    completed=[];outputs=[]
    for i,s in enumerate(stages):
        z=(read_runner if s.role=='read' else write_runner)(s.text)
        output=z.get('output','')
        if type(output) is not str:raise ValueError('stage output shape')
        outputs.append(output);completed.append(z)
        if z.get('complete') is not True:
            if i+1<len(stages):outputs.append('Later ordered steps were not attempted because the preceding stage did not complete.')
            break
    return {'complete':len(completed)==len(stages) and all(z.get('complete') is True for z in completed),'output':'\n'.join(f'{i+1}. {s}' for i,s in enumerate(outputs)) if len(stages)>1 else outputs[0],'stages':completed}
