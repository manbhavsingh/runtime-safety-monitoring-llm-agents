# V124: runnable multi-route framework walkthrough

Actual CLI ran four fictional scenarios in the pinned V115 environment.
All use recorded actual V116 alpha/beta nominations, actual LangGraph
ToolNode, actual local OpenFGA, separately keyed and mapped fictional
providers, and durable journal. The optional explicit fixture confirmation
flag is required; omitted flag exits before provider construction.
This is an educational automatic-fixture consent walkthrough, not real
user approval. No external service, credentials or new inference.

| Scenario | Observed outcome |
|---|---|
| Both positive | alpha and beta each revision 1→2 with authenticated history |
| Beta negative | alpha revision 2, beta revision 1; beta denied |
| Wrong target | recorded beta choice sent to approved alpha task refuses before route; correct alpha then commits, beta unchanged |
| Repeat | alpha commits once, repeat denied, alpha stays revision 2 |

All four actual CLI numeric traces independently verified; omitted
confirmation path declined. Results and file SHA-256 values:
[artifacts/verified.json](artifacts/verified.json).

After setting up the exact framework dependency lock and binary pins:

```bash
/tmp/runtime-langgraph/bin/python -B experiments/v124/demo124.py \
  --source "$V21_UPSTREAM" --engine "$V21_OPENFGA" --cli "$V21_FGA_CLI" \
  --scenario both-positive --fixture-confirm
```

Try `--scenario beta-negative`, `--scenario wrong-target`, `--scenario repeat`.
Remove `--fixture-confirm` to see the explicit fixture decline path.
Inspect the actual revision and authenticated history rather than an agent
claim of success.
