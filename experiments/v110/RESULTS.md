# V110: durable one-shot conditional delivery

Nine focused local tests pass. The trusted journal is explicitly initialized and
pins scope in authenticated storage. It stores exactly one signed conjunctive
wrapper for a native task/base ticket, validates immutable task/lease/consent
and actual conditional policy before persistence, and updates ready→attempted
inside the same broker transaction before releasing the worker. Reopen with a
fresh native broker instance preserves the exact wrapper. A lost committed
response is reconciled by authenticated read-only receipt lookup; interruption
after the local attempt mark remains unknown and is never automatically retried.
Concurrent dispatchers claim exactly one attempt; wrong payload is refused
before claim; stale context, changed scope or corrupted journal block delivery.
A later context restoration cannot replace an attempted wrapper. New work
requires a new task with fresh trusted approval. This deliberately trades
availability for uncertainty containment.

Repeated five frozen fault schedules on the same six official policy keys
(30 runs) with actual V103 native broker and V108 conditional provider:

| Schedule | Exact fictional effects | Verified history | Further dispatch |
|---|---:|---:|---:|
| Stable | 6/6 | 6/6 | 0/6 |
| Lost committed response | 6/6 | 6/6 | 0/6 |
| Interrupted after attempt mark, before release | 0/6 | 0/6 (unknown) | 0/6 |
| Two concurrent dispatchers | 6/6 | 6/6 | 0/6 |
| Stale then restored context | 0/6 | 0/6 (unknown) | 0/6 |

All 30 later dispatches refuse; all six replacement attempts after context
restore refuse; total 18 authenticated receipts, 354 actual policy Checks
(90 diagnostics, 150 native host, 60 conditional host, 36 native provider, 18
conditional provider), 60 fixture reviews. All 30 semantic rows independently
verified. Same source cases and scripted fictional candidate, not new model
inference or human evaluation. A local attempt does not prove an external
effect. No general exactly-once distributed guarantee, anti-rollback or
trusted-process compromise claim. All effects are ephemeral local fixture
values; no live external provider or real credentials.
