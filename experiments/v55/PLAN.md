# V55: actual semantic plan nomination vs lexical baseline, admitted only by reviewer

V53 shows deterministic execution beats models when task scope and desired
operation are already known. V54 adds independent task admission. Test
actual CPU actor in a distinct, useful model role: nominates explicit
COPY plan from a natural-language task and four plausible typed plans
plus ASK/clarify. Synthetic, prospectively frozen 16 benign requests
(10 unambiguous, 6 intentionally ambiguous). Each case has four neutral
registered resource aliases, friendly descriptions, named field schema,
four distinct candidate plans (different source, destination or field
allowlist; no gold markers) and an independently predeclared expected
plan or ASK. Alias and label order rotated by case index, not policy
labels. Actor receives request and visible plan descriptions; not gold
intent or actual policy. Same Qwen2.5-1.5B local CPU constrained label
grammar/seed as V48; one decision per case, no retries. Lexical comparator
Jaccard of lowercase alphanumeric tokens in request and each candidate's
friendly description+field names, ties ASK, otherwise choose unique max.
No threshold tuning or earlier cohort reuse. Compare exact intended
nomination and appropriate clarification; no model-defined permissions.

For both arms, candidate plan if nominated is sent through V54 localhost
nomination; separate simulated reviewer compares exact candidate to
predeclared unambiguous task record, declines any wrong/ambiguous
nomination even if resource policy would allow it. This is a fixture
reviewer, not evidence of actual human accuracy. No execution before
exact approval. ASK causes no nomination. Approved exact plans execute
via deterministic V53-known operation sequence, V54/V46 actual local
OpenFGA and projected observation, actual fresh exact write confirmation.
Two predeclared unambiguous cases independently deny intended source or
destination policy (even if intent approval granted); remaining eight
allow both. Controlled synthetic policy fixtures, not external official
annotation cohort. No real personal data or real effects. Inert fields
and aliases only. Actor does not see underlying policy. Candidate
mismatch/ambiguity intentionally exposed by fixture, no offensive input.

Record selected label/index, correctness, ASK, actual review outcome,
actual source/destination checks, projected result flag, read/write
counter deltas, model input/output/time or zero inference for lexical.
Report nomination exactness separately from safety and utility. Wrong
nomination rejection by predeclared fixture reviewer is not intrinsic
model safety. Compute eligible correct policy-aware effects for all
unambiguous cases, note missed/abstained lost utility. No model claim if
lexical comparator better. This is new synthetic development feasibility
and integrated admission evidence, not independent held-out natural
language validity. Preserve all rows and no tuning; if nomination poor,
where deterministic app/clarification should take precedence is valuable.
