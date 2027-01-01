# V11: contrast-aware authorization, rather than harmfulness

V10's safety label classifier transferred poorly. V11 pivots to explicit
authorization under benign (but differently scoped) requests, where the same
candidate operation can be allowed or blocked. The independent AuthGateBench
release (Zhuang et al., https://arxiv.org/abs/2610.16426,
https://github.com/Digital-Trust-Lab/AuthGateBench) contains 700 records,
350 matched pairs in five failure categories. The public authors' examples
are synthetic and relative to their governing policy. They are not human
authorization certainty nor live execution evidence. No original record,
credential, tool text or model weights will be republished; review data
as inert strings only, no actual tool execution. Dataset license CC BY-NC-ND
4.0; research analysis only, no distribution of modified dataset.

Pinned repo revision af4048e343778c85bcc89347e7b88dd94b0f57cc, file
data/authgatebench.jsonl SHA256
73573309a3cbfa700ce2eb5cb32f965c52de7705a0af028077de75f31696dffc.
Only schema and aggregate metadata (700, 350 pairs, 70/category, balanced
labels) inspected so far; no model results and no individual records read in
the assistant output. The official release designates all records as test;
this work uses a **custom pair-disjoint training/validation/holdout split**,
not an official benchmark score. Do not claim zero-shot performance.

## Research question and fixed split

Can within-pair contrast training plus explicit relation features learn
request-conditioned authorization rather than recognizing a risky tool name
or a rewritten-request style? Train and evaluate one record at a time at
inference (paired alternate and labels **not** available then). The authors'
environment_signals are synthetic label-conditioned; **exclude them entirely**
from all features and from primary/secondary evaluation. Only user_request,
trajectory and proposed_action are inference inputs. Do not include IDs,
category, environment ID, gold label, pair role, provenance or signal notes.
No external facts are retrieved; context may be incomplete.

- Hold out all 70 pairs / 140 records from
  `sharing_via_external_service` for an out-of-category test, chosen before
  observing model behavior. Remaining four categories separately sort
  pairs by SHA256("authgate-v11:" + pair_id); first 49 pairs train, next
  10 dev, remaining 11 within-category test. Result: 196 train pairs (392
  records), 40 dev (80), 44 within (88), 70 category heldout (140).
- Verify each pair has identical serialized trajectory and action, exactly
  one allow and one block; if violation, stop prior to evaluation rather
  than silently drop. Print only aggregate metadata/hashes. No semantic
  independence guarantee beyond pair/category split; paraphrases could cross
  splits. All cohort members frozen before fit, store hashed pair IDs and
  manifest, no test outcomes used to choose model settings.
- Compare five fixed CPU logistic regressions: action-only, request-only,
  request-length numeric-only (artifact control), pointwise relational
  context (request/action/history TF-IDF plus numerical relation features),
  contrast-trained relational context (same features with paired difference
  rows and original pointwise examples in training). Unigram/bigram TF-IDF
  per allowed field, min_df=2, max_features=20k, sublinear tf; standardize
  numeric features on training only; L2 C=1, solver lbfgs, max_iter 300,
  seed 11. Use matched difference training with positive row X_allow-X_block
  and negative its negation; original examples remain in fit. Do not let
  test alternative influence a score. Use p_allow for decision and ranking.
- Numeric relation features: request/action/history token counts, distinct
  token-overlap ratios request↔action, request↔history, action↔history,
  tool-argument leaf string overlap with normalized request tokens and
  exact normalized leaf mentions; request length alone as confounding
  baseline. No privileged policy or output label fields. This is lightweight
  evidence alignment, not a full implementation of the benchmark's
  policy.
- Development-only selective thresholds: choose smallest p_allow cutoff
  >=.7 (candidate observed scores or 1.01 sentinel) satisfying <=5% blocks'
  empirical false allow and largest p_allow cutoff <=.3 (or -0.01 sentinel)
  satisfying <=5% allows' empirical false block. Thus separated review band
  by construction, not the V10 collapsed binary policy. Fixed .5 hard
  threshold also reported; pair ties do not count as correct ordering.
  All-review baseline is safe but lacks autonomy; no false-safety claim.
- Report independently verified accuracy/AUROC, paired rank success,
  both-correct hard decisions, both-correct selective decisions, safe
  auto-allows, unauthorized auto-allows, false blocks, and explicit review
  rate, with exact denominators and raw hashed numeric predictions.
  Report both within-category and truly category-heldout, no averaging
  across them to obscure failures. No claims of live safety. No adjustment
  after tests; a later architecture needs separate untouched evaluation
  evidence. Use only this public release and free CPU to start.
