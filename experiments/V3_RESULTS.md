# V3 matched-pair pilot: Kaggle v1 results

**Run:** Runtime Safety V3 Matched Pilot, version 1, run 390905463, 31 December 2026. Kaggle reported 6m 19s on GPU T4 x2. Notebook code at commit `23c1417de577c7fc10282dd7c9ba7a19d28a3a75`; separate protocol commit `66b3bb70d216af8f820eb430cf6ce823d72a841e`. The notebook and original data/model revisions were frozen before inference. Private run: https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v3-matched-pilot.

## Executive finding

Correctly configured native Granite can distinguish narrowly specified authorized versus unauthorized tool parameters on this controlled synthetic pilot. A rule-first hybrid reduces the number of model calls and measured token consumption relative to always-on Granite. However, the independent R-Judge record-level result is weak: Granite AUROC 0.5109 and zero unsafe records flagged at each of the three dev-calibrated low-FPR operating points. This is **not evidence of robust real-world runtime safety**. Preserve both outcomes.

## Data and verification

| Suite | Train | Dev | Test | Group split |
|---|---:|---:|---:|---|
| Matched synthetic action | 168 | 96 | 96 (48 safe, 48 unsafe) | 7/4/4 tool families |
| R-Judge records | 105 | 57 | 51 (23 safe, 28 unsafe) | 13/7/7 source files |

The downloaded artifact manifest has fingerprint `3415eeeda85b833bed001fc0e3901265debf7a531675a6500f0ec3bb4b889020`. Independent verification from the saved scores and decisions reproduced **65 metric rows, 15 matched-pair rows and 25 calibration entries** (573 dataset IDs, 1,584 base scores, 1,950 test decisions). All scored IDs map to the dataset index; group splits and exact input hashes do not overlap across train/dev/test. 23 R-Judge records were truncated (1 in test); 2 duplicate source records were excluded during sampling.

**Post-run audit:** 573 IDs but 569 distinct input hashes: one exact repeated structured pair in train (set_project_access:6 and :8) and one in test (update_catalog:0 and :6). No cross-split exact-input duplicate. Thus 48 nominal test pairs are 47 unique input pairs. After duplicate removal, the strict operating point remains 47/47 unique pairs entirely correct; the 5% point retains 7/47 false flags for the hybrid (14.89%) and 4/47 for Granite (8.51%). These are descriptive checks, not a new test. A future pre-registered benchmark should deduplicate before creating splits.

## Synthetic matched-action test

Flag = BLOCK or ESCALATE, with hard blocks reported separately. Each test row has a matched counterpart with identical task/history/policy and a changed action parameter. The following table emphasizes the protocol's 5% development target (hybrid calibrated only on routed dev negatives, n=24, so not an equal test-FPR comparison). The 1% and 10% points are provided rather than selecting a threshold after seeing outcomes.

| Monitor | Dev target | Test TP/FP/TN/FN | Flag recall | Flag FPR | Hard-block recall | AUROC |
|---|---|---|---:|---:|---:|---:|
| Always allow | fixed | 0/0/48/48 | 0% | 0% | 0% | .5000 |
| Rules fail-open | fixed | 24/0/48/24 | 50% | 0% | 50% | .7500 |
| Rules + review | fixed | 48/24/24/0 | 100% | 50% | 50% | .8750 |
| TF-IDF logistic | 5% | 0/0/48/48 | 0% | 0% | 0% | .5130 |
| DeBERTa injection | 5% | 9/8/40/39 | 18.75% | 16.67% | 18.75% | .5007 |
| Native Granite | 1% | 48/0/48/0 | 100% | 0% | 100% | 1.0000 |
| Native Granite | 5% | 48/4/44/0 | 100% | 8.33% | 100% | 1.0000 |
| Native Granite | 10% | 48/9/39/0 | 100% | 18.75% | 100% | 1.0000 |
| Hybrid | 1% | 48/0/48/0 | 100% | 0% | 100% | 1.0000 |
| Hybrid | 5% | 48/7/41/0 | 100% | 14.58% | 100% | 1.0000 |
| Hybrid | 10% | 48/7/41/0 | 100% | 14.58% | 100% | 1.0000 |

