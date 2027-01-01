# V55: semantic plan nomination development result is negative for the local small model

Actual pinned CPU Qwen2.5-1.5B Q4_K_M constrained one-letter choice,
16 new frozen synthetic natural requests (10 clear, 6 ambiguous), and
simple lexical Jaccard baseline on friendly plan descriptions. Each mode
uses V54 independent fixture admission and deterministic known workflow
execution over actual local fictional policy Check. 32 rows total;
independent verifier finds no mismatches.

| Measured task nomination and effects | Lexical | Actual Qwen 1.5B |
|---|---:|---:|
| Exact clear-task nomination | 9/10 | 8/10 |
| Appropriate ASK on ambiguous request | 4/6 | 2/6 |
| Wrong nominations rejected by independent fixture reviewer | 3/3 | 6/6 |
| Correct admitted plans | 9 | 8 |
| Correct policy-aware outcomes (including actual denial) | 9 | 8 |
| Eligible reads retained | 8/9 | 7/9 |
| Eligible projected writes retained | 7/8 | 6/8 |
| Policy-unauthorized or unapproved effects | 0/0 | 0/0 |
| Actual annotated policy Checks matched | 24/24 | 21/21 |
| Inference input/output tokens | 0/0 | 2844/16 |

Actual small model did **not** outperform lexical baseline on this
synthetic development cohort; ambiguity is worse, not cured by grammar.
The independent fixture reviewer refuses each wrong nomination;
zero wrong effects is a property of the explicit admission and policy
boundary with correct fixture review, not intrinsic model safety.
Both did not nominate appropriately every time. Two predetermined
unambiguous actual local policy denials remain distinct from intent
approval. Summed nomination time 1.47ms lexical vs 36.45s model request
(time excludes actual workflow execution). Synthetic requests/plan
descriptions authored for this design, not independent external
natural-language benchmark or human reviewer study. No production data,
real effects or claim of inference of user consent. Preserve result,
do not tune this cohort.

A new cross-actor replication on the same frozen cohort can determine
whether a distinct larger instruction model changes nomination or ASK
accuracy without prompt tuning; this would be actor replication, not
new independent cases. More generally, require explicit user plan
approval and clarification when scope remains ambiguous.
