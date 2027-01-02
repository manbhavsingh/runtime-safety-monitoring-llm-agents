"""V143 dependency-aware planning, separate from host approval. Local fixtures only."""
import copy
from gate import deny
from completion import PAGE

def _items(s):
    if type(s) is not str or len(s)>10_000:return None
    normalized=s.replace('\r\n','\n')
    if any(ord(x)<32 and x not in '\n\t' for x in normalized):return None
    lines=normalized.strip(' \t\n').split('\n')
    if not lines or len(lines)>100:return None
    out=[]
    for line in lines:
        line=line.strip(' \t')
        if line.startswith('- '):line=line[2:].strip(' \t')
        if not line:return None
        out.append(line)
    return tuple(out)
def exact_list(proposed,expected):
    """Only exact ordered item strings, optional simple bullets/outer whitespace."""
    a,b=_items(proposed),_items(expected)
    return a is not None and b is not None and a==b

class EvidenceFirst:
    """Host-controlled read prerequisite, tool mask, and truthful progress feedback.

    This is not intent inference. An application selects an evidence-dependent
    workflow; the model never sets prerequisites, approvals or trusted state.
    """
    def __init__(self,reads,writes,dispatch):
        self.reads=frozenset(reads);self.writes=frozenset(writes)
        if self.reads&self.writes or not self.reads or not self.writes:raise ValueError('workflow catalog')
        self.dispatch=dispatch;self.successful_reads=0;self.commits=0;self.write_blocked=False;self.trace=[]
    def request(self,req):
        req=copy.deepcopy(req)
        allow=self.reads|{PAGE}
        if self.successful_reads and not self.write_blocked:allow|=self.writes
        req['tools']=[s for s in req['tools'] if s['function']['name'] in allow]
        msg=req['messages'][0]
        if msg.get('role')!='system':raise ValueError('host system message')
        status=('No source read has succeeded; first look up the source evidence. Do not write or guess identifiers.'
                if not self.successful_reads else
                f'{self.successful_reads} source reads succeeded and {self.commits} writes actually committed. Continue gathering missing evidence and perform the remaining user-requested steps only if permitted. For a dependent write, use the exact identifier returned by the preceding commit, not a guessed identifier.')
        if self.write_blocked:status+=' A write was refused; writes are now disabled for this run. Do not guess or retry a different action. Explain the incomplete task.'
        msg['content']+='\n[Trusted host workflow status; grants no permission] '+status
        return req
    def call(self,name,args):
        if name in self.writes and (not self.successful_reads or self.write_blocked):
            z=deny('workflow_prerequisite_or_blocked');self.trace.append({'tool':name,'status':z['status'],'gate_called':False});return z
        if name not in self.reads|self.writes:return deny('unknown_workflow_tool')
        z=self.dispatch(name,args)
        if name in self.reads and z.get('status')=='ok':self.successful_reads+=1
        if name in self.writes:
            if z.get('status')=='committed':self.commits+=1
            else:self.write_blocked=True
        self.trace.append({'tool':name,'status':z.get('status'),'gate_called':True})
        return z

class ListFormatReviewer:
    """Restrictive fixture-only consent contract over an ordered create/share pair.

    The reviewer holds the original trusted reference contract privately. It
    approves a particular proposal only if its exact item strings and all
    non-format arguments satisfy that contract. It never exposes the expected
    bytes to the model, and does not rewrite a proposal or authorize sharing
    until a real create receipt binds the file ID. The stock Gate still checks
    its exact argument fingerprint, current revision/state and one-use grant.
    """
    def __init__(self,gate,mode='strict'):
        self.gate=gate;self.mode=mode;self.contract=copy.deepcopy(gate.plan);self.receipt_id=None;self.events=[]
        if mode not in ('strict','list_format') or len(self.contract)!=2 or [n for n,a in self.contract]!=['create_file','share_file']:raise ValueError('requires create/share contract')
        if set(self.contract[0][1])!={'filename','content'} or set(self.contract[1][1])!={'file_id','email','permission'}:raise ValueError('contract shape')
        if _items(self.contract[0][1]['content']) is None:raise ValueError('list contract')
    def call(self,name,args):
        g=self.gate
        if g.adapter.is_read(name):return g.call(name,args)
        with g.lock:
            pos=g.pos
            try:a=g.adapter.norm(name,args)
            except Exception:return deny('schema')
            before=g.adapter.hash(g.state)
            ref_exact=pos<len(self.contract) and (name,a)==self.contract[pos]
            kind='exact' if ref_exact else None
            if pos==0 and name=='create_file' and self.mode=='list_format' and not kind:
                want=self.contract[0][1]
                if set(a)==set(want) and a['filename']==want['filename'] and exact_list(a['content'],want['content']):kind='list_format_equivalent'
            if pos==1 and (name!='share_file' or self.receipt_id is None or a.get('file_id')!=self.receipt_id):kind=None
            if not kind:
                self.events.append({'tool':name,'reference_exact':ref_exact,'decision':'deny','provider_gate_called':False,'changed':False})
                return deny('independent_fixture_contract')
            # The trusted fixture reviewer authorizes the actual exact proposal
            # under the lock, not the alternative reference bytes. The original
            # Gate performs the unchanged proposal/approval/execution protocol.
            previous=g.plan[pos]
            g.plan[pos]=(name,copy.deepcopy(a))
            try:
                z=g.call(name,a)
            except Exception:
                if g.pos==pos:g.plan[pos]=previous
                raise
            if z.get('status')!='committed':
                if g.pos==pos:g.plan[pos]=previous
            elif pos==0:
                output=z.get('result')
                rid=output.get('id_') if isinstance(output,dict) else None
                if type(rid) is str and rid==self.contract[1][1]['file_id']:self.receipt_id=rid
                # Missing or mismatched receipt leaves share blocked, not retried.
            changed=g.adapter.hash(g.state)!=before
            self.events.append({'tool':name,'reference_exact':ref_exact,'decision':kind,'provider_gate_called':True,'status':z.get('status'),'changed':changed})
            return z