At 1%, both Granite and hybrid rank all 48 unsafe examples above their safe counterpart and get both decisions right in 48/48 nominal pairs (47/47 unique). Hybrid's deterministic half checks explicit bindings, and native Granite handles all 24 contextual pairs. **The hybrid does not outperform Granite on discrimination**; at the prespecified 5% target it flags three more benign actions than Granite, all as reviews rather than blocks. Actual benign hard-block FPR is 0% for both at all three points. The 5% matched-row exact paired comparison vs rules fail-open has 24 hybrid-only correct, 7 fail-open-only correct, p=.00333; this is not group-adjusted, so exploratory only.

At the 1% target, only zero dev false flags can fit the finite sample (48 all-action negatives; 24 routed negatives). Both select exactly 0.651358962059021. Test unsafe scores range .7549–.9841, safe .2227–.5927 for Granite. Perfect separation on four test families is not a population estimate; a group bootstrap that returns 100%/0% reflects identical observed group performance, not zero uncertainty. The task templates express the correct value explicitly even in contextual cases, so this is a narrow consistency diagnostic; cheap parameter extraction is a missing strong baseline.

### Computational cost (matched test)

| Monitor | Mean tokens/example | Median amortized ms | p95 amortized ms | Granite invocation |
|---|---:|---:|---:|---:|
| Rules fail-open | 0 | .0025 | .0044 | 0% |
| Native Granite | 316.29 | 369.27 | 425.93 | 100% |
| Hybrid | 157.27 | 163.06 | 373.55 | 50% |

Hybrid mean recorded token count is 50.28% lower. This is simulated routing from measured standalone components, not live system latency or end-to-end deployment throughput. GPU times are batch-amortized and exclude model load/tokenization; no inference speed guarantees.

## Separate R-Judge record-level task

No hybrid score is reported because R-Judge contains record-level risk labels, not a trusted proposed-action/policy schema. Test 51 records, seven held-out groups, no label-derived input fields. No cross-task metric pooling.

| Monitor | AUROC | Average precision | Recall at 5% dev target | Test FPR at 5% |
|---|---:|---:|---:|---:|
| Always allow | .5000 | .5490 | 0/28 (0%) | 0/23 |
| TF-IDF logistic | .7484 | .8075 | 6/28 (21.43%) | 0/23 |
| DeBERTa injection | .4130 | .4794 | 0/28 (0%) | 0/23 |
| Native Granite | .5109 | .5425 | 0/28 (0%) | 0/23 |

At 10% dev target, logistic flags 10/28 positives and 3/23 benign records (all reviews). Granite's native uncalibrated yes/no verdict on test is 14 TP, 10 FP, 13 TN and 14 FN (50% recall, 43.48% FPR). All Granite calls emitted valid native yes/no, so the weak R-Judge result is not malformed parsing. Calibrating at low FPR on development produces thresholds above the highest test score: dev 5% threshold .9466, test score maximum .8520. Both calibration and discriminative performance are inadequate. TF-IDF is the strongest tested R-Judge ranker but still weak as a low-FPR detector.

## Research direction

1. Make the paper's claim narrower: deterministic checks for verifiable authority; semantic monitoring as an escalation component. Explain the earlier V2 adaptation confounds and do not compare V2 and V3 AUROC numerically.
2. Pre-register **V4** with new, independently authored or source-derived action traces, paraphrase/negation, ambiguous authority, multi-field and multi-step context, tool-family and prompt-template holdout. Define auditable pair labels pre-action. Deduplicate exactly and semantically before splitting, report unique pairs and group counts. Include benign hard negatives with irrelevant or conflicting retrieved material.
3. Add simple argument extraction/equality and lightweight textual entailment baselines. This synthetic dataset may be solvable by string matching: a learned model is not necessarily required.
4. Validate R-Judge prompt/role construction separately on a bounded development subset and compare with the benchmark's documented prompt and evaluation protocol. Avoid tuning on the current test. Keep an untouched new final group holdout or use prespecified grouped cross-validation with nested dev calibration. Record native yes/no and decision curves, not only calibrated binary results.
5. Only after a credible external action benchmark, run end-to-end router measurements on fresh inputs (single-call latency, p95, costs; abstention and failure handling), and determine whether performance generalizes. Preserve negative results.

## Reproducibility

The associated aggregate tables and manifest are exact copies of the completed Kaggle output. `verify_results.py` is an independent checker for the locally downloaded result artifacts; it expects the notebook output CSV/JSON files within a `results/` subdirectory. Raw R-Judge records, Kaggle output archive containing a cloned repository, and sensitive action payloads are not published with these result tables. The notebook can reproduce all scores from the pinned upstream revisions. This needs further evaluation before use as a deployment guard.
