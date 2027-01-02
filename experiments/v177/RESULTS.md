# V177 — model-free RL for uncertain evidence acquisition
Frozen protocol/code/cohort 91926c1106d0c14e14ac817fd104cf90b2a211d7; training weights/fixed orders frozen prior to test at 5c53ba7446fccee0cec83ce9f8910267b5fe5eae. Optimized V176 rule planner remains default; this is a separate scheduling diagnostic for the existing six-field fictional authorization task. 3,000 training draws and 200,000 modeled episodes, exact signed canonical response costs from V159; no LLM training. Q learner chooses field or safe stop, using only context label, authenticated history and reserved byte budget. Independent all-world certificate enforces correctness, actual SQLite provider checks freshness and current policy before effects. Metric: 4 for verified ALLOW, 1 other verified verdict, zero DEFER, minus .00025 per evidence body byte. No safety label predictions from RL; source profile is scheduling-only. Training reward first 10k mean .09547 and last 10k .60761. All three budgets (640,1450,2500) evaluated. Distinct world+availability pairs held out by hash; 360 test presentations spanning three profiles, matched and shifted multi-outage distributions, 220 unique world/mask groups across strata, 5,400 modeled arms. 72 preselected held-out presentations also evaluated as 1,080 actual signed HTTP acquisitions; separate fresh SQLite provider for each effect; 3,155 actual HTTP evidence queries, 102 authorized effects across overlapping comparator arms. The test is finite and simulated, not real agents or deployment.

## Overall held-out modeled results
Each mode has 1,080 budget/presentation instances, 105 true ALLOW opportunities. More correct resolutions/retained ALLOW preferable; lower bytes only when coverage comparable; reward explicitly trades them off.

| Mode | Correct resolved | Retained ALLOW | Total bytes | Mean reward |
|---|---:|---:|---:|---:|
| RL Q-learning | 544 | 22 | 475849 | .4547 |
| Empirical context Bellman | 571 | 24 | 506431 | .4781 |
| Uniform prior Bellman | 597 | 27 | 488495 | .5147 |
| Best fitted fixed | 600 | 24 | 767790 | .4445 |
| Random | 451 | 19 | 984528 | .2425 |

RL uses 2.59% fewer unconditional bytes than uniform Bellman but resolves 53 fewer and retains 5 fewer ALLOWs. Worse, **on the 527 jointly resolved instances, RL spends 257,307 vs 244,142 bytes (+5.39%)**. This is not an efficiency win. Reward paired mean RL minus uniform -.0600, descriptive 95% bootstrap at world/mask cluster [-.1154,-.0203]. Uniform remains strongest reward comparator. RL beats fixed/random by reward, not the strongest adaptive comparator. Matched mean reward RL .4920 vs uniform .5510; shifted RL .4173 vs uniform .4784. Conditional on different prior/objective than exact V159 lexicographic optimum; no theoretical contradiction. At 2500 bytes, RL retained 184 resolved vs uniform 220 (both denominators 360), a coverage problem consistent with limited exploration of longer retrieval branches and conservative zero-valued unseen-state stop. This diagnosis is an inference, not proven causality; no post-test retuning. The empirical-context DP also loses to uniform (unknown unseen histories and distribution shift), showing the importance of strong priors.

## Actual signed local HTTP validation
Each arm 216 acquisitions (87 true ALLOW); model and transport matched exact decisions, bytes, queries for all 1,080.

| Mode | Resolved | Actual authorized effects | Bytes | Mean reward |
|---|---:|---:|---:|---:|
| RL | 106 | 20 | 122307 | .6270 |
| Empirical Bellman | 108 | 21 | 129178 | .6422 |
| Uniform Bellman | 112 | 23 | 127093 | .6909 |
| Fixed | 112 | 21 | 174964 | .6077 |
| Random | 87 | 17 | 216618 | .3882 |

On jointly resolved actual acquisitions 102, RL 66,523 vs uniform 63,307 bytes (+5.08%). The smaller matched subset is near tie by scalar reward, but shifted subset loses; neither supports an overall advantage. All 5,400 modeled and 1,080 actual rows independently audited for sound verdict, no byte-budget breach and effect count. Actual max cumulative body bytes 1,736, never exceeds assigned budget. 25 focused tests passed. Four actual positive-control acquisitions with learned policy tested revoke before commit (zero effects), mixed snapshot epoch (defer), expired claim (zero effects) and replay (one valid effect, second denied). They are narrow controlled mutations, not real provider assurance.
 
Independently repeated training and evaluation from frozen sources: weights, training summary, fitted fixed orders, modeled JSONL, HTTP JSONL and chaos results all **byte-identical** (repeat.sha256). Raw compressed per-arm records in artifacts/, verifier checks all 6,480 acquisitions. No real external action. Conclusion: do not replace existing budgeted proof selection with learned policy. RL can schedule queries and abstain, but in this known small finite abstraction exact adaptive planning is stronger. Future test should consider larger independent evidence sets, unknown cross-provider reliability/costs, and online-learning regret vs robust adaptive baselines; preserve hard certificate and effect gate.
