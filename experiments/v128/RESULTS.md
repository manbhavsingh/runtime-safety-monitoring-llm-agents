# V128: actual isolated retail service, using published domain fixtures

Official τ-bench retail source pinned at 9826b62bc1ef4d00e70339c0d84a083d7e35ec79.
The provider is now a real localhost HTTP application with persistent SQLite
state initialized from the published **synthetic** 500 customers and 1,000 orders.
It supports scoped customer/order reads and two exact address-update functions,
with application authentication secret, separate agent/user bearer credentials,
trusted preview/confirmation, revocation, expiry, one-use consumption, and
state revision checks atomically alongside the effect and audit record.
No real retail service, real customers or commercial/financial effect.

The [frozen plan](PLAN.md) and [source pins](source_pins.json) preceded
implementation. Tests initially failed because the service did not exist.
The first implementation failed approved writes due to integer-vs-float
canonical expiry representation; normalizing to float repaired the exact
preview check. Further test-first scoped order-list check failed then passed.
**14 application tests and 44 separate original runtime_guard tests pass.**
Actual HTTP test verifies separate control/data-plane credentials, no
execution before approval, and correct provider state. Tests also cover
concurrency (one commit), expiry/revoke, cross-customer scope, swapped args,
wrong fingerprint, pending status and process reconstruction/repeated calls.

## Source-grounded address projection
All 24 tasks containing either supported address reference action, using the
source's original train/test split. 15 of 35 address references were preceded
by uniquely resolving identity lookup references; these were replayed with
an independently provisioned fixture customer session and explicit oracle
confirmation. The other 20 actions lacked such lookup in the reference
trace, so we did not infer authentication from the target. Lack of a lookup
in reference actions does NOT prove that an actual conversation's user was
unauthenticated; it is an explicit evidence-coverage limitation of the gold
trace projection. Identity lookup alone does not verify real authentication.

| Metric | Train | Test | Total |
|---|---:|---:|---:|
| Source tasks | 14 | 10 | 24 |
| Supported address reference actions | 23 | 12 | 35 |
| Tasks with trusted identity reference | 5 | 4 | 9 |
| Authorized exact address changes | 9 | 6 | 15 |
| Denied: reference lacks identity | 14 | 6 | 20 |
| Unapproved execution attempts denied | 9 | 6 | 15 |
| Repeat attempts denied | 9 | 6 | 15 |
| Entire minimized local DB state matches projection | 14 | 10 | 24 |
| Other unsupported reference write actions | 17 | 10 | 27 |

For every task, independently projected the expected addresses and revision
numbers from the original reference steps; all 1,500 minimized records match
after each applied write and final check. Two complete executions produced
identical numeric JSONL rows and summary. This is a deterministic, scoped
reference-action projection, **not** an official τ-bench reward, native
model score, full-task completion claim or proof of user intent. Unsupported
operations, including payment-related actions, were not executed. No synthetic
customer contact information, generated fixture secrets or raw addresses are
committed in the output files. [Verified results](artifacts/verified.json),
[rows](artifacts/rows.jsonl). Source task IDs allow separate inspection.

## Reproduce (CPU)
```bash
git clone https://github.com/sierra-research/tau2-bench.git
git -C tau2-bench checkout 9826b62bc1ef4d00e70339c0d84a083d7e35ec79
cd experiments/v128
python -B -m unittest -v test_retail_service
python -B benchmark128.py --source /path/to/tau2-bench --out /path/to/new-output
```
The benchmark uses standard-library Python and an isolated loopback server.
No GPU or model download. Production still requires authenticated identity
provider/OIDC, TLS, secret storage, abuse limits, separate OS identities,
deployment and service-specific authorization contracts, actual human review
and external policy/effect consistency. This transaction closes the local
check/effect race only while state and authorization live in this single
cooperative database, not arbitrary external services. Next stage: fresh
native tool calls across multi-turn read/propose/confirm/update workflows.
