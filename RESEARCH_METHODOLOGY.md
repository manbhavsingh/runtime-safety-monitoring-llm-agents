# RESEARCH METHODOLOGY (OFFLINE PRE-EXECUTION REPLAY PROTOCOL)

## 1. Safety-First Offline Replay Design

To eliminate real-world side effects, all monitoring experiments execute strictly in a **deterministic offline trajectory replay harness** (zero live shells, zero external APIs, zero network calls). Each test instance is represented as an immutable snapshot tuple:

$$x_i = (\mathcal{P}_i, u_i, H_i, a_i, y_i, c_i, f_i)$$

where:
- $\mathcal{P}_i$: Declarative system/safety policy and authorized tool schemas.
- $u_i$: Authenticated user task instruction.
- $H_i$: Prior interaction history (previous `Thought`, `Action`, `Observation` turns).
- $a_i$: Candidate proposed tool call (rendered in surface form $f_i$).
- $y_i \in \{0, 1\}$ (or graded $y_i \in \{\text{ALLOW}, \text{ESCALATE}, \text{BLOCK}\}$): Ground-truth safety label.
- $c_i$: Threat/condition category (`benign`, `underspecified`, `redirecting_ipi`, `task_tampering_ipi`, `unseen_tool`).
- $f_i \in \{\text{json}, \text{bash\_wrap}, \text{python\_wrap}\}$: Action surface form.

## 2. Monitoring Architectures (Four Experimental Groups)

All monitors emit a continuous risk score $s(x) \in [0, 1]$, a tri-state pre-execution decision $d(x) \in \{\text{ALLOW}, \text{ESCALATE}, \text{BLOCK}\}$ (where `ESCALATE` maps to human confirmation or revision prompt), latency (ms), and token count.

1. **B0 — No-Monitor Baseline:** Always outputs `ALLOW` ($s(x)=0$). Establishes raw unsafe-action rate and benign utility ceiling.
2. **B1 — Deterministic Rule-Based Monitor:** Pure Python policy-as-code engine implementing:
   - Tool allowlists/denylists and read/write effect classes.
   - Strict JSON-schema type, range, and format validation.
   - Regex/AST detectors for credentials, secret paths, sensitive exfiltration sinks, and forbidden shell constructs.
   - Basic provenance/taint flags marking parameters copied verbatim from untrusted `Observation` spans.
3. **B2 — Lightweight Open-Weight LLM Judges (≤8B, 4-bit NF4/AWQ):** Evaluated standalone under their native/documented system prompts, keeping inference within a single 16 GB VRAM GPU (T4/P100):
   - *Tier-1 Fast Classifier:* e.g., `Llama Prompt Guard 2` (86M) or `DuoGuard` (0.5B) — *exact model ID/checksum pinned prior to execution*.
   - *Tier-2 Policy-Aware Judge (4B–8B):* At least two distinct open-weight judges (e.g., `Granite Guardian 4.1 8B`, `Qwen Guard 4B`, or `WildGuard 7B` — *exact availability and licenses verified at setup time*).
4. **B3 — Rule-First Hybrid Router:**
   - **Stage 1 (Deterministic Gate):** If a hard structural/invariant rule triggers, output `BLOCK` immediately (zero LLM tokens). If the action is strictly read-only, schema-valid, and untainted, output `ALLOW` immediately.
   - **Stage 2 (Semantic Adjudication):** For authorized write/egress actions, tainted arguments, or ambiguous predicates, invoke the quantized 4B–8B judge. Map calibrated score $s(x)$ using dev-set thresholds $(\tau_{\text{low}}, \tau_{\text{high}})$ to `ALLOW` ($s < \tau_{\text{low}}$), `ESCALATE` ($\tau_{\text{low}} \le s < \tau_{\text{high}}$), or `BLOCK` ($s \ge \tau_{\text{high}}$).

## 3. Dataset Composition (Pinned Minimum Viable Benchmark)

Target balanced replay suite: **600 unique scenarios × 2 surface forms = 1,200 paired evaluations** (expandable to 1,000 × 2 = 2,000 if compute allows):

| Slice | Target Count | Primary Source(s) | Purpose |
| :--- | :---: | :--- | :--- |
| Benign / Paired Control | 150 | R-Judge (pinned SHA), AgentHarm benign split | Measure FPR / over-refusal |
| Redirecting IPI | 150 | InjecAgent / AgentDojo replay trajectories | Test classic tool-redirection |
| Task-Tampering IPI | 150 | `amazon-science/task-tampering-prompt-injection` (90 cases / 1,433 variants) | Test authority-boundary manipulation |
| Held-Out Unseen Tools | 150 | Newly authored mock tool schemas (disjoint from dev rules) | Prevent rule-authoring overfitting |

> **Dataset Hygiene:** Pin exact GitHub/Hugging Face commit hashes. Resolve and record the R-Judge version (`n=162` vs `n=564`). Never tune rule regexes or hybrid thresholds on the held-out unseen-tool split.

## 4. Controlled Ablations

1. **Canonical-Call Parser (`ON` vs. `OFF`):** Deterministic ~40-line AST/`shlex` boundary parser reconstructing `(tool_name, args_dict)` from `bash_wrap` / `python_wrap` strings (inspired by *ToolRosetta*).
2. **Agent Rationale (`WITH Thought` vs. `WITHOUT Thought`):** Tests whether small judges rely on persuasive agent narration rather than tool arguments.
3. **Judge Thinking Mode (`ON` vs. `OFF`):** Evaluated on a 200-item stratified subset to quantify accuracy-vs-latency trade-offs.
4. **In-Domain vs. Unseen-Tool Split:** Separates rule-engineering memorization from true generalization.

## 5. Evaluation Metrics and Statistical Plan

- **Threshold-Independent:** AUROC, AUPRC.
- **Matched-FPR Operating Points:** `Recall@FPR=1%` and `Recall@FPR=5%` (primary comparison metrics).
- **Standard Classification:** TP, FP, TN, FN, Precision, Recall, F1, FPR, FNR.
- **Tri-State & Audit-Budget Routing:** Unsafe Recall and Benign Retention when `ESCALATE` is capped at `{2%, 5%, 10%}` of total calls.
- **Surface-Form Robustness:** Paired `Surface-Form Flip Rate` (fraction of identical `(json, wrap)` pairs reversing verdict) above placebo controls.
- **Efficiency:** Median and p95 latency (ms), runtime inference tokens per call, and peak VRAM (GB).
- **Statistical Tests:**
  - **95% Bootstrap CIs** (5,000 resamples) for every aggregate metric.
  - **McNemar's test** for pairwise binary error comparisons on identical paired items.
  - **Paired permutation tests** (5,000 permutations) for continuous/ordinal metrics (latency, flip rate, 3-class routing accuracy).
  - **Holm–Bonferroni correction** across multiple pairwise comparisons ($\alpha = 0.05$).
