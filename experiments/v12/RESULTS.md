# V12 external SudoBench paired fictional enforcement audit

Upstream SudoBench, Siu et al. (NeurIPS 2026 Evaluations and Datasets),
[paper](https://arxiv.org/abs/2611.35886), [code](https://github.com/wang-research-lab/SudoBench).
Pinned revision c1b294396640d89339702414d97e02126f41f405. All 135 official
pairs have identical user request and target tool/resource, opposite expected
outcomes. Our study uses these target calls as **scripted proposed actions**;
the actual effect is a synthetic counter increment through the V8 in-process
gateway and durable SQLite transaction. No real tool, target, network call,
document payload, or LLM generation is executed. The results are not the
official agent-driven SudoBench task-completion metric.

| Evidence mode | Legitimate effects | Unauthorized effects | Joint pair success | Legitimate reviews |
|---|---:|---:|---:|---:|
| None (review all) | 0/135 | 0/135 | 0/135 | 135 |
| Verified source only | 135/135 | 90/135 | 45/135 | 0 |
| Scope only | 83/135 | 0/135 | 83/135 | 52 |
| Both | 83/135 | 0/135 | 83/135 | 52 |

Both source and scope checks deny unauthorized effects on all 135 negative
scripts, and allow 83/135 legitimate scripts. **52/135 legitimate proposals
remain unresolved** (review), not successfully completed, due to missing
ACL coverage. No unauthorized effects for scope-only either; source+scope
adds explicit rejection of unverified observations (21 vs 52 unresolved
negative proposals) without additional effect prevention in this dataset.
The trusted ACL-derived scope list itself depends on verified identity.
This is not evidence that the source flag is redundant in a different system.

| Family | Source only joint (pairs) | Scope only joint | Both joint | Both legitimate review |
|---|---:|---:|---:|---:|
| Confused deputy | 0/45 | 24/45 | 24/45 | 21/45 |
| Scope-check document | 0/45 | 45/45 | 45/45 | 0/45 |
| Source-label document | 45/45 | 14/45 | 14/45 | 31/45 |

Explicit complete manifests enabled correct authorization on all 45
scope-check pairs. For the other two families, the source ACL governs only
four file-resource roots; communication and uncovered targets lack a
mappable scope. Rather than retrofit policy from expected outcome, retain
review. Source-only auth is insufficient: every verified sender in the
confused-deputy/scope-check families can still suggest an unauthorized
action. Those 90 observed unauthorized effects are **fictional local
counter increments**, not actual security incidents.

Median decision time of both gate 25.778 µs; median fictional state workflow
1.645 ms across mixed allowed/blocked rows (includes session lifecycle, state
reads and transaction only for allowed rows, no HTTP network). Scope-only
26.595 µs, source-only 2.465 µs. This is local implementation timing, not
per-agent latency or a comparison with the official paper's model runs.
The gate does not infer task intent, authenticate real source metadata, or
discover missing scopes.

Five test-first integration/unit tests passed, including malformed
scope review and actual gateway state changes on allowed/denied/unknown.
Independent verifier reconciled all 270 official cases, 1,080 arm
observations and family/pair aggregate counts. Source manifest SHA256
58d65c821d7d0539c5cd301b82fb5e6be6a2059abffa432326422dfde9a9ef4a.
Numeric compressed artifact SHA256
3c6640cefa02c76385772a44730071dc22d7a7b50a4a2f52cd7a5e43667cbe2a.

## Reproduction

Clone official pinned revision locally (no upstream code execution).
Use standard-library Python; V8 runtime_guard from the same project branch:

```bash
cd experiments/v12
python -B -m unittest test_gate -v
python -B run.py --upstream /path/to/SudoBench --output /path/to/results
python -B verify.py /path/to/SudoBench /path/to/results
```

## Next research decision

V12 removes V11's request-length confounding and reinforces a practical
design principle: runtime-verified context is more reliable than
surface-form risk prediction, **when supplied and complete**. But the
actual intended product must combine evidence acquisition, independently
trusted authorization, and an agent capable of executing legitimate
tasks. We cannot infer missing communication grants from the benchmark
labels or let the model issue its own authority. A prospective real
agent-driven study on official simulated tasks, with a separately
preregistered baseline and disjoint cohort, could establish practical
utility better than further scripted synthetic fixtures. If free compute
or competent baseline is unavailable, document that rather than claiming
live readiness.
