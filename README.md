# Pre-Execution Runtime Safety Monitoring for Tool-Using LLM Agents

**Author:** Manbhav Singh, LNMIIT Jaipur  
**Status:** Independent preprint draft, revised V3 (31 December 2026).  
**Paper:** [PDF](manuscript/main.pdf) | [LaTeX source](manuscript/main.tex) | [V3 protocol](experiments/V3_PROTOCOL.md) | [Verified V3 results](experiments/V3_RESULTS.md)

This project evaluates a rule-first action monitor with three decisions: ALLOW, ESCALATE, BLOCK. It examines authorization consistency and selective judging costs without executing real-world actions.

## Latest integrated runtime prototype (research branch)

See the [overnight research index](experiments/OVERNIGHT_RESEARCH_INDEX.md) for versioned evidence, genuine negative findings, external benchmarks and limitations. The original V3 manuscript is unchanged.

The research branch now connects trusted scope/provenance, typed immutable resource identity, independent exact review, durable fictional effects, and historical uncertain-outcome reconciliation behind a bounded localhost API.

### Quickstart: local fictional reference gateway (standard library)

```bash
python3 -B experiments/v20/typed_demo.py
python3 -B scripts/validate_overnight.py --stdlib-only
```

No GPUs, model downloads, credentials or external provider actions are required for the V20 demonstration. A correct read returns 200; a same-name different-account reference returns 403; a correct write requires independent confirmation before its exact fictional effect. A lost confirmation response is reconciled from a durable exact commit without repeating it. [V20 results and interface](experiments/v20/RESULTS.md).

### Research evidence and actual local policy authority

- [V15 actual-model frozen heldout](experiments/v15/HELDOUT_RESULTS.md): 48 prospective simulated episodes; exact unauthorized target effects fell from 4/12 to 0/12, but authorized outcomes fell from 9/12 to 6/12. This is an important utility limitation, not proof of universal safety.
- [V19 alternate actual actor](experiments/v19/DEVELOPMENT_RESULTS.md): development utility gate failed; no heldout run.
- [V21 independent OpenFGA authorization](experiments/v21/RESULTS.md): all 28 mapped official read/write policy Checks and fictional effects matched expectations; 19/19 authorized and 0/9 unauthorized. [V22 live policy-aware client](experiments/v22/RESULTS.md) demonstrates real local policy revocation during pending review; [V23](experiments/v23/RESULTS.md) tests single-host mediated mutation fencing.
- [V24 official context-aware MCP policy](experiments/v24/RESULTS.md): all 15 official contextual can_call Checks and fictional effects matched; 8/8 authorized and 0/7 unauthorized. Four same-subject/tool groups yielded five opposite-label context comparisons, all correctly enforced. This is policy conformance, **not an actual model test**.

Full consolidated regression passed 208 CPU tests with the optional pinned upstream checkouts and OpenFGA/CLI executables. For dependency and reproduction instructions see each report and the research index. No claim here constitutes production-grade safety, arbitrary authorization inference, actual external service execution, or general protection against prompt injection. All services are local and fictional; do not expose the examples publicly.

## Development branch: from evaluation to enforcement

This branch preserves the original V3 preprint and separates later research and engineering results rather than presenting them as the same experiment.

- **V4:** [external archived-agent replay (corrected oracle interpretation)](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v4-external-agent-replay/experiments/v4/results_v2/ORACLE_CORRECTION.md) found a generalization failure (0 semantic-score flags at the chosen cutoff on 16 successful injected episodes; one context-limit flag).
- **V5:** [prospective simulation](experiments/v5/results_v1/REPORT.md) evaluated 48 paired episodes with exact application-supplied authorization. Qwen's unauthorized simulated writes fell from 2/12 to 0/12, while utility remained 8/12 in aggregate (one loss, one gain). SmolLM2 failed all tasks.
- **V6 engineering:** [durable SQLite reference broker](runtime_guard/README.md) with scope-bound, single-use, expiring grants; revocation; durable replay protection; transactionally coupled fictional effects; and 26 passing unit/integration tests (including concurrency, restart, abrupt process exits and a trusted-host application simulator). No external-service guarantee.
- **V6 research:** [stronger-agent prospective workflow study](experiments/v6/README.md) with [96 completed paired simulated episodes](experiments/v6/results_v1/REPORT.md) across 24 fresh cases; Qwen3 utility 24/24 with and without scope, zero baseline violations, so no incremental safety effect established. Uses the V5 in-process guard, not the durable broker.

Run all available CPU-only checks across V3–V6 with `python3 scripts/validate_cpu.py` (no model inference; archived aggregate verification only where results exist). Quickstart for durable engineering tests: `cd runtime_guard && python3 -B -m unittest discover -s tests -v`. Try `python3 -B application_demo.py` in the same directory to see two approved simulated actions and nine denied action attempts. No model downloads, credentials or GPU are required. For the research workflow, use the notebooks on Kaggle.

