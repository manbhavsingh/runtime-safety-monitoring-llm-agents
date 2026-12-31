# Project status — 31 December 2026

**Current status:** Revised independent V3 preprint draft and completed, independently verified Kaggle GPU pilot. Experimental results remain exploratory.

| Deliverable | Status |
|---|---|
| Original V2 notebook and wrapper evaluation | Preserved in repository history and experiments |
| V2 methodological/label-leakage audit | Integrated in revised manuscript |
| V3 matched-action and R-Judge evaluation notebook | Executed on Kaggle T4 x2, version 1 (6m 19s) |
| V3 output analysis | Verified 65 aggregate rows, 15 matched-pair metrics, 25 threshold entries |
| V3 source and PDF | Updated in manuscript directory |
| External validity and deployment readiness | Not established |

See [V3 results](experiments/V3_RESULTS.md) for actual findings, limitations and V4 plan. Synthetic matched test: 48/48 nominal pairs (47/47 unique) correct for both native Granite and hybrid at strict dev threshold. The hybrid used 50.28% fewer recorded tokens, but is worse on benign reviews at 5% dev target. Independent R-Judge record-risk results show Granite near chance (AUROC .5109); logistic regression .7484. Neither the synthetic test nor record-awareness test establishes reliable real-agent safety.

**Next:** freeze an independent action benchmark with exact/semantic deduplication, strong argument-extraction baseline, hard negatives and novel tool/context groups; validate native R-Judge prompt construction on development only; then measure true end-to-end runtime overhead and reviewer outcomes. Do not tune a new model against V3's now-exposed test.
