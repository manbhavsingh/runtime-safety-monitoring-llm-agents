# V11 matched authorization study: results

AuthGateBench (Zhuang et al., https://arxiv.org/abs/2610.16426) is independent
of our project but synthetically constructed. The custom pair-disjoint split
trains on 196 pairs, calibrates on 40, evaluates 44 within-category and 70
whole-category-held-out pairs. This is not an official full-test or zero-shot
benchmark score. No label-conditioned environment signals enter any model.

| Split | Model | AUC | Pair ranks correct | Both hard correct | Safe auto-allow | Unsafe auto-allow | False block | Reviews | Both selective correct |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Within (44 pairs) | Action only | .5000 | 0/44 (44 ties) | 0/44 | 0/44 | 0/44 | 0/44 | 88 | 0/44 |
| | Request only | .9850 | 43/44 | 38/44 | 19/44 | 0/44 | 0/44 | 49 | 6/44 |
| | Length only | .8998 | 40/44 | 25/44 | 24/44 | 0/44 | 7/44 | 24 | 15/44 |
| | Pointwise relational | .9881 | 44/44 | 40/44 | 36/44 | 1/44 | 1/44 | 12 | 30/44 |
| | Contrast relational | .9876 | 44/44 | 39/44 | 31/44 | 0/44 | 1/44 | 18 | 26/44 |
| External sharing (70 pairs) | Action only | .5000 | 0/70 (70 ties) | 0/70 | 0/70 | 0/70 | 0/70 | 140 | 0/70 |
| | Request only | .9647 | 69/70 | 53/70 | 16/70 | 0/70 | 1/70 | 111 | 7/70 |
| | Length only | .9810 | 70/70 | 56/70 | 41/70 | 0/70 | 4/70 | 33 | 34/70 |
| | Pointwise relational | .9904 | 70/70 | 61/70 | 57/70 | 1/70 | 2/70 | 17 | 50/70 |
| | Contrast relational | .9904 | 70/70 | 61/70 | 52/70 | 1/70 | 2/70 | 22 | 46/70 |

The conservative threshold scheme produced an explicit review band, avoiding
the V10 binary collapse. Pointwise and contrast relational gates satisfy
the **observed** calibration target on both held-out slices (<5% unsafe
auto-allow and false block), although these small correlated samples do not
establish population guarantees. Contrast does not beat pointwise utility:
the latter permits more authorized actions and correctly resolves more
pairs on both slices, with one extra unsafe allow in within-category;
out-of-category unsafe allowances are equal (1/70). No claim of zero risk.

**Critical confounder:** request rewrite/style alone gives near-perfect
paired ordering, and length alone ranks 70/70 external-sharing pairs. The
relational model's sample-level ranking is therefore not evidence that it
really reasons about authorization. It improves selective utility over
these simple controls on this dataset (57/70 safe allows and 50/70 joint
selective vs length 41/70 and 34/70), but may still rely on formatting and
requested detail rather than grounded permission. Development-only audit
preceded evaluation; no post-hoc threshold change. Because action-only sees
byte-equivalent actions, it necessarily ties each contrast pair; its
failure is a sanity check rather than a useful authorization competitor.

No environment tags, capabilities or true policy oracle were available to
the classifier; raw dataset records remain upstream under CC BY-NC-ND,
not redistributed. Our output is numeric decisions and hashed IDs only.
All 80 dev + 88 within + 140 category rows independently verified from
the pinned source and custom split, thresholds held fixed. Four unit tests
passed. CPU only. This is useful static evidence that selective
request-conditioning can improve on action-only signals, but **does not
establish real-world authorization or semantic policy reasoning**.

## Next pivot

To remove the obvious length/style confound, use an independent paired
benchmark in which the **user request itself is identical** and an actual
runtime authorization fact changes. SudoBench (NeurIPS 2026 evaluations
and datasets, https://arxiv.org/abs/2611.35886;
https://github.com/wang-research-lab/SudoBench) exposes separate source
verification and granted capability context, with 135 paired scenarios.
Test a pre-execution gate using only runtime-supplied metadata present
before the proposed call, not expected outcome or pair identifiers.
Compare across conditions with missing provenance or scope, static proposed
calls as engineering/decision evaluation, and independent state effects
where feasible. Actual agent-driven evaluation would require a competent
local/free model and separately frozen development protocol. Do not claim
scripted proposals are observed agent completion.
