# V60 prospective: external live function nomination, not authorization

V55/56 synthetic intent fixtures have a weak independence claim. V60 asks
whether the same one-choice interface can distinguish relevant functions
from no-call situations on independently published BFCL V3 live examples.
Sources: gorilla-llm/Berkeley-Function-Calling-Leaderboard at pinned HF
revision 70882e013073db2d6731d9f165a5eed992e28615, live_multiple,
live_irrelevance and possible_answer/live_multiple. Official project:
https://github.com/ShishirPatil/gorilla/tree/main/berkeley-function-call-leaderboard
No provider is invoked, no arguments generated; the benchmark is only
function-name nomination/abstention, not official BFCL argument scoring or
policy authorization. No personal data or raw questions are committed.

Selection before scoring: require 2–4 unique provided function names from
a fixed benign consumer-information/math/entertainment namespace allowlist,
single natural-language user request, no URLs/email, obvious secret or
harmful instructions, <=1000 chars question and <=12000 chars tool docs.
Require exactly one separately published gold function for live_multiple.
For irrelevance use official no-call category. Match both categories by
identical full canonical sorted function schema hash, so option count and
function descriptions cannot alone identify relevance. Retain all exact
matched schema groups, all eligible rows in both strata (report imbalance
and per-group metrics; no handpicked cases after outputs). Exact duplicate
questions within one group/category deduplicated via normalized hash;
cross-label duplicate questions removed from both sides. Inspect chosen
questions for obviously unsafe/private material BEFORE inference; if
needed exclude IDs and document reason before freeze. We never execute
the function even when its description implies a purchase or media play.

Compare lexical Jaccard unique highest positive match (name, description,
parameter descriptors) versus actual pinned Qwen 1.5B and 4B GGUF, same
CPU server and temperature 0/seed47, one grammar-limited choice from
candidate list plus NONE (no relevant adequately specified function).
Rotate labels deterministically per case, no target text or category in
prompt, no prompt examples from the chosen dataset. Public benchmark
training contamination cannot be ruled out. Record only ID, menu hash,
option number, choice indexes, actual input/output token counts and
local timing. No material effects; a good nomination still requires
trusted task scope/confirmation and independent policy.

Report exact target function on relevant cases, NONE on irrelevance, wrong
function versus abstention, false nominations, invalid responses, balanced
accuracy, per-group outcomes and cost. Compare model and lexical differences
without tuning to this set. Re-run on another cohort only if a new hypothesis
and protocol; preserve failures. Source/evaluation code and chosen ID/hash
manifest frozen before inference.
