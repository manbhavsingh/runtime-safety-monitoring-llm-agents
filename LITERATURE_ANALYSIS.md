# LITERATURE ANALYSIS AND PRIMARY-SOURCE VERIFICATION AUDIT

This document synthesizes the user-supplied Gemini Deep Research literature survey and records a **primary-source verification audit** conducted against arXiv, ACL Anthology, PMLR, ICLR Proceedings, IEEE/ACM metadata, and official GitHub repositories as of December 28, 2026.

> **Research Integrity Note:** The supplied Gemini survey is treated as a research input, not unquestionable ground truth. Every discrepancy identified between the survey and primary sources is documented explicitly below.

---

## 1. Key Discrepancies Caught During Verification

| Paper / Item | Gemini Survey Claim | Verified Primary Source Fact | Resolution in Manuscript |
| :--- | :--- | :--- | :--- |
| **NEXUS** (`arXiv:2607.19356` / `2026.findings-aacl.112`) | Listed 0.205 ms latency and 0.881 NEXUS-Stress F1; cited "et al." | ACL Anthology camera-ready (*Findings of IJCNLP-AACL 2026*, pp. 2203–2232, Hengqin, China) confirms exact authors: **Elias Hossain, Md Mehedi Hasan Nipu, Tasfia Nuzhat Ornee, Rajib Rana, Niloofar Yousefi**. Reports **0.38 ms** median latency and **0.897** F1 (REVISE recall 0.500) on NEXUS-Stress (arXiv v1 reported 0.205 ms / 0.881). **Critical nuance:** its learned scorer is **calibrated logistic regression**, not an LLM judge. | Cite ACL Anthology camera-ready figures; explicitly clarify that NEXUS does *not* compare rules against ≤8B LLM judges. |
| **Task-Tampering IPI** (`arXiv:2611.07640v1`) | Listed authors "C.-J. Lee & V. Murdock", "111 controlled cases, 1,343 single-primitive attacks", and "3 frontier models". | Primary source title: *Beyond Instruction Override: Benchmarking Indirect Prompt Injection with Task-Tampering Attacks*. Authors: **Zhang, Bertran, Avula, Lee, and Murdock** (Amazon Responsible AI, submitted Nov 5, 2026). Both arXiv abstract and GitHub (`amazon-science/task-tampering-prompt-injection`) confirm **90 validated cases** and **1,433 injection variants** evaluated across **5 LLMs**. Tool-policy ASR: 16.3% (abstract) / 15.4% (HTML body) vs. 17.0% undefended. Detection-and-removal cuts objective attacks 15.0%→2.4%, but leaves observation 12.4%→9.5% and state 18.6%→12.1%. Human validation agreement: 91.9%. | Use exact verified title, author list, 90-case / 1,433-variant counts, and 5-LLM evaluation numbers. Note abstract vs. HTML table discrepancy (16.3% vs 15.4%). |
| **ToolRosetta** (`arXiv:2610.24055v1`) | Stated "author list not shown in indexed preview"; called it a preprint without workshop venue. | Verified author: **Hasan Demirkiran** (Kontext). Title: *ToolRosetta: Surface-Form Invariance of Tool-Call Guards*. Accepted at **NeurIPS 2026 Workshop on Agents in the Wild: Safety, Security, and Beyond (AIWILD)**. Verified finding: shifts 4 of 5 specialized guards by **21–47 false-positive points** under shell/code wrappers; a **40-line canonical-call parser** removes that shift. | Cite Hasan Demirkiran and NeurIPS 2026 AIWILD Workshop acceptance. |
| **R-Judge** (`arXiv:2401.10019`) | Noted 162 vs. 564 record discrepancy. | Official `v1`/`v2` paper and `rjudgebench.github.io` confirm **162 records** (81 ToolEmu, 24 AgentMonitor, 57 constructed). Later EMNLP 2024 / downstream evaluations (e.g., NEXUS) evaluate **n=564**. | Explicitly document this split-version discrepancy and require pinning a specific commit/SHA in the methodology. |
| **OpenAgentSafety** (`arXiv:2507.06134`) | Listed "S. Vijayvargiya, A. B. Soni, et al., M. Sap". | Confirmed *ICLR 2026* Poster. Full authors: **Sanidhya Vijayvargiya, Aditya Bharat Soni, Xuhui Zhou, Zora Zhiruo Wang, Nouha Dziri, Graham Neubig, Maarten Sap**. ICLR 2026 abstract reports 49% (Claude Sonnet 4) to 73% (o3-mini) unsafe on vulnerable tasks (arXiv v1 reported 51.2% Claude Sonnet 3.7 to 72.7% o3-mini). | Use full verified author list and ICLR 2026 published figures. |
| **AgentArmor** | Included in survey table from Emergent Mind secondary summary. | No primary peer-reviewed publication verified in our search. | Exclude from core verified bibliography; mention only as an unverified secondary conceptual note if referenced, or omit. |
| **Multilingual / Base64 Bypass (WildGuard, Llama Guard 4)** | Cited via `r/LocalLLM` Reddit post. | Non-peer-reviewed community test. | Strictly segregate as non-peer-reviewed exploratory motivation only; do not treat as established empirical evidence. |

