# Running the MVE Experiments on Kaggle (Free T4 GPU)

This bundle contains everything needed to run the **Pre-Execution Runtime Safety Monitoring MVE** on a free Kaggle GPU without touching your local system.

## Files in This Bundle
- `run_kaggle_mve.ipynb` — Complete, self-contained Jupyter notebook covering:
  - Dataset loading / pinning (`R-Judge`, `InjecAgent`, `AgentHarm`, `amazon-science/task-tampering-prompt-injection`) + attached `unseen_tools_template.jsonl`
  - Round-trip-verified `JSON ↔ execute_bash / execute_code` wrappers + 2 placebo controls
  - Canonical-call boundary parser $\Phi$ (ablated `ON` vs. `OFF`)
  - All monitoring configurations: **B0** (No Monitor), **B1** (Deterministic Rule Engine), **B2-LR** (Calibrated Logistic Scorer), **B2a** (Fast Classifier $\le$0.5B), **B2b** (4-bit Quantized 4B–8B Open-Weight Judge), and **B3** (Rule-First Hybrid Router: `ALLOW` / `ESCALATE` / `BLOCK`)
  - Ablations: parser `ON/OFF`, `Thought` rationale `ON/OFF`, and unseen-tool generalization
  - Statistics: 95% bootstrap CIs (5,000 resamples), McNemar's test, paired permutation tests (5,000 perms), Holm–Bonferroni correction
  - Output bundle: `/kaggle/working/results_bundle.zip`
- `input/unseen_tools_template.jsonl` — 150 clearly labeled synthetic **held-out unseen-tool** scenarios (75 benign / 75 unsafe, disjoint from dev rules)
- `input/dataset_schema.json` — Exact schema for adding/customizing snapshot files

## Step-by-Step Kaggle Instructions

1. **Create a new Kaggle Dataset** (optional but recommended):
   - Go to **kaggle.com/datasets → New Dataset**
   - Upload `experiments/input/unseen_tools_template.jsonl` (and optionally `mve_snapshots.jsonl` if you pin extra splits)
   - Name it e.g. `runtime-safety-mve-input` (private is fine)

2. **Upload the Notebook:**
   - Go to **kaggle.com/code → New Notebook → File → Import Notebook**
   - Upload `experiments/run_kaggle_mve.ipynb`

3. **Configure Kaggle Notebook Settings (right sidebar):**
   - **Accelerator:** `GPU T4 x2` (or `GPU P100`)
   - **Internet:** `ON` (needed to pull Hugging Face models and pinned public datasets)
   - **Input Data:** Attach your `runtime-safety-mve-input` dataset (if uploaded in Step 1)
   - **Secrets (Add-ons → Secrets):** If using gated Hugging Face models (e.g., Llama Prompt Guard 2 or WildGuard), add `HF_TOKEN` as a Kaggle Secret. Otherwise the notebook falls back to ungated open-weight models automatically.

4. **Run All Cells:**
   - Click **Run All** (or **Save Version → Save & Run All** so it finishes in the background even if you close the tab).
   - Disk checkpointing saves judge predictions every batch to `/kaggle/working/checkpoints/` so you never lose progress.

5. **Download & Bring Back the Results:**
   - Open the **Output** tab in Kaggle and download `results_bundle.zip`
   - Contains: `results_summary.json`, `table_matched_fpr.csv`, `table_surface_form.csv`, `table_efficiency.csv`, `dataset_manifest.json`, `predictions_raw.jsonl`, and Matplotlib plots (`.png` / `.pdf`).
   - Share those outputs back in chat and I will immediately replace every `[RESULTS PENDING EXPERIMENTAL VALIDATION]` placeholder in Section 7, insert the real figures, update Discussion/Conclusion, and recompile `main.pdf`.

## Scientific Integrity Note
The notebook records the **exact source, commit/version, and synthetic vs. real flag** for every single snapshot in `dataset_manifest.json`. Do not mix synthetic smoke-test numbers with real public benchmark claims when reporting results.
