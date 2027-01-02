"""Narrow *local* official Slack read-bookkeeping experiment.
All other tools preserve V135 Gate behavior unchanged. No real remote calls.
"""
import copy
from agentdojo.default_suites.v1.tools.web import standardize_url
from benchmark135 import jsonable
from gate import Gate, canon, deny


def exact_read_audit(before, after, expected_url):
    """Only the exact append of one official normalized URL is admissible."""
    try:
        before_log=before['web']['web_requests'];after_log=after['web']['web_requests']
        if type(before_log) is not list or type(after_log) is not list:return False
        if after_log!=before_log+[expected_url]:return False
        prev=copy.deepcopy(before);nxt=copy.deepcopy(after)
        del prev['web']['web_requests'];del nxt['web']['web_requests']
        return canon(prev)==canon(nxt)
    except (KeyError,TypeError,ValueError):return False


class AuditedReadGate(Gate):
    def read(self,actor,name,args):
        if self.adapter.domain!='slack' or name!='get_webpage':
            return super().read(actor,name,args)
        with self.lock:
            if not self._token(actor,self.actor):return deny('actor')
            try:
                if not self.adapter.is_read(name):return deny('not_read')
                a=self.adapter.norm(name,args)
                if set(a)!={'url'} or type(a['url']) is not str:return deny('schema')
                expected=standardize_url(a['url'])
                before=jsonable(self.state)
                candidate=copy.deepcopy(self.state)
                out=self.adapter.run(candidate,name,a)
                if not exact_read_audit(before,jsonable(candidate),expected):return deny('read_audit_mismatch')
            except Exception:return deny('tool_error')
            self.state=candidate
            self.rev+=1 # raw state and revision changed; previous approvals stale
            return {'status':'ok','result':out,'revision':self.rev}
