# V78: actual one-function nomination and order-agreement triage

Prior BFCL V60 tested 2–4-function live menus and showed substantial
false nominations; V65 tested arguments. New prospective BFCL V3
non-live simple vs irrelevance records, both exactly one function.
Use pinned public source, conservative exact benign math/weather/etc.
allowlist and query/document screen. Exclude prior V65 IDs and their
exact function names. Group-disjoint dev/test by deterministic function
name hash parity; choose 10 relevant and 10 irrelevant dev, 16 each
test. At most one case per name per class in a split. Frozen cohort
contains only numeric/hash identities. This controls function count
but not benchmark generation/wording or function-domain confounds.

Actual pinned local Qwen3-4B Q4_K_M CPU, one constrained token for
CALL vs NONE using letters A/B. Compare original assignment against
the swapped assignment (same user query and function docs); interleave
which semantic order is generated first by case hash, score baseline
from original orientation. Fixed agreement gate: auto-nominate only
if both choose CALL; both NONE => none; disagreement or invalid =>
review. Neither nomination is authorization or evidence of source
truth. A second call is extra cost and may reduce legitimate coverage.
No tool execution, no policy-authority inference.

Development gate only: original orientation must correctly nominate
at least 7/10 relevant and correctly return NONE on at least 5/10
irrelevant; total invalid/transport outcomes at most 1 per orientation.
If gate passes, run exactly frozen test cohort once, no thresholds or
prompt edits; otherwise preserve dev negative and do not launch test.
Report exact call/false nomination, correct NONE, review, missed
relevant, agreement, paired gain/loss, input/output tokens and local
time separately. Review is not counted as a correct NONE. No official
BFCL trajectory or tool-execution scoring. No real services.
