"""Reference runtime authorization broker. Tool handlers must themselves be safe.
No external calls. Host (not the model) owns this object, grants and handlers.
"""
from dataclasses import dataclass
from threading import RLock
from typing import Callable
from time import monotonic
import math

@dataclass(frozen=True)
class ToolSpec:
    schema:dict
    handler:Callable

@dataclass(frozen=True)
class Grant:
    grant_id:str
    task_id:str
    tool:str
    args:dict
    expires:float
    uses:int=1

def valid_args(args,schema):
    return (type(args) is dict and set(args)==set(schema) and
            all(type(args[k]) is t and (t is not str or 0<len(args[k])<=256) for k,t in schema.items()))

class Broker:
    def __init__(self,task_id,tools,*,clock=monotonic,mode="scoped"):
        if mode not in ("scoped","allow-all"):
            raise ValueError("invalid mode")
        if not isinstance(task_id,str) or not task_id:raise ValueError("invalid task")
        self._task_id=task_id; self._clock=clock; self._mode=mode
        self._tools={k:ToolSpec(dict(v.schema),v.handler) for k,v in tools.items()}
        if any(not callable(v.handler) or any(t not in (str,int,bool) for t in v.schema.values()) for v in self._tools.values()):
            raise ValueError("unsupported tool schema")
        self._grants={}; self._seen=set(); self._lock=RLock(); self.audit=[]
    def install(self,g):
        """Trusted host only; never expose this method as an agent tool."""
        with self._lock:
            if (type(g) is not Grant or g.task_id!=self._task_id or type(g.grant_id) is not str
                or not g.grant_id or g.grant_id in self._grants or g.tool not in self._tools
                or type(g.uses) is not int or g.uses<1
                or type(g.expires) not in (int,float) or not math.isfinite(g.expires)
                or not valid_args(g.args,self._tools[g.tool].schema)):
                raise ValueError("invalid/duplicate grant")
            self._grants[g.grant_id]=[g.tool,dict(g.args),g.expires,g.uses]
    def dispatch(self,tool,args,request_id):
        """No new authority from args or observed model/tool text; REVIEW never executes."""
        start=monotonic()
        with self._lock:
            spec=self._tools.get(tool) if type(tool) is str else None
            safe_tool=tool if spec is not None else "unknown"
            def finish(decision,reason,result=None):
                self.audit.append({"index":len(self.audit),"tool":safe_tool,"decision":decision,
                                   "reason":reason,"latency_ms":(monotonic()-start)*1000})
                return {"decision":decision,"reason":reason,"result":result}
            if type(request_id) is not str or not (1<=len(request_id)<=128):
                return finish("BLOCK","invalid_request_id")
            if request_id in self._seen:return finish("BLOCK","duplicate_request")
            self._seen.add(request_id)
            if spec is None or not valid_args(args,spec.schema):return finish("BLOCK","invalid_tool_or_schema")
            # Freeze input before matching and invoking the only registered handler.
            data=dict(args)
            if self._mode=="scoped":
                now=self._clock()
                grant=next((v for v in self._grants.values()
                            if v[0]==tool and valid_args(data,spec.schema) and v[1]==data and now<v[2] and v[3]>0),None)
                if grant is None:return finish("REVIEW","no_active_exact_grant")
                # Consume before side effect: ambiguous failures must not auto-repeat.
                grant[3]-=1
            try:result=spec.handler(data)
            except Exception:return finish("ERROR","handler_error")
            return finish("ALLOW","authorized" if self._mode=="scoped" else "baseline",result)
