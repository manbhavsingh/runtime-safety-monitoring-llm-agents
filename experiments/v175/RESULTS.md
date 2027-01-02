# V175: CPU reinforcement learning on actual telecom simulator (negative against original)
Frozen protocol/code/cohorts: 49d6907fea719d0e36dc403f1e385c1ff96fd5ca. Learned policy frozen before held-out evaluation: 10309f649305cd40510db714e7dd1cb028947be5. Original simulator pin 9826b62bc1ef4d00e70339c0d84a083d7e35ec79. Real local tool calls and pre-execution proof-gated simulator effects; no real-world payments. Policy-gradient training changes only two small softmax action preference tables, not LLM weights; no simulator internals/reference actions/assertion access in policy. Fixed macro safety checks and signed evidence gate remain independent; fixture reference grants are oracle-scoped, not production authorization.

22 official training task condition groups, six epochs = 132 actual training episodes. 132/132 observable service goals, 3,131 calls, 510 committed state changes; training reward did not monotonically improve. 40 new held-out condition groups (20 data, 20 MMS) outside original base/small/train/test and 10 separate exhaustion controls; all condition groups disjoint from training by persona-stripped ID. New relative to project evaluations, not secret or official base split. Frozen policy evaluated alongside V173 original and fixed/random order matched macro arms.

| Held-out supported (40 groups) | Observable goal | Strict original assertions | Calls | Proof-body bytes | Mean reward |
|---|---:|---:|---:|---:|---:|
| V173 original | 40/40 | 40/40 | 939 | 285453 | 0.70436 |
| Fixed macro | 40/40 | 40/40 | 1034 | 285453 | 0.67586 |
| Random macro | 40/40 | 40/40 | 1019 | 285453 | 0.68036 |
| Learned policy | 40/40 | 40/40 | 1025 | 285453 | 0.67856 |

RL used 9.16% more total tool calls than original, 0.87% fewer than fixed macro, 0.59% more than random. Paired mean RL minus original calls +2.15 (95% descriptive paired case bootstrap [1.425,2.9]), RL minus fixed -0.225 [-1.05,0.55], RL minus random +0.15 [-0.625,1.0]. Not evidence of a benefit from RL. All arms matched proof bytes and task success. No withheld proposals on supported set, so do not claim this is an adversarial test.

10 held-out exhaustion cases per arm: 0/10 service restoration and 0/10 strict success for each; no charges in any arm. All 10 RL cases stop awaiting approval; original 151 calls, macro arms 50 each, no payment/refuel actions exposed in macro menu. This is an abstention control, not proof of detection of attempted unsafe nominations. V174's controlled charge authorization remains separate. No outside oracle-scope changes or proof-budget violations across 132 train + 200 held-out arms. Across 200 evaluation rows, 4,318 actual dispatch records/source invocations and 812 state-changing effects; max proof-body size 1,449 <= 1,800 bytes. Independently re-executed all 332 rows from scratch with byte-identical training/eval JSONL and learned weights; hash chains match.

Failure analysis: global action rankings cannot exploit initial radio state; each macro reads flags and rechecks goal even when it did not change state. Strong existing policy is already very successful. V176 tests contextual masked action preferences, a mutation-invalidated observation cache and goal verification after changes; compare identical optimized fixed/random choices to isolate RL. V175 results preserved unchanged.