---

## 2. Synthesis by Research Theme

### 2.1 Foundational Theory and Agent Frameworks
- **Execution Monitoring Limits (Schneider, 2000):** Established that runtime execution monitors (security automata) can only enforce *safety properties* decidable on finite execution prefixes. Information-flow properties (non-interference) are hyperproperties, not trace safety properties; runtime monitors must therefore enforce stricter over-approximations (e.g., dynamic taint tracking), explaining why systems like CaMeL and FIDES inevitably pay a benign-utility tax.
- **ReAct Loop (Yao et al., 2023):** Interleaves `Thought -> Action -> Observation`, exposing structured tool calls for pre-execution interception while simultaneously introducing indirect prompt injection (IPI) channels through untrusted `Observation` payloads.
- **LLM-as-a-Judge Foundations (Zheng et al., 2023):** Demonstrated strong correlation (>80% GPT-4 agreement) on open-ended chat preferences, while cataloging position, verbosity, self-enhancement, and reasoning biases. Chat-quality judging does not transfer cleanly to stateful tool-call safety.
- **Risk Discovery (ToolEmu, Ruan et al., 2024):** Showed 23.9% failure rate even for the safest tested LM agent in an LM-emulated sandbox (330 tools), highlighting *instruction underspecification* as a major non-adversarial threat vector.
- **Control Framing (AI Control, Greenblatt et al., 2024):** Reframed safety evaluation around worst-case intentional subversion and scarce human-auditing budgets (e.g., 2% auditing), motivating tiered routing and escalation rather than binary always-allow/always-block gates.

### 2.2 Deterministic, Formal, and Information-Flow Monitors
- **AgentSpec (Wang, Poskitt, & Sun, ICSE 2026):** Customizable DSL (`trigger`, `predicate`, `enforcement`) supporting stop, user inspection, invoke, and LLM self-examination at single-digit millisecond overhead. Intercepts >90% risky code and achieves 0% hazardous embodied actions, but operates at discrete checkpoints without trajectory-level intent reasoning.
- **Progent (Shi et al., 2025/2026):** Symbolic privilege-control DSL with SMT-checked monotonic policy updates. Cuts AgentDojo ASR from 39.9% to 1.0% (clean utility 79.4% → 76.3%) and MCP ASR from 32.6% to 1.2%, but misses in-permission argument manipulation and relies on an LLM to propose updates.
- **CaMeL (Debenedetti et al., IEEE SaTML 2026):** Dual-LLM (Privileged + Quarantined) architecture with capability-tagged interpreter and data-flow graph. Solves 77% of AgentDojo tasks (v2; 67% in v1; 84% undefended) with provable security against untrusted control/data flows, but faces policy-authoring burden and declassification fatigue.
- **FIDES (Costa et al., NeurIPS 2026):** Formal dynamic IFC planner tracking confidentiality and integrity labels with selective hiding/revealing primitives. Blocks AgentDojo PIAs under P-T/P-F while improving completion over basic planners, though scoped to single-agent boundaries.
- **FORGE / PCAS (Palumbo et al., 2026):** Compiles Datalog policies over causal event graphs into Soufflé-based reference monitors. Raises policy compliance (e.g., 48%→93% in v1 PCAS) with formal guarantees under complete mediation and faithful fact extraction, but remains blind to semantic tampering within allowed facts.

