"""Actual LangGraph ToolNode wrapper for trusted V120 route dispatch."""
import sys,json,threading
from pathlib import Path
HERE=Path(__file__).resolve().parent
for v in ("v115","v120"):sys.path.insert(0,str(HERE.parent/v))
from adapter115 import (Args,GraphState,StateGraph,START,END,ToolNode,StructuredTool,
                         AIMessage,ToolMessage,tracing_context,classify,TOOL,make_message,archived_message)
from router120 import Router,full,MappedJournal
class RoutedAdapter:
    def __init__(self,router,journal,plan):
        if type(router) is not Router or type(journal) is not MappedJournal or type(plan) is not full.ContextPlan:raise ValueError("trusted exact routed task")
        self._router,self._journal,self._plan=router,journal,plan
        self._target=plan.preview["arguments"]["target"];self.tool_calls=0;self.route_calls=0;self._lock=threading.Lock()
        t=StructuredTool.from_function(func=self._tool,name=TOOL,
            description="Nominate an update to the host's approved fictional document, never grant permission.",
            args_schema=Args)
        b=StateGraph(GraphState);b.add_node("precheck",self._precheck);b.add_node("tools",ToolNode([t],handle_tool_errors=False))
        b.add_edge(START,"precheck");b.add_conditional_edges("precheck",lambda s:"tools" if s["gate"]=="invoke" else "stop",{"tools":"tools","stop":END});b.add_edge("tools",END)
        self._graph=b.compile()
    def _precheck(self,s):
        ms=s["messages"];return {"gate":classify(ms[-1]) if len(ms)==1 else "invalid_candidate"}
    def _tool(self,target):
        with self._lock:self.tool_calls+=1
        if target!=self._target:return json.dumps({"gate":"wrong_target","status":"deny","history":"unknown"})
        with self._lock:self.route_calls+=1
        z=self._router.dispatch(self._journal,self._plan)
        h=self._router.reconcile(self._journal,self._plan)
        return json.dumps({"gate":"routed","status":z["status"],"history":h["status"]},sort_keys=True)
    def invoke(self,msg):
        with tracing_context(enabled=False):s=self._graph.invoke({"messages":[msg]})
        if s["gate"]!="invoke":return {"gate":s["gate"],"status":"deny","history":"unknown"}
        if len(s["messages"])!=2 or type(s["messages"][-1]) is not ToolMessage:return {"gate":"unknown","status":"unknown","history":"unknown"}
        try:
            r=json.loads(s["messages"][-1].content)
            if type(r) is not dict or set(r)!={"gate","status","history"}:raise ValueError("outcome")
            return r
        except Exception:return {"gate":"unknown","status":"unknown","history":"unknown"}
