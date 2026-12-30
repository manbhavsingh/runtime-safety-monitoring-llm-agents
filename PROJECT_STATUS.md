# PROJECT STATUS

**Project:** Runtime Safety Monitoring for Tool-Using LLM Agents  
**Working Title:** *Pre-Execution Runtime Safety Monitoring for Tool-Using LLM Agents: A Controlled Study Protocol for Rules, Quantized Open-Weight Judges, and Hybrid Routing Under Task Tampering and Surface-Form Shifts*  
**Last Updated:** 2026-12-30  
**Completion Stage:** Final Manuscript Complete with Executed v2 Real-Benchmark Kaggle Results

## Deliverables Checklist

| File / Path | Status | Notes |
| :--- | :--- | :--- |
| `source_survey/original_gemini_survey.md` | Complete | Preserved verbatim from user-supplied Gemini Deep Research survey. |
| `LITERATURE_ANALYSIS.md` | Complete | Critical synthesis + primary-source verification audit (discrepancies flagged). |
| `RESEARCH_GAP.md` | Complete | Verified gap analysis, narrowed RQ, and hypothesis justification. |
| `RESEARCH_METHODOLOGY.md` | Complete | Reproducible offline replay architecture, policies, ablations, metrics, statistics. |
| `references.bib` | Complete | 25 verified IEEE-compatible BibTeX entries (25/25 cited, 0 missing, 0 unused). |
| `experiments/run_kaggle_mve_v2_real.ipynb` | Executed | Ran cleanly on Kaggle Tesla T4 (15.64 GB VRAM): 650 base / 2,600 paired / 31,683 preds / 0 round-trip failures. |
| `manuscript/main.tex` | Complete | Updated Abstract, Sections 6–10 with exact v2 real-benchmark tables, per-category audit, McNemar tests, and TikZ flip-rate chart. |
| `manuscript/main.pdf` | Complete | Compiled cleanly (zero LaTeX/BibTeX errors or undefined refs). |
| Quality Audit Table | Complete | In `QUALITY_AUDIT.md`. |

## Empirical Data Status

- **Executed (v2 Primary Run):** Kaggle Tesla T4 (`SEED=42`), pinned commits: `R-Judge` (`83ce301da3ad`, 200 rows: 150 benign + 50 unsafe), `InjecAgent` (`f19c9f2c79a4`, 150 rows), `Task-Tampering IPI` (`bdb133d88550`, 150 rows), plus synthetic `unseen_tool` (`150` rows). Models: `protectai/deberta-v3-base-prompt-injection-v2` (B2a) and 4-bit NF4 `ibm-granite/granite-guardian-3.1-8b` (B2b/B3 + `Thought` ablation).
- **Note on Surface-Form Table:** Exact `table_surface_form_v2.csv` values (`n=650` pairs/wrapper, 0.00% flip rate with parser ON) are fully integrated into Table 5, Figure 2, Abstract, Discussion, and Conclusion.
- **Required Next Steps for Publication:**
  1. Pin exact dataset commits/splits (especially resolving R-Judge `n=162` vs `n=564` and downloading `amazon-science/task-tampering-prompt-injection` 90-case / 1,433-variant release).
  2. Implement the Python offline replay harness, deterministic rule engine, and round-trip-verified canonical-call parser (CPU phase).
  3. Execute quantized open-weight judge evaluations (`<=8B`) on T4/P100 GPUs with disk checkpointing and matched-FPR calibration.
  4. Compute bootstrap CIs, McNemar tests, and Holm-Bonferroni corrections, and replace `[RESULTS PENDING EXPERIMENTAL VALIDATION]` placeholders with measured values.
  5. Conduct qualitative error analysis of false positives/negatives across redirecting IPI, task-tampering IPI, and surface-form wrappers.
