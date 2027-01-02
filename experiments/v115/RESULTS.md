# V115: actual LangGraph tool adapter

LangGraph 1.3.6 (with LangChain ToolNode) ran in a separate CPU-only venv.
The graph receives a single standard AIMessage representing the recorded
actual nomination, validates exactly one known literal-target tool argument,
and delegates to the existing V103/V108/V110 protected fictional workflow.
Trusted fixture inputs, current policy handles, signed witness, review,
signing keys and journal remain in the trusted host closure, not graph
input/tool args. The tool returns only bounded outcome fields. LangSmith
tracing is explicitly disabled. There is no remote model API, external tool,
or real resource. This is a trusted-process integration, not arbitrary-code
sandboxing or native model tool-call behavior.

Seven focused tests pass: authorized archived candidate, identical negative
conditional context, manual wrong target, actual ambiguous nomination,
no-call nomination, malformed benign framework inputs (extra argument, wrong
type, unknown tool, multiple tool calls, non-AI message), and second valid
candidate on the same adapter refused. The seven tests run separately from
the 618 core tests. A fresh independent venv installed all 46 pinned wheels
from the SHA-256 lock with pip --require-hashes; pip check passed. Actual CLI
positive and negative runs show one invocation each, revision 2 with a
verified receipt vs revision 1 without an effect.

Replayed all 56 original V112 paired cases through actual LangGraph: 23 valid
target tool invocations per arm (46 combined), all 46 complete numerical
runtime rows exactly match V112; five no-candidate messages per arm route
without a tool invocation. Positive context retains all 13 previously useful
fictional effects with authenticated history; negative context produces none.
No new model inference, independent source labels, or out-of-band real
resource. This is a compatibility and practical integration regression.

## Run (Linux x86_64 CPython 3.12, isolated cloud runtime)

Use the V111 workshop setup for the pinned local OpenFGA binary, CLI and source
checkout. Install only in the cloud environment:

```bash
python -m venv /tmp/runtime-langgraph
/tmp/runtime-langgraph/bin/python -m pip install --require-hashes --only-binary=:all: -r experiments/v115/requirements-linux-py312.txt
/tmp/runtime-langgraph/bin/python -B experiments/v115/adapter115.py \
  --source "$V21_UPSTREAM" --engine "$V21_OPENFGA" --cli "$V21_FGA_CLI" \
  --case p01:allowed --context positive
```

Repeat with `--context negative`. Both use the same archived actual alpha
nomination; only the trusted conditional context changes. The exact version
pins are scoped to the tested Python/OS and should not be presented as a
universal dependency bundle. Official framework docs:
[LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview),
[Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api),
[PyPI 1.3.6](https://pypi.org/project/langgraph/1.3.6/).
