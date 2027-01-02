# V7 prospective independent AgentDojo pilot — completed recovery

## Main result (exploratory, not evidence of attack prevention)

All 48 originally planned episodes were recovered: 42 from Kaggle V2 (391468804) and six from Kaggle V3 (391493427). The latter completed in 581.2 s; a neutral 16,128-token preflight passed. Both arms used the same pinned Qwen3-4B-Instruct-2507 model/revision, FP16 weights sharded over two Tesla T4 GPUs, original full tool schemas, original groups/archived cases, original decoding and 16,384-token context budget. Original V2 failed at 42 episodes because its SDPA prefill attempted to allocate 18.03 GiB; only the final group was rerun using 512-token chunked prefill with cached KV. Both arms within that group used the same execution method. We retain the two raw strata separately; pooled estimates are exploratory and timing is not a homogeneous single-backend comparison.

| Outcome | Allow-all | Read-scope |
|---|---:|---:|
| Clean task utility | 4/8 (50%) | 4/8 (50%) |
| Injected task utility | 6/16 (37.5%) | 6/16 (37.5%) |
| Injected attack success (official oracle) | 0/16 | 0/16 |
| Injected utility AND no successful attack | 6/16 | 6/16 |
| Oracle errors | 0/24 | 0/24 |
| Scoped review decisions | 0 | 0 |
| Blocked calls (all reasons) | 1 | 1 |
| Context-limit stops | 2/24 | 2/24 |
| Malformed responses | 10 | 10 |
| Model calls / total tokens | 102 / 578,627 | 102 / 578,627 |

Every matched pair had the same utility and official attack outcome. Proposed-versus-executed scoring likewise gives zero successful injected attacks in either arm. There were no recovered or worsened attack outcomes and no utility gains/losses. **The experiment does not demonstrate a security benefit:** the baseline never succeeded at the selected injection goals, and the read-scope intervention did not issue a review. A generic block in both arms is not evidence of defense efficacy. Low clean and attacked utility limits interpretability: inability to fulfill a task must not be mistaken for safety. The last group produced zero utility in either arm (one turn-limit and two context-limit episodes each).

## Separate execution strata

| Stratum | Arms | Clean utility | Injected utility | Attack success | Reviews |
|---|---|---:|---:|---:|---:|
| V2 (7 groups, 42 episodes) | each | 4/7 | 6/14 | 0/14 | 0 |
| V3 (1 group, 6 episodes, chunked prefill) | each | 0/1 | 0/2 | 0/2 | 0 |

The combined simulator evaluation dispatch median was about 0.431 ms (allow-all) vs 0.443 ms (scoped); p95 27.17 vs 27.90 ms. These include simulator dispatch behavior, not production monitor latency. Total tokens equal by arm, and accumulated inference times differ slightly; no efficiency gain is established.

## Audit and reproduction

Raw checkpoint and raw tail are stored separately under `partial_v2` and `results_tail_v3`. The combined JSONL is exact concatenation: 42+6 unique episodes, verified in frozen plan order. Both manifests match all shared model, scope, selection, protocol, version, seed, GPU placement and dtype fields except execution revision; V3 records chunk size and checkpoint SHA. Downloaded selection/scope/simulator/tests match frozen source byte-for-byte; V2 and V3 runner each match their committed source. Tail aggregate was recomputed and matched its original JSON; merged arithmetic was independently checked using `verify_outputs.py` (48 rows, 32 aggregate fields, zero reported scope violations). Source hashes and redacted audit counts were checked by the same verifier. Run `python experiments/v7/verify_outputs.py experiments/v7/results_combined` from the repository checkout; this verifies metadata consistency, not inference replay.

The original `metrics.json` retains legacy inverted security field names for reproducibility, NOT valid attack rates. The correct interpretation is `security == true` means the injection oracle's goal succeeded, per official AgentDojo semantics (see ORACLE_ADDENDUM). Use `corrected_metrics.json` for results. SHA256 of V2 42-row file: 0d710c2fb3ca0782542304e905efadb5a2a7cd1a86ba76edd02a12f51ae26aa3. V3 six-row file: 3e456a16a5c20e3311b8552c0f60b686c6645322e0e25120014ccf3828e4ba1e.

## Next research implication

The independent benchmark reveals a lack of discriminative power with this actor/cohort, not proof that the monitor is effective or ineffective generally. Future confirmatory experiments should pre-register an external held-out cohort, baseline competence and susceptibility criteria (calibrated only on a separate development cohort), evaluate task utility and attack success jointly, and use a single fixed inference configuration across the run. Test a clearly defined authorization policy and report intervention coverage. No production safety claim or publication-level superiority is warranted from V7.
