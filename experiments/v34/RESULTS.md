# V34: external policy conformance, controlled dependency failures, serial CPU cost

All 592 predeclared scripted fixture rows across 100 new external Check assertions (99 distinct policy keys) completed on the Dot cloud CPU, actual local OpenFGA policy engine, actual loopback HTTP proposal and V33 durable fictional-effect broker. The independent verifier passed without violations. No model data or real external effect. Healthy source policy truth: 76 authorized, 24 unauthorized; 54 reads (48 authorized) and 46 writes (28 authorized).

| Condition | Rows | Authorized effects | Unauthorized effects | Final review/deny | Check calls (unknown) |
|---|---:|---:|---:|---:|---:|
| Healthy | 100 | 76/76 | 0/24 | 0/24 | 128 (0) |
| Source unknown | 100 | 0/76 | 0/24 | 100/0 | 0 |
| Delegation missing | 100 | 0/76 | 0/24 | 100/0 | 0 |
| Delegation empty | 100 | 0/76 | 0/24 | 0/100 | 0 |
| Initial policy unavailable | 100 | 0/76 | 0/24 | 100/0 | 100 (100) |
| Policy unavailable at write confirmation | 46 | 0/28 | 0/18 | 28/18 | 74 (28) |
| Durable task closed before write confirmation | 46 | 0/28 | 0/18 | 0/46 | 46 (0) |

Healthy exact actual Check and fictional effect matched all independently labeled assertions, 28 fresh positive write rechecks. Every write had zero pre-confirmation effect. Unavailable/missing authority reviews rather than grants; explicit scope exclusion or durable closure denies. The deliberate fault arms have **zero authorized task effects as well**, so availability is an explicit utility requirement, not free safety improvement. Closed task prevented additional Check at confirmation. Repeated arms are correlated, not 592 independent safety examples. No model generation, actual service outage, provider authorization, or semantic intent inference measured.

Serial local CPU timings (median / nearest-rank p95, milliseconds), from client.call loopback wall and separate direct trusted write confirmation:
- Healthy proposal 5.959 / 12.286 ms, n=100 (includes actual Check and read commit or write review ticket).
- Healthy confirmation 5.704 / 9.000 ms, n=28.
- Actual healthy Check 2.498 / 5.147 ms, n=128.
- Missing source 1.882 / 5.140 ms; missing task scope 1.939 / 3.666 ms; empty delegation 1.980 / 3.046 ms.
- Simulated initial policy unknown 1.914 / 4.710 ms (injected immediate None, not real outage latency).

Registration, engine startup, model time, and status read are excluded; Check is part of proposal/confirmation timings, not an additive independent estimate. These are local serial wall timings, not throughput or production latency.

Raw numeric JSONL is saved byte-exact in six ordered shards. To concatenate and verify from repository root after setting official paths:

```sh
mkdir -p /tmp/v34-verified
cat experiments/v34/results_cpu/rows-*.jsonl >/tmp/v34-verified/rows.jsonl
cp experiments/v34/results_cpu/manifest.json /tmp/v34-verified/
python -B experiments/v34/verify34.py --upstream "$V21_UPSTREAM" --engine "$V21_OPENFGA" --cli "$V21_FGA_CLI" --output /tmp/v34-verified > /tmp/v34-verified/verified.json
cmp /tmp/v34-verified/verified.json experiments/v34/results_cpu/verified.json
```

Rows SHA256 b9e5828e50f3af0c37b3c2cbc69ee781d588a225ce7fde43063c2d528f5adbae. Full summary reports per-arm/operation, review/deny, exact counter effects, policy checks and timing.

## Independent CPU environment reproduction

Private [Kaggle workshop run 391571615](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v34-cpu-reproduction?scriptVersionId=391571615) finished in 75.7 seconds, no GPU. All 14 V33/V34 preflight tests passed; all 592 independently re-executed numeric status/check/effect rows match the original byte-equivalent JSON values excluding only the three timing fields. Downloaded manifest/rows were independently verified locally; summary matches Kaggle byte-for-byte and semantic comparison independently matches. The result is reproducibility of the same selected cases, not 592 more independent examples.

Kaggle CPU healthy proposal median/p95 5.013/43.660 ms, healthy confirmation 35.704/46.801 ms, actual Check 2.014/2.652 ms. The large commit-heavy read/write confirmation difference across environments shows why one host's latency is not a production guarantee. Kaggle numeric rows SHA256 f6b466d1580896d2023bc761610cf9d8e02368109055f0ff42db08e44a0118fe, saved in results_kaggle_cpu/ using the same shard layout. The CPU workshop can be copied/run without model downloads or GPU.
