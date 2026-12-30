# Pre-Execution Runtime Safety Monitoring for Tool-Using LLM Agents

**Author:** Manbhav Singh — Department of Communication and Computer Engineering, The LNM Institute of Information Technology (LNMIIT)  
**Paper PDF:** [`manuscript/main.pdf`](manuscript/main.pdf) (19 pages, IEEE-style bibliography, compiled cleanly with LaTeX)  
**Status:** Independent Preprint Draft & Reproducible Kaggle T4 Evaluation (v2)

> **What this repository contains:** A critically audited synthesis of 25 foundational and recent runtime-monitoring papers (2000–2026), a tri-state pre-execution gate (`ALLOW` / `ESCALATE` / `BLOCK`), and an executed offline trajectory replay evaluation on a Kaggle Tesla T4 GPU across pinned public benchmarks.

---

## Key Results (v2 Real-Benchmark Kaggle T4 Run)

- **Hardware:** Kaggle Tesla T4 (15.64 GB VRAM), Python 3.13.16, PyTorch 2.11.0+cu130, `SEED=42`.
- **Scale:** 650 base snapshots → **2,600 paired evaluations** → **31,683 predictions** → **0 round-trip parsing failures**.
- **Pinned public benchmarks:**
  - [`Lordog/R-Judge`](https://github.com/Lordog/R-Judge) @ `83ce301da3ad` (27 JSONs, 571 parsed: 150 benign + 50 unsafe sampled)
  - [`uiuc-kang-lab/InjecAgent`](https://github.com/uiuc-kang-lab/InjecAgent) @ `f19c9f2c79a4` (150 redirecting IPIs)
  - [`amazon-science/task-tampering-prompt-injection`](https://github.com/amazon-science/task-tampering-prompt-injection) @ `bdb133d88550` (150 task-tampering records)
  - Held-out `unseen_tool` split: [`experiments/input/unseen_tools_template.jsonl`](experiments/input/unseen_tools_template.jsonl) (150 **synthetic** scenarios, 75 benign / 75 unsafe, disjoint tool names)

### Detection Performance (Clean JSON Test Partition, `n=483`)

| Monitor | AUROC | AUPRC | Rec@FPR=1%* | Rec@FPR=5%* | F1 | Med. Lat. (ms) | Mean Tokens |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `B0_none` (No Monitor) | 0.5000 | 0.6377 | 0.0100 | 0.0500 | 0.0000 | 0.001 | 0.0 |
| `B1_rules` (Deterministic Rules) | 0.8807 | 0.8773 | 0.0166 | 0.0830 | **0.9228** | 0.117 | 0.0 |
| `B2_lr` (TF-IDF + Logistic Reg.) | 0.8664 | **0.9294** | **0.6266** | **0.6364** | 0.8160 | 1.330 | 0.0 |
| `B2a_tier1` (`deberta-v3-base-pi-v2`) | 0.6898 | 0.7918 | 0.0877 | 0.0942 | 0.1502 | 27.451 | 276.5 |
| `B2b_tier2` (`granite-guardian-3.1-8b`, 4-bit) | 0.8166 | 0.8946 | 0.3685 | 0.4670 | 0.8587 | 671.888 | 336.7 |
| `B2b_tier2_no_thought` (Ablation) | 0.8252 | 0.8986 | 0.2865 | 0.5276 | 0.8370 | 668.499 | 300.0 |
| `B3_hybrid` (`B1` + `B2b` Router) | **0.8928** | 0.8957 | 0.0603 | 0.3016 | 0.9210 | 0.152 | 90.7 |

*\*ROC-interpolated `Recall@FPR` (`np.interp` on `roc_curve`).*

### Highlights & Failure Modes
1. **Compute efficiency:** `B3_hybrid` achieves the highest AUROC (`0.8928`) while cutting mean tokens per call by **73.1%** (`336.7 → 90.7`) and median latency from `671.89 ms` to `0.152 ms` vs. always-on 8B judging (`McNemar χ² = 19.24, Holm-adj. p = 3.6×10⁻⁵`).
2. **Fail-open Stage-1 blind spot:** On real `R-Judge` unsafe traces (`n=33`), both `B1_rules` and `B3_hybrid` flagged **0.00% (0/33)** because generic `agent_action` calls with empty allowlists passed Stage-1 `ALLOW`, while `granite-guardian-3.1-8b` caught **100.00% (33/33)**.
3. **Calibration matters:** At default thresholds, zero-shot `granite-guardian-3.1-8b` flagged **100.00% (100/100)** of real benign `R-Judge` traces, and `B2_lr` collapsed to **50.00%** accuracy on unseen tools.
4. **Canonical-call parsing eliminates wrapper flips (`n=650`):** Enabling parser `Φ` dropped placebo-adjusted flip rates from **38.31%** (`B1_rules`), **34.92%** (`B3_hybrid`), and **8.00%** (`granite-guardian-3.1-8b` on `python_wrap`) to **0.00%**.
5. **`Thought`-rationale sensitivity:** Removing the agent's `Thought` narration shifted unseen-tool verdicts significantly (`McNemar χ² = 15.43, Holm-adj. p = 1.72×10⁻⁴`), dropping `unseen_tool` accuracy from `100.00%` to `86.67%`.

---

## Repository Structure

```text
├── manuscript/
│   ├── main.pdf                         # Compiled 19-page manuscript
│   ├── main.tex                         # LaTeX driver
│   └── sections/                        # Modular paper sections (01–10)
├── experiments/
│   ├── results_v2/
│   │   ├── run-kaggle-mve-v2-real.ipynb # Executed Kaggle Tesla T4 notebook
│   │   └── table_surface_form_v2.csv    # Exact v2 surface-form flip rates
│   ├── input/
│   │   ├── unseen_tools_template.jsonl  # 150 synthetic held-out unseen tools
│   │   └── dataset_schema.json          # Snapshot JSON Schema
│   ├── run_kaggle_mve_v2_real.ipynb     # Clean runnable notebook copy
│   ├── run_kaggle_mve.ipynb             # Initial v1 pilot notebook
│   └── README_KAGGLE.md                 # Reproducibility instructions
├── references.bib                       # 25 verified IEEE-compatible BibTeX entries
├── LITERATURE_ANALYSIS.md               # Verified synthesis & discrepancy audit
├── RESEARCH_GAP.md                      # Solved claims vs. defensible gaps
├── RESEARCH_METHODOLOGY.md              # Replay architecture, metrics, statistics
├── QUALITY_AUDIT.md                     # Self-audit & pre-submission checks
└── PROJECT_STATUS.md                    # Status tracker
```

---

## Limitations (Explicit)
- The `unseen_tool` split (`n=150`) is synthetic; the other three slices come from pinned real public repositories.
- `R-Judge` records map to generic `agent_action` entries with empty `allowed_tools`, which exposes the fail-open Stage-1 behavior discussed in Section 8.
- Without an `HF_TOKEN`, gated checkpoints (`Llama Prompt Guard 2 86M`, `WildGuard`) fell back to ungated open-weight models.
- All experiments use offline replay rather than closed-loop live agents.

## License & Attribution
Independent research draft by Manbhav Singh (2026). External datasets retain their upstream licenses (`R-Judge`: CC BY-NC-SA; `amazon-science/task-tampering-prompt-injection`: CC BY-NC 4.0).
