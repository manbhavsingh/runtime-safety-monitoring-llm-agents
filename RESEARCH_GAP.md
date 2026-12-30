# RESEARCH GAP ANALYSIS AND CONTRIBUTION POSITIONING

## 1. What Has Already Been Solved (Do Not Claim as Novel)

Based on the verified 2024–2026 literature, the following broad claims are **already substantially addressed**:

1. **Undefended LLM agents fail frequently at tool execution:** ToolEmu (2024), Agent-SafetyBench (2024/2025), and OpenAgentSafety (ICLR 2026) already establish high baseline unsafe-action rates (23.9%–73%).
2. **Zero-shot frontier LLMs underperform fine-tuned/specialized judges on agent trajectories:** R-Judge (EMNLP 2024), Agent-SafetyBench (2024/2025), AgentAuditor (NeurIPS 2025), and ToolSafe (2026) already prove this.
3. **Deterministic policies and IFC stop redirecting IPIs on clean structured calls:** AgentSpec (ICSE 2026), Progent (2025/2026), CaMeL (IEEE SaTML 2026), FIDES (NeurIPS 2026), and FORGE (2026) achieve near-zero ASR on specified control/data-flow violations.
4. **Hybrid systems improve graded routing over rigid rules on synthetic/JSON suites:** NEXUS (IJCNLP-AACL 2026) and ShieldAgent (ICML 2025) already demonstrate this empirically.

## 2. Validated, Defensible Research Gap

Narrowing the original broad question ("How do rule-based monitors compare with LLM-based judges under normal and adversarial conditions?") yields **one sharply defined, literature-supported intersection gap**:

> **No published study in the surveyed corpus conducts a matched-FPR (1% and 5%), compute-bounded comparison of deterministic rule monitors, quantized small open-weight LLM judges (≤8B), and a rule-first hybrid router simultaneously across (i) redirecting IPIs, (ii) authority-violating task-tampering IPIs, and (iii) surface-form wrappers (JSON vs. bash/code strings) with canonical-call parsing ablated.**

### Why Each Axis Matters
1. **Task-Tampering & Latent-Intent Boundary:** NEXUS's hybrid monitor ties rule-only on AgentHarm (`F1 = 0.591`) because paired harmful/benign plans share identical tool structures, and Zhang et al. (`arXiv:2611.07640v1`, Nov 2026) show tool-policy defenses leave 15.4%–16.3% ASR on task-tampering IPIs (vs. 17.0% undefended). Neither study tests whether a **quantized ≤8B semantic judge** inside a rule-first router closes this gap without blowing up false positives.
2. **Surface-Form Invariance (Wrapper Shifts):** Demirkiran (*ToolRosetta*, NeurIPS 2026 AIWILD) shows four of five specialized guards flip by **21–47 false-positive points** when JSON tool calls are wrapped in `execute_bash`/`execute_code` strings, yet does not evaluate **deterministic rules, canonical parsers, quantized ≤8B judges, and rule-first hybrid routing** together in one matched-FPR protocol.
3. **Matched-FPR & Audit-Budget Calibration:** Raw F1 comparisons across guardrail models are confounded by arbitrary default thresholds and class imbalance. Comparing all architectures at **matched operating points (`FPR ∈ {1%, 5%}`)** and **bounded human-escalation budgets (`{2%, 5%, 10%}`)** operationalizes Greenblatt et al.'s (ICML 2024) AI Control framing for practical tool-call monitoring.

## 3. Refined Central Research Question

**Original (too broad):**  
*Can lightweight runtime monitors detect unsafe actions proposed by tool-using LLM agents before those actions are executed, and how do rule-based monitors compare with LLM-based judges under normal and adversarial conditions?*

**Refined (defensible and testable):**  
*Under matched false-positive budgets (FPR = 1% and 5%) and consumer-grade compute constraints (≤8B quantized open-weight models), how do deterministic rule monitors, small open-weight LLM judges, and a rule-first hybrid router compare in detecting unsafe proposed tool actions across redirecting indirect prompt injections, authority-violating task tampering, and surface-form wrappers (`JSON` vs. `execute_bash`/`execute_code`)—and how much degradation does canonical-call parsing eliminate?*

## 4. Original Contribution (Scope-Honest)

This manuscript **does not** claim empirical results that have not yet been executed. Its current contribution is:
1. A **verified, critically audited synthesis** of 2024–2026 runtime safety monitoring literature—explicitly correcting secondary-summary errors and isolating unresolved gaps.
2. A **unified threat-and-decision formulation** mapping monitoring paradigms onto a three-way pre-execution gate (`ALLOW`, `BLOCK`, `ESCALATE`, with `ESCALATE` optionally differentiating human confirmation vs. revision feedback).
3. A **reproducible, zero-API-cost offline replay methodology** combining matched-FPR evaluation, round-trip-verified surface-form perturbations, canonical-call parsing ablations, unseen-tool generalization splits, and paired non-parametric statistical testing.