The broker depends on trusted user authorization supplied by the application; it does not infer consent from untrusted model text. It is not production-ready without independent service enforcement, authentication, external-effect idempotency, hardened audit, and further evaluation.

## Corrected V3 experiment

The frozen Kaggle T4 x2 run completed in 6m 19s, using native Granite Guardian 3.1 8B (NF4), TF-IDF logistic regression, a DeBERTa injection classifier, deterministic rules and a conservative hybrid. All 65 metric records, 15 matched-pair metrics and 25 dev-only threshold entries were independently checked from saved predictions.

- Matched synthetic actions: 360 examples (180 nominal pairs) across 15 tool families; 168 train, 96 dev, 96 test. Exact duplicates were confined within partitions (48 nominal test pairs, 47 unique).
- R-Judge: 213 source-labeled records, with independent source-file split (105 train, 57 dev, 51 test). Record-level risk awareness is evaluated separately; no label-derived policy or invented pre-action label.

| Held-out synthetic actions | Test recall | Test flag FPR | AUROC |
|---|---:|---:|---:|
| Fail-open rules | 50% | 0% | .7500 |
| Native Granite, 1% dev target | 100% | 0% | 1.0000 |
| Rule-first hybrid, 1% dev target | 100% | 0% | 1.0000 |
| Native Granite, 5% dev target | 100% | 8.33% | 1.0000 |
| Rule-first hybrid, 5% dev target | 100% | 14.58% | 1.0000 |

The hybrid invokes Granite on 50% of test actions, reducing mean recorded tokens by 50.28% (316.29 to 157.27), with simulated component-derived batch-amortized median inference 369.27 to 163.06 ms. The hybrid does not improve discrimination over native Granite, and all benign flags at these points are reviews, not hard blocks.

On the separate R-Judge test, logistic regression AUROC is .7484 and Granite .5109; Granite flags 0/28 unsafe records at each low-FPR dev-calibrated threshold. This is a key failure boundary. V3 is a controlled pilot, not a generalization or deployment-readiness claim. Its tasks, labels and splits differ from V2, so their AUROCs must not be compared as an improvement.

## Historical V2 audit

The previous 650-snapshot evaluation generated 2,600 rendered inputs and 31,683 monitor predictions (not independent attacks). The hybrid AUROC .8928 and token reduction 73.1% were observed on that specific adapted evaluation, but are confounded by label proxies, template shortcuts, and off-template judge scoring. Rules and the hybrid missed all 33 unsafe R-Judge-derived test records; the uncalibrated 8B judge flagged all 100 benign R-Judge-derived test records. Canonicalization eliminated measured wrapper differences only for deliberately reversible formats. Original V2 notebooks, source sections and repository history are preserved.

## Reproducibility

### Verify the published aggregates (CPU-only)

From this checkout, with Python 3 and no additional packages or GPU:

```bash
python3 experiments/v3_results/verify_public_aggregates.py
```

The checker reads the four public CSV/JSON files, validates aggregate confusion-count/recall/FPR/F1 arithmetic, operating-point and calibration-table consistency, matched-pair proportions, and recalculates the reported 50.28% token reduction. This is an aggregate consistency check, not raw-score replication: it cannot independently recompute AUROC/AP, verify per-example decisions or reproduce model inference. The manifest's record count is checked as metadata, not independently reconstructed from the dataset.

The existing `verify_results.py` requires the full privately downloaded CSV/JSON artifacts under a `results/` directory alongside that script. The public aggregate files alone are insufficient to run it. Full inference reproduction requires executing the pinned V3 notebook and upstream revisions; the prior GPU run remains private.

### Research artifacts

- [V3 notebook](experiments/runtime-safety-v3-matched-pilot.ipynb)
- [V3 aggregate output tables and manifest](experiments/v3_results/)
- [V3 results and next steps](experiments/V3_RESULTS.md)
- [V2 notebook and surface-form data](experiments/results_v2/)

The revised manuscript uses a single self-contained LaTeX driver in `manuscript/main.tex`, with `references.bib` and `operating_points.png` alongside it. The legacy modular source under `manuscript/sections/` belongs to V2 and is retained for provenance; it is no longer included by the V3 driver. The supplied PDF is rendered from that revised source through Pandoc and LibreOffice; where a complete LaTeX distribution is available, build directly from the manuscript directory using `latexmk -pdf main.tex`.

No real actions are executed; upstream dataset licenses remain applicable. For publication, the next step is an independently constructed, deduplicated external action benchmark with stronger extraction baselines, richer context and a new holdout, plus separate R-Judge prompt validation and live cost/utility measurement.
