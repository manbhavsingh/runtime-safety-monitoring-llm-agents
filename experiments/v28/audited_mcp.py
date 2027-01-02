"""Host-only metadata audit wrapper for the live contextual MCP gateway.

Records valid bound candidate intent and policy result before fictional
execution, then terminal outcome. No raw inputs or credentials in journal.
Separate effect and journal stores; unknown result is never retry consent.
"""
from pathlib import Path
import sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v26"))
from live_mcp import McpAdapter,Context,decode,IdentityHost,Gateway,ReviewFlow,HttpHost,Service,make_server
from review_flow import Result,token_tag
from audit_journal import Journal,REASONS

class AuditedAdapter(McpAdapter):
    def __init__(self,typed,gateway,contexts,journal,*,monotonic=time.monotonic):
        super().__init__(typed,gateway,contexts,monotonic=monotonic)
        self._journal=journal;self._audit_healthy=True;self._phase=None
    def _tags(self,token,b,q):
        ctx=b.context
        request=self._journal.tag("request",[token,ctx.binding.namespace,ctx.binding.subject,ctx.binding.tool,q.request_id,dict(q.args)])
        transport=self._journal.tag("context",[token,ctx.binding.namespace,ctx.binding.subject,ctx.binding.tool,b.source,dict(b.transport)])
        return request,transport
    def _record(self,phase,token,b,q,state,applied,reason):
        if not self._audit_healthy:return False
        try:
            req,ctx=self._tags(token,b,q)
            self._journal.append(phase,req,ctx,state,applied,reason if reason in REASONS else "other")
            return True
        except Exception:
            self._audit_healthy=False;return False
    def _refresh(self,token,b,q):
        if not self._audit_healthy:return Result("review","audit_unavailable")
        decision=super()._refresh(token,b,q)
        state="allow" if decision is None else decision.status
        reason="policy_allowed" if decision is None else decision.reason
        if self._phase not in ("proposal","confirmation") or not self._record(self._phase+"_check",token,b,q,state,False,reason):
            self._typed.revoke(token,b.context.identity,"write")
            self._audit_healthy=False
            return Result("review","audit_unavailable")
        return decision
    def _finish(self,phase,token,b,q,result):
        if self._record(phase+"_result",token,b,q,result.status,result.applied,result.reason):
            return result
        # If the effect may have committed, absence of terminal audit evidence
        # is unknown, never a deny or permission to replay.
        return Result("unknown","audit_unavailable",None) if result.applied is not False else Result("review","audit_unavailable")
    def submit(self,token,body):
        with self._lock:
            if not self._audit_healthy:return Result("review","audit_unavailable")
            try:
                self._now();b=self._contexts.get(token_tag(token))
                if b is None:return Result("deny","inactive_context")
                q=decode(b.context,body)
            except (ValueError,TypeError,RecursionError):return Result("deny","invalid_mcp_envelope")
            if not self._record("proposal_intent",token,b,q,"pending",None,"intent"):
                return Result("review","audit_unavailable")
            self._phase="proposal"
            try:
                try:out=super().submit(token,body)
                except Exception:out=Result("unknown","outcome_unknown",None)
                return self._finish("proposal",token,b,q,out)
            finally:self._phase=None
    def confirm(self,token,ticket,*,confirmed):
        with self._lock:
            if not self._audit_healthy:return Result("review","audit_unavailable")
            try:
                self._now();tag=token_tag(ticket);p=self._pending.get(tag);b=self._contexts.get(token_tag(token))
                if p is None or b is None or p.owner!=token_tag(token) or self.inspect_ticket(token,ticket) is None:
                    return Result("deny","inactive_review")
            except (ValueError,TypeError):return Result("deny","invalid_bound_context")
            if not self._record("confirmation_intent",token,b,p.q,"pending",None,"intent"):
                return Result("review","audit_unavailable")
            self._phase="confirmation"
            try:
                try:out=super().confirm(token,ticket,confirmed=confirmed)
                except Exception:out=Result("unknown","outcome_unknown",None)
                return self._finish("confirmation",token,b,p.q,out)
            finally:self._phase=None

def make_service(broker,contexts,*,journal,monotonic=time.monotonic,requests_per_minute=60,port=0):
    if type(journal) is not Journal or type(contexts) is not tuple or not contexts or any(type(c) is not Context for c in contexts):
        raise ValueError("trusted journal and registered contexts")
    journal.verify()
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((c.reference,c.identity) for c in contexts),complete=True,monotonic=monotonic)
    adapter=AuditedAdapter(typed,gateway,contexts,journal,monotonic=monotonic)
    host=HttpHost(adapter,monotonic=monotonic,requests_per_minute=requests_per_minute)
    return Service(host,adapter,make_server(host,port=port))
