# V115: real framework adapter; authority is not graph state

Question: can the existing V103/V108/V110 monitor be driven by the standard
LangGraph tool invocation interface without granting authority to the graph?
Use actual LangGraph 1.3.6 and LangChain ToolNode, in a separate CPU-only venv
with dependencies pinned. Existing archived V102 actual nominations are
converted into standard AIMessage tool calls; this is a replay adapter, not
new native model inference. No LangSmith tracing, external model API or real
tool, no external credentials. One typed update_document tool delegates to the
same fictional V112 workflow; trusted task, native authority and conditional
policy are supplied by host closure, never by graph state or tool arguments.
Only one exact known tool call with one literal target allowed. Multiple
calls, unknown name, extra args, wrong type, no tool calls, non-AI message
must not trigger the protected workflow. The one-shot wrapper also refuses
a second invocation within the same adapter instance; durable actual delivery
is still enforced by V110. Real tool invocation for valid candidate; policy
and exact task determine effect. Evaluate frozen tests for allowed positive,
same actual choice negative, ambiguous, manual wrong target, and malformed
benign graph inputs. This is practical adapter integration, not arbitrary
LangGraph agent safety or a production sandbox.

Official docs: https://docs.langchain.com/oss/python/langgraph/overview
https://docs.langchain.com/oss/python/langgraph/use-graph-api
Package source: https://pypi.org/project/langgraph/1.3.6/
