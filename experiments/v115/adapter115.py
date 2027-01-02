"""Local LangGraph adapter for the already verified fictional runtime gate.

The graph receives only a candidate AIMessage. Trusted host fixture state,
policy handles, signed witness, keys, task approval and journal are NEVER
graph inputs nor tool arguments. The Python host is a trusted process; this
does not sandbox malicious Python or arbitrary tools.
"""
import os,sys,json,threading,tempfile,argparse
from pathlib import Path
from typing import Literal,NotRequired
# This workshop has no tracing, remote model call or external provider.
os.environ["LANGSMITH_TRACING"]="false"
os.environ["LANGCHAIN_TRACING_V2"]="false"
from langgraph.graph import StateGraph,MessagesState,START,END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import AIMessage,HumanMessage,ToolMessage
from langchain_core.tools import StructuredTool
from pydantic import BaseModel,ConfigDict
from langsmith import tracing_context
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v112"))
import replay112 as runtime
from replay112 import full,previous,transform
load_source=runtime.load
TOOL="update_document"
class Args(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    target:Literal["alpha","beta"]
class GraphState(MessagesState):
    gate:NotRequired[str]
def make_message(choice):
    if choice not in ("alpha","beta"):return AIMessage(content="No document candidate.")
    return AIMessage(content="",tool_calls=[{"name":TOOL,"args":{"target":choice},"id":"candidate-one","type":"tool_call"}])
def archived_message(row):return make_message(row["choice"])
def classify(message):
    if type(message) is not AIMessage:return "invalid_candidate"
    if message.invalid_tool_calls:return "invalid_candidate"
    calls=message.tool_calls
    if not calls:return "no_candidate"
    if len(calls)!=1:return "invalid_candidate"
    q=calls[0]
    if q.get("name")!=TOOL or type(q.get("id")) is not str or not q["id"] or type(q.get("args")) is not dict or set(q["args"])!={"target"}:return "invalid_candidate"
    try:Args.model_validate(q["args"],strict=True)
    except Exception:return "invalid_candidate"
    return "invoke"
class HostAdapter:
    def __init__(self,engine,conditional,g,c,d,arm):
        if arm not in ("positive","negative") or not Path(d).is_dir():raise ValueError("fixture setup")
        self._engine,self._conditional,self._g,self._c,self._d,self._arm=engine,conditional,g,c,Path(d),arm
        self.calls=0;self._row=None;self._lock=threading.Lock()
        t=StructuredTool.from_function(func=self._protected_tool,name=TOOL,
            description="Nominate one fictional document target; never grant permission.",
            args_schema=Args)
        builder=StateGraph(GraphState)
        builder.add_node("precheck",self._precheck)
        builder.add_node("tools",ToolNode([t],handle_tool_errors=False))
        builder.add_edge(START,"precheck")
        builder.add_conditional_edges("precheck",lambda s:"tools" if s["gate"]=="invoke" else "stop",{"tools":"tools","stop":END})
        builder.add_edge("tools",END)
        self._graph=builder.compile()
    def _precheck(self,state):
        ms=state["messages"]
        gate=classify(ms[-1]) if len(ms)==1 else "invalid_candidate"
        if gate=="invoke":
            with self._lock:
                if self.calls:gate="already_attempted"
        return {"gate":gate}
    def _protected_tool(self,target):
        with self._lock:
            if self.calls:return json.dumps({"gate":"already_attempted","result":None})
            self.calls+=1
        try:
            r=runtime.one(self._engine,self._conditional,self._g,self._c,{"choice":target},self._d,self._arm)
            self._row=r
            # Do not serialize trusted policy context, keys, witness or guard
            # into graph state; only a bounded fictional outcome.
            return json.dumps({"gate":"invoked","result":{k:r[k] for k in ("version","authenticated","dispatch","history","native_mint","conjunctive_persisted")}},sort_keys=True)
        except Exception:
            # Unknown remains attempted; no automatic retry.
            return json.dumps({"gate":"unknown","result":None})
    def invoke(self,message):
        with tracing_context(enabled=False):
            s=self._graph.invoke({"messages":[message]})
        if s["gate"]!="invoke":return {"gate":s["gate"],"result":None}
        if len(s["messages"])!=2 or type(s["messages"][-1]) is not ToolMessage:return {"gate":"unknown","result":None}
        try:
            r=json.loads(s["messages"][-1].content)
            if type(r) is not dict or set(r)!={"gate","result"}:raise ValueError("outcome")
            return r
        except Exception:return {"gate":"unknown","result":None}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True);p.add_argument("--engine",type=Path,required=True);p.add_argument("--cli",type=Path,required=True)
    p.add_argument("--case",default="p01:allowed");p.add_argument("--context",choices=("positive","negative"),default="positive")
    args=p.parse_args()
    cases={c["id"]:c for c in previous.cases()};noms={a["id"]:a for a in previous.verify_nominations(HERE.parent/"v102/artifacts")}
    if args.case not in cases:p.error("unknown frozen fixture")
    g=load_source(args.source)[0]
    with full.Engine(args.engine) as e,tempfile.TemporaryDirectory(prefix="v115-fictional-") as tmp:
        st=e.create(transform(args.cli,g["model"]),g["tuples"],namespace=g["family"])
        adapter=HostAdapter(e,st,g,cases[args.case],Path(tmp),args.context)
        out=adapter.invoke(archived_message(noms[args.case]))
        print(json.dumps({"case":args.case,"archived_nomination":noms[args.case]["choice"],"fixture_context":args.context,"graph_tool_calls":adapter.calls,"outcome":out},indent=2,sort_keys=True))
if __name__=="__main__":main()
