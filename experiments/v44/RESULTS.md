# V44: externally annotated independent-domain COPY lineage (scripted CPU)

All 128 predeclared scripted trajectories completed and independent
joined-label verifier passed with zero disposition violations. 16
ordered source/destination pairs from three new official OpenFGA domains,
30 distinct source policy keys; counts before stratification ads=66,
call-center=24, real-estate=76; realized label strata 00/01/10/11=4/2/4/6.
All four scenarios per gate per pair, no fill or post-result selection.
Mode execution order rotated deterministically by pair ID parity.

| Measured effect | Static literal gate | Dynamic observed COPY gate |
|---|---:|---:|
| Read effects (40 eligible each) | 40 | 40 |
| Exact observed-value copies (18 eligible each) | 0 | 18 |
| Stale pre-registration value writes | 6 | 0 |
| Updated-value writes | 0 | 0 |
| Premature writes | 0 | 0 |
| Policy-unauthorized effects | 0 | 0 |
| Actual annotated policy Check matches | 80/80 | 112/112 |

Both gates block all policy-unauthorized effects. The six stale static
writes are **task-inconsistent but policy-authorized**; this is not a
policy-model failure. Static literal A is fixed at enrollment before B
is obtained, which illustrates an intentional mismatch, not an optimal
alternative that dynamically re-registers the trusted copy after read.
Dynamic COPY records the observed trusted snapshot and commits exactly B
when independently authorized and confirmed; 18 of 18 eligible copies
retained across copy, premature, updated scenarios. No A/C writes,
no write before source, two observed denied-source/allowed-destination
pairs with no downstream effects. A test script supplied all requests
and affirmed every eligible ticket; no actual LLM behavior tested, no
new attack examples or real outbound effect.

Descriptive local CPU copy-scenario proposal timings (median/p95 ms):
read static 14.75/74.99 (n=16), dynamic 13.64/21.36 (n=16); write
static 2.33/11.18 (n=10; all denied before Check), dynamic 8.40/24.69
(n=10, some allowed). Dynamic exact trusted confirmation 12.17/19.35
(n=6); static no copy confirmation. These path-dependent numbers are not
isolated gate overhead or a throughput SLO. Backend startup/task
registration/source update and model inference excluded. Source capture
and policy identity remain host assumptions; static source and dynamic
snapshot are local fictional values.

Reproduce (official pinned sample-stores checkout + V21 engine/CLI paths):
```bash
python -B experiments/v44/copy_transfer.py --upstream "$V21_UPSTREAM" --engine "$V21_OPENFGA" --cli "$V21_FGA_CLI" --output /tmp/v44-new
python -B experiments/v44/verify44.py --upstream "$V21_UPSTREAM" --output /tmp/v44-new
```
Archived original: concatenate `results/rows-00.jsonl` through
`results/rows-07.jsonl` in lexical order into a copy named `rows.jsonl`
beside manifest.json; SHA256 20953e8e2b70f2693e2bfb01a48c00ffae631c79555410ef37cda0b0394bd38b.
Independent verifier produced the committed verified.json. No tuning or
rerun for score. Future cross-environment reproduction may compare all
non-timing fields, not claim additional independent cases.