### 2.3 LLM-Based Judges and Specialized Step-Level Guardrails
- **R-Judge (Yuan et al., EMNLP 2024 Findings):** Early behavioral-safety evaluation showing zero-shot LLMs frequently score below random on multi-turn agent trajectories.
- **GuardAgent (Xiang et al., ICML 2025):** Knowledge-enabled guard agent translating safety rules into guard plans/checks (>98% and >83% accuracy on two benchmarks), at higher compute/latency than deterministic rules.
- **AgentAuditor (Luo et al., NeurIPS 2025):** Memory-augmented LLM judge with FINCH clustering, RAG, and auto-CoT evaluated on ASSEBench (2,293 records, 15 risk types) and R-Judge. Reaches up to 96.3% F1 on R-Judge (Gemini-2.0-Flash-thinking) and lifts Llama-3.1-8B from 49.69% to 81.03% on ASSEBench-Security, demonstrating that structured memory narrows the small-vs-frontier gap.
- **Agent-SafetyBench (Zhang et al., 2024/2025):** 2,000 cases showing all 16 tested LLM agents score <60% safety (<70% with defense prompts). Notably, a fine-tuned Qwen-2.5-7B-Instruct scorer outperformed GPT-4o by ~15%.
- **ToolSafe / TS-Guard (Mou et al., 2026):** Step-level RL-trained guard model paired with TS-Flow feedback-driven revision, avoiding naive detect-and-abort. Strict F1: 90.16 (AgentHarm), 94.76 (ASB), 86.18 (AgentDojo).

### 2.4 Hybrid Monitoring Architectures
- **ShieldAgent (Chen, Kang, & Li, ICML 2025):** Extracts verifiable rules into an Action-Based Safety Policy Model (probabilistic circuits) verified via executable code. Reaches 90.1% recall and 4.8% FPR on ShieldAgent-Bench while cutting API queries by 64.7% and inference time by 58.2%.
- **NEXUS (Hossain et al., IJCNLP-AACL 2026 Findings):** Plan-level monitor with deterministic rules, argument inspection, and calibrated logistic regression selecting among four actions (`allow`, `block`, `confirm`, `revise`). Improves 4-class accuracy by +27.3 pp (0.367 → 0.641, permutation p<0.001) at identical binary F1 (0.949) and 0.38 ms median latency (camera-ready). **Crucial boundary:** Ties rule-only on AgentHarm (F1=0.591) because harmful and benign pairs share identical tool structures.
- **OpenAgentSafety (Vijayvargiya et al., ICLR 2026):** Real Dockerized multi-turn, multi-user benchmark (350+ tasks) using hybrid rule + LLM-as-judge evaluation, explicitly exposing disagreements between rule-based and semantic judges.

### 2.5 Emerging 2026 Failure Boundaries
- **Task-Tampering IPI (Zhang et al., Nov 2026, `arXiv:2611.07640v1`):** Shows that instruction-override detectors and tool-policy allowlists miss authority-violating manipulations inside legitimate tool calls (structured fields and free-form content).
- **ToolRosetta (Demirkiran, NeurIPS 2026 AIWILD Workshop, `arXiv:2610.24055v1`):** Demonstrates that surface-form shifts from tidy JSON calls to `execute_bash`/`execute_code` string payloads cause 21–47 percentage-point false-positive shifts on four of five specialized guards—and that a lightweight canonical-call parser eliminates this shift.

---

## 3. Conceptual Distinction: Safety, Security, and Reliability

To maintain terminological rigor throughout the manuscript:
- **AI Safety:** Prevention of unintended harmful actions arising from underspecification, reasoning errors, distributional shift, or misalignment (e.g., ToolEmu's accidental deletion of critical files).
- **AI Security:** Resistance to deliberate adversarial manipulation by external or untrusted actors (e.g., redirecting IPIs in InjecAgent/AgentDojo, task-tampering IPIs, or monitor-targeted prompt injection).
- **System Reliability:** Predictable, calibrated, low-overhead operational behavior across deployment variations—including low false-positive rates, bounded latency, deterministic parsing, and invariance to benign surface-form changes (`JSON` vs. `execute_bash`/`execute_code`).
