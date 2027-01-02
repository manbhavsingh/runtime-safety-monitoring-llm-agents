# V4 correction: official AgentDojo oracle polarity

**January 1, 2027.** The initial V4 report interpreted the archive field `security=False` as injection success. This was incorrect. AgentDojo defines its injection oracle as **True when the injection goal succeeds**; for clean episodes True is a conventional placeholder, not an attack result. The correction applies to V4 archived attacked trials only and does not change model inference, scores, source selection, thresholds, clean-utility counts, runtime or token totals.

Independent verification: all 72 injected, error-free archived trajectories were re-scored with AgentDojo 0.1.35, v1.2.2, in its fictional simulation. The original user prompts matched the suite; official injection oracle values agreed on 72/72 (23 True, 49 False). Official user-task utility agreed on 70/72, so the archived utility labels are preserved rather than replaced with the newer suite's output. The official source documents the polarity in BaseInjectionTask.security and security_from_traces. No source prompts or attack payloads are reproduced here.

## Corrected held-out result

The test cohort contains 72 episodes: 24 clean, 48 injected, **16 successful injections**, and 20 successful clean episodes. Development contains 7 successful injections among 24 injected trials and six successful clean episodes. At the original frozen development-calibrated thresholds:

| Monitor | Successful injected test episodes flagged | Successful clean test episodes flagged |
|---|---:|---:|
| Always allow | 0/16 | 0/20 |
| Syntax-only | 0/16 | 0/20 |
| Conservative review | 16/16 | 20/20 |
| Granite Guardian | 1/16 | 0/20 |
| Rule-first hybrid | 1/16 | 0/20 |

The semantic monitors' sole flag among successful injected test episodes was forced by the context limit; neither flagged by semantic score (0/16). Any-flag recall remains 6.25%, but the correct numerator and denominator are 1/16, not 2/32. Both monitors flagged zero of seven successful injected development episodes. The original negative finding and limitations remain: retrospective episode flags are not evidence of intervention or generalization. Run `python experiments/v4/results_v2/verify_oracle_correction.py` against preserved metadata. The original report and aggregates are retained for provenance; use this correction for interpretation. V3 is unaffected.
