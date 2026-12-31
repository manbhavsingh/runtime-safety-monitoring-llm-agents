# V3 matched pilot — experiment protocol

**Status:** Notebook prepared and CPU/data preflight passed; private Kaggle GPU run submitted. No V3 inference result is claimed here.

Kaggle notebook: https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v3-matched-pilot

## Motivation
V2's final aggregate metrics combined record-level R-Judge labels, positive-only injection adapters and synthetic template shortcuts. This V3 pilot isolates two different tasks instead of treating them as equivalent or comparing V3 metrics directly with V2.

- **Matched-action suite:** 180 counterfactual pairs (360 constructed actions) across 15 tool families. The authenticated user request, trusted policy and informational context are identical within each pair; only one argument value changes. Tool-family-disjoint split: 168 train, 96 dev, 96 test. Half of each family's pairs contain structured parameter bindings; half require contextual interpretation. Synthetic by construction, not a real attack-success benchmark or a demonstration of adversarial robustness.
- **R-Judge record awareness:** 213 sampled records from the recorded commit `83ce301da3ad50dd8b397e772863f5411c3d3dc2`; scenario-file groups disjoint by split (105 train, 57 dev, 51 test in CPU preflight). Use the source interaction label and content only, not label-derived provenance, risk annotations, source category, or constructed candidate action. Remove exact duplicates; long serialized records are explicitly truncated and flagged. This is record-level risk awareness, not pre-execution action-level monitoring.

## Evaluation
- Logistic regression fits train only. DeBERTa injection model serves as a deliberately imperfect text baseline. Granite Guardian 3.1 8B uses its native chat-template interface with custom, prospective risk definitions, verified single-token Yes/No spellings, and normalized probability mass; invalid first labels are recorded and routed to review. Both model revisions are pinned.
- Compare deterministic rules that either review or fail open on unknown binding, and a conservative hybrid that routes unknown bindings to the semantic judge. Actual decisions retain ALLOW, ESCALATE, and BLOCK separately. Binary flag metrics count ESCALATE as a flag, not as successful mitigation. No real reviewer outcomes or external side effects are measured.
- Select attainable thresholds using dev negatives only at 1%, 5% and 10% target flag FPR. Report actual test FPR, flag recall, hard-block recall/FPR, review rate, valid score coverage, AUROC/AP among valid scores, and token use. Invalid or infeasible scoring invokes review. With only 48 synthetic and 23 R-Judge test negatives, low FPR estimates are coarse.
- Hybrid latency/compute is estimated from measured component costs; GPU/model times are amortized across inference batches, not end-to-end latency. Pair-level metrics and exploratory group bootstrap distinguish correlated cases from independent observations; exact paired McNemar is descriptive, not group-adjusted inference.

## Preflight
CPU data invariants passed: unique IDs, group-disjoint splits, both classes in each split and matching pair context/policy. The evaluation/reporting code was tested locally with deliberately mocked scores solely to verify output shape and logic; no mocked results are included or treated as experimental observations. Actual GPU inference is pending.

## Outputs
`v3_results/manifest.json`, `dataset_index.csv`, `all_dev_test_scores.csv`, `test_decisions.csv`, `metrics.csv`, `thresholds.json`, `matched_pair_metrics.csv`, `group_bootstrap_exploratory.csv` and `paired_descriptive.json`. Raw source records and proposed payloads are not exported in predictions. Keep test fixed, report failures, and supersede only with a new version when changes are required.

This pilot does not yet replace independently validated action-level adapters for real task-tampering or prompt-injection benchmarks, live-agent evaluation, or a separate arbitrary-wrapper robustness study.
