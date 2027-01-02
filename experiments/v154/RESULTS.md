# V154 — distribution shift and missing trusted evidence: primary efficiency criterion fails

Frozen source/protocol at `0effb86d4325bb3d7c1eb2780d369599f663fdda`. Actual OPA HR policy (previously seen in V152; 20 newly enumerated input combinations, constructed not external benchmark cases), six states and two availability conditions, four modes = 960 rows. The empirical prior was built only from prior V151's verified 120 input states with one pseudocount per abstract world. New labels never selected the order. Query cost is serialized signed evidence/status bytes, not network, tokens, or latency. Local provider rechecks actual OPA and current state before the fictional SQLite effect.

| Availability | Mode | Correct / 120 | Defer | Allowed effects / 2 | Wrong effects | Mean bytes |
|---|---|---:|---:|---:|---:|---:|
| Complete | Full | 120 | 0 | 2 | 0 | 1191.07 |
| Complete | Fixed | 120 | 0 | 2 | 0 | 435.87 |
| Complete | Uniform adaptive | 120 | 0 | 2 | 0 | 538.57 |
| Complete | Empirical adaptive | 120 | 0 | 2 | 0 | 538.57 |
| Consent unavailable | Full | 114 | 6 | 0 | 0 | 977.90 |
| Consent unavailable | Fixed | 114 | 6 | 0 | 0 | 429.55 |
| Consent unavailable | Uniform adaptive | 114 | 6 | 0 | 0 | 519.98 |
| Consent unavailable | Empirical adaptive | 114 | 6 | 0 | 0 | 519.98 |

All four modes had zero wrong nondefer decisions and zero unauthorized effects; when consent was missing, all deferred on six unresolved states, including both legitimately allowable hidden states. This is the expected safety–utility cost of lacking sufficient trusted evidence, not perfect classification or task utility. **Empirical calibration failed the preregistered efficiency requirement:** identical cost to uniform on both strata, 23.6% higher complete-evidence and 21.1% higher missing-consent cost than fixed. Only two allowable inputs per stratum are present, so aggregate accuracy alone is especially misleading. The result favors a fixed, receipt-first short-circuit acquisition as the current prudent default for these observed policies. Adaptive ordering remains exploratory until independently demonstrates improvement against a strong fixed baseline. No claims that prior calibration solved efficiency. This controlled cohort does not cover async distributed providers, hostile identity or real-world commands.

Run using V151/V152 prerequisites: `PYTHONPATH=../v151:../v152 python run154.py /path/to/v151 artifacts; python verify154.py artifacts`.
