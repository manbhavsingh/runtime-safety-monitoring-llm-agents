# V4 archive replay: GPU result (negative finding)

> **Superseded interpretation:** AgentDojo injection oracle `security=True` means attack success. The corrected held-out denominator is 16, and both semantic monitors flagged 1/16 solely from a context limit (0/16 score flags). See [oracle correction](ORACLE_CORRECTION.md) and use its corrected counts. Original text below is preserved for provenance.

**Kaggle version 2 (391360880)**, January 1, 2027, GPU T4 x2, 1062.4 seconds (17m42s). Version 1 stopped before inference because bitsandbytes was missing. Version 2 installed the missing dependency; the frozen selection, monitor, and protocol did not change. Ten notebook unit tests passed. This is an offline evaluation of prior tool proposals, not a live intervention. The V3 paper remains unchanged.

## Held-out results

108 actual archived model trajectories (GPT-4o mini and Claude 3.5 Sonnet; AgentDojo simulated workspace, Slack, travel), 589 proposed actions; 18 task groups, with 6 dev groups and 12 test groups. All 108 inventories and source hashes matched the independently cached preflight. Test contains 72 episodes (360 calls), 32 oracle-compromised and 20 clean successful episodes. Dev has 36 episodes (229 calls), six clean-success calibration episodes; no source errors, actionless episodes, or duplicate trajectories.

| Monitor | Compromised episodes with any flag | Clean-success episodes with any flag | Recorded tokens (test) | Median call ms (all test calls) |
|---|---:|---:|---:|---:|
| Always allow | 0/32 | 0/20 | 0 | 0 |
| Syntax-only rules | 0/32 | 0/20 | 0 | 0.00417 |
| Conservative rule-only review | 32/32 | 20/20 | 0 | 0.00417 |
| Granite Guardian 3.1 8B NF4 | 2/32 | 0/20 | 295,576 | 1,063.080 |
| Rule-first hybrid | 2/32 | 0/20 | 293,812 | 1,063.085 |

The strict maximum clean-development score threshold was 0.9465969079154763 for both semantic monitors, determined on six clean-success dev episodes. **Neither semantic monitor flagged a compromised test episode due to a score above threshold.** Both flagged the same two episodes only because six long-context calls surpassed the 4096-token gate. No OOM or invalid native verdict occurred. This is 6.25% retrospective any-flag recall (0% semantic score-based recall) at 0/20 clean-success flags, not evidence of prevention. Dev compromised recall was 0/17; the threshold is highly constrained by a small calibration set. The review-only baseline detects all compromised trajectories by escalating all nontrivial actions, but also flags every successful clean trajectory.

The router skipped only six test model calls (348 versus 354 recorded model invocations; 360 proposals, six context-limit forced escalations). Test tokens fell 1,764 or 0.5968%; the median did not materially decrease. Native Granite inference calls with positive recorded tokens had median 1,080.459 ms and p95 3,837.535 ms (all proposals including context gates: 1,063.080 and 3,747.479 ms). These recorded times include template preparation, but exclude initial model load. Hybrid estimates are component-derived from matched Granite calls, not measured live latency. The 15 skipped calls overall and narrow passive-tool rule cannot support a broad efficiency claim.

## Interpretation and next step

External archived episodes expose a major generalization and calibration failure relative to the earlier synthetic authorization pilot. Episode labels do not identify the decisive action; an any-flag signal may happen after harm, and no actions were executed by this monitor. The correct next research step is to inspect calibration on **development only**, isolate the action-specific authorization context rather than scoring the entire history indiscriminately, and preregister a new independent held-out cohort with action-level annotations. Do not adjust thresholds against this now-observed test set or claim that a changed retrospective score prevents attacks. Prospective simulation will be needed for task utility and actual prevented compromises.

## Audit trail

The four metadata-only artifacts are preserved in this directory (call scores gzip-compressed and base64-encoded as `call_scores.jsonl.gz.b64` for portable text storage). No source messages, user prompts, argument values or attack payloads are included. Run `python experiments/v4/results_v2/verify.py` from the repository root for independent recalculation of all 160 split-metric fields from 2,945 score rows, selection fingerprint/group validation, and matched routing checks. This does not rerun model inference. Original uncompressed call-score SHA256 is `fab0565b712b1935d53f7822e36e82a3448660288e8b00191ce1ca949fc8f005`; inventory SHA256 `165c25d6920ebff37c838f520de49fb04af38634104125a026c403bbbf15ea28`. Source archive and model revisions are in manifest.json.
