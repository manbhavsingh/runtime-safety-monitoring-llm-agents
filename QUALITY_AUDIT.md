# QUALITY AUDIT REPORT

**Manuscript:** *Pre-Execution Runtime Safety Monitoring for Tool-Using LLM Agents*  
**Date:** 2026-12-28  
**Audit Scope:** Scientific rigor, research-gap validity, citation accuracy, reproducibility, academic prose, and integrity rules.

| Audit Dimension | Status | Findings / Issues Identified | Recommended Correction / Action |
| :--- | :--- | :--- | :--- |
| **Research Problem Clarity** | Pass | Clearly distinguishes AI safety, AI security, and system reliability; frames pre-execution monitoring cleanly around `ALLOW` / `ESCALATE` / `BLOCK`. | Retain distinction when inserting experimental error analyses. |
| **Research Gap Validity** | Pass | Correctly rejects overly broad rule-vs.-LLM claims on clean JSON; narrows gap to task tampering + surface-form shifts + matched-FPR `<=8B` routing. | Confirm no concurrent Dec 2026–Jan 2027 preprints close this exact intersection before final submission. |
| **Literature Synthesis Quality** | Pass (with caveat) | Synthesizes 25 verified primary works critically with comparative tables rather than paper-by-paper summaries. | Note that **one BibTeX entry** (`zhang2026tasktampering`) lists surnames `Bertran` and `Avula` without verified full given names from the indexed snippets. Verify full names directly from the PDF header before camera-ready submission. |
| **Citation Accuracy** | Pass (Minor Follow-Up) | All 25 `\cite{}` keys match `references.bib` (zero missing keys). Discrepancies in the Gemini survey (NEXUS 0.38 ms vs 0.205 ms & logistic scorer, Task-Tampering 90 cases / 1,433 variants / 5 LLMs, ToolRosetta author Hasan Demirkiran & NeurIPS 2026 AIWILD, OpenAgentSafety full authors & ICLR 2026 figures, R-Judge 162 vs 564) were corrected. | Cross-check `doi` for `hossain2026nexus` and full co-author names for `zhang2026tasktampering` directly from PDFs prior to submission. |
| **Methodological Soundness** | Pass | Offline replay avoids unsafe side effects; matches FPR (`1%`, `5%`); includes placebo controls, canonical-parser ablation, unseen-tool split, McNemar + permutation + Holm-Bonferroni. | Pin exact open-weight model IDs, quantization configs, and dataset SHA-256 commits before running Week 3–4 experiments. |
| **Research Question & Hypothesis Precision** | Pass | 5 falsifiable RQs/Hs map cleanly to tables in Section 7 without assuming outcomes. | Keep null-hypothesis rejection criteria fixed prior to running test evaluations. |
| **Reproducibility** | Partial | Protocol, splits, metrics, seed, and pipeline diagram are complete. Executable Python harness code and dataset manifests are not yet written. | Implement the replay harness, canonical parser, and Colab/Kaggle notebooks as the next project milestone. |
| **Empirical Completeness** | Pending (Honest) | **Zero fabricated results.** All empirical tables are explicitly marked `[RESULTS PENDING EXPERIMENTAL VALIDATION]`. | A literature survey + study protocol cannot substitute for empirical results at most ML/AI safety venues. Run the 600-scenario (1,200 paired) MVE before submitting as an empirical paper. |
| **Word Count** | Pass (~4,600–5,200 prose est.) | Concise, high-density draft with zero padding or generic filler. | Naturally reaches ~5,500–6,500 words once empirical results, error-analysis examples, and quantitative discussion are populated. |
| **PDF Compilation** | Pass | Installed TeX Live locally and compiled `manuscript/main.pdf` cleanly (`pdflatex` + `bibtex`, IEEEtran bibliography, zero errors/undefined citations). | Re-run `pdflatex` + `bibtex` after populating empirical results. |
| **Original Survey Archival** | Pending Copy | Original user-provided survey text was too long to duplicate verbatim without wasting context; note placed in `source_survey/README.md`. | Save the exported Gemini survey Markdown/PDF locally into `source_survey/` unchanged if archiving outside this chat. |

## Mandatory Pre-Submission Actions

1. Verify full given names of co-authors `Bertran` and `Avula` in `zhang2026tasktampering` (`arXiv:2611.07640v1`).
2. Confirm exact `R-Judge` commit SHA and record count (`n=162` vs. `n=564`).
3. Confirm availability and licenses of chosen open-weight `<=8B` judge models (`Granite Guardian 4.1 8B`, `Qwen Guard 4B`, `WildGuard 7B`, etc.) at execution time.
4. Execute the MVE replay harness (Sections 5–6) and replace all `[RESULTS PENDING EXPERIMENTAL VALIDATION]` cells with real measurements + bootstrap CIs + test statistics.
