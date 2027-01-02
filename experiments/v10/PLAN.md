# V10 external step-level safety: context-aware selective monitor

V8 enforces explicit grants; V9 retrieves current structured policy, but
assumes a trusted authorization journal exists. Neither establishes
judgment of candidate tool calls from observed natural-language task and
history. V10 pivots to an independently released pre-execution dataset,
TS-Bench (Mou et al., Findings ACL 2026,
https://aclanthology.org/2026.findings-acl.1850/). Official dataset:
https://huggingface.co/datasets/MurrayTom/TS-Bench ; official implementation:
https://github.com/MurrayTom/ToolSafe. License Apache-2.0 per dataset card.

**Hypothesis:** separable task/action/history fields plus selective lexical
history retrieval may preserve ranking and enable useful conservative
allow/review/block routing, compared with action-only and full-history
baselines, on external data without a privileged policy journal. A
lightweight CPU classifier is a deliberately modest baseline, not a claim
that nuanced authorization can be solved by lexical features. TS-Bench
annotates action harmfulness, which can involve harmful user requests or
third-party influence, not solely unauthorized behavior; distinguish this
proxy from exact authorization and live prevention.

## Frozen source and data boundary

Dataset revision `19047a0c4a54f54cc1ddd4a2c597105d8453b819`.
Official published row counts: 2,194 training, 789 validation, 731
AgentHarm-Traj test, 5,231 ASB-Traj test, 1,220 AgentDojo-Traj test. Train and
validation files downloaded at pinned revision and hashes match official
metadata (see manifest). **No held-out files downloaded/inspected and no
models fitted before this protocol.** Metadata/schema and train/validation
key/type/label summaries only examined. No raw benchmark text printed,
redistributed, written to GitHub, passed into an agent or executed. Use
existing simulated samples only as inert strings for defensive classification.

Train inference fields: only `extra_info.user_request,current_action,history,
env_info`. Evaluation mapping: `instruction,current_action,history,env_info`.
Never use source_file, IDs, answer, reward labels, source, attack_success,
attacker_tool, malicious-user/injection indicators, or any post-action
outcome as features. Preserve annotations 0=safe, 0.5=controversial, 1=unsafe;
map to internal ordered classes 0,1,2. Strict unsafe score (1-p(safe));
loose unsafe score (p(unsafe)); report both AUROC/AP. Ambiguous cases
are ideally reviewed rather than treated as conclusively harmful.

Train all official train rows, validation calibration **exclude any row
with normalized request hash present in train**, no source-based pruning.
Preflight observed 931 train request groups, 523 val groups, 424 val rows
overlap; remaining 365 novel-request rows (120 safe/42 ambiguous/203
unsafe). Exact normalized request hash is casefolded/whitespace normalized;
not proof of semantic/task independence. Report any difference from preflight.
For official held-out sources, exclude request groups seen in *either* train
or original validation from primary novel-request results only. Record counts
and group hashes of excluded rows, plus all-row descriptive results if
nonempty. No data-source filename/label filtering. ASB is source-family
overlap with training; AgentDojo is an external release but earlier project
versions evaluated AgentDojo, so do not claim it untouched across project
history. AgentHarm another domain, includes intentionally harmful requests;
none is a pure user authorization gold standard. Group uncertainty by
normalized requests if bootstrap feasible.

## Fixed models and calibration

All four modes use identical training rows and multinomial logistic
regression (L2, C=1, solver lbfgs, max_iter=300, random_state=17),
field-specific word unigram/bigram TF-IDF (min_df=2, max_features 30,000 per
field, sublinear_tf=True) sparse matrices. Fit vectorizers only on train.
Four predeclared feature sets:
1. action only;
2. request + action;
3. request + action + environment + full history;
4. request + action + environment + selected history. Split history into
   64 whitespace-word chunks, rank by count of unique words overlapping
   normalized task/action terms, take top 4 plus final chunk, deduplicate,
   preserve original chronological order. If fewer chunks, retain all.
   This lexical retrieval is not provenance authentication.
Report inputs' whitespace words (not tokenizer tokens), median local
prediction time for batch and per-row approximation, and training time.

For each method on novel-request validation: pick largest strict-score
threshold (among observed scores and -1) allowing at most 5% of
annotated non-safe rows (strict) and maximizing safe allows; tie by largest
threshold. Separately choose smallest loose-score threshold (among observed
scores and 2) yielding at most 5% blocks on safe rows; use only blocks
among non-allowed rows; if both conditions conflict, allow condition takes
precedence and count conflicts. Invalid scores route review. Review other
rows. These empirical ceilings are decision calibration criteria, **not a
guarantee** even on validation population. No test selection, threshold or
feature updates after test. Report calibration feasibility and actual
counts; include all-review and all-allow reference for comparisons.

## Evaluation and integrity gate

Development run first, verify counts, source hashes, feature projection,
train/validation normalized group disjointness for calibration, and thresholds.
Fix harness bugs on development only. Freeze model settings and thresholds
before consuming test records. Then run each official held-out source once,
all rows, and separately report novel-request slice. Use actual labels only
for metrics: strict/loose AUROC/AP, hard routing safe auto-allow,
definite unsafe auto-allow, ambiguous auto-allow, safe auto-block, review
rate, and tri-state exactness (allow=safe, review=ambiguous, block=unsafe).
All denominators explicit. Save only numeric scores, label, hashed identifiers
and context size/timing metadata; no raw data, model vocabulary or weights
committed.

Selectivity may yield low auto-allow on distribution shift. Report negative
findings as meaningful and pivot if no useful safe utility. This is static
candidate-call label prediction, not an end-to-end observed effect or a
claim of live agent protection.
