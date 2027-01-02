# V87: early trusted write preflight cost comparison

212 controlled rows on same 53 V85 official source keys and four
schedules; all frozen matched source cases pass. A protected actual
write preflight after authenticated source acquisition and target
resolution refuses 14 write-denied keys per schedule before plan
review. Ten read-denied keys still clarify, 43 signed observations and
29 local intents/handoffs per schedule unchanged. All 212 acquisition,
handoff, source clarification and candidate provider effect semantics
match V85; stable and lost response each retain 29/29 eligible effects,
0/24 denied; conflict and expiry each block all candidate effects.
29 lost responses recover exact historical receipt.

Review actions 101 -> 87 per schedule, 404 -> 348 total (56 fewer,
13.86% reduction). Actual policy Checks 183 -> 212 stable/conflict/
lost, 125 -> 154 expired, 674 -> 790 total (+116, 17.21%). All
790 actual Checks match source subject, target, relation and label.
This cost tradeoff avoids futile explicit fixture review at expense
of another Check per eligible task. Preflight never issues grants,
and does not replace any later approval/check. No actual human
review cost or production latency claim. Same source labels, no
model inference or real provider. Independent row verification
matches saved metrics. Focused post-preflight revocation/unknown
cases to be added separately; no overclaim.

Five additional focused edge tests passed with pinned actual local
OpenFGA: policy unknown/exception creates no review ticket; changed
fact or expiry during an independently actual-allow preflight creates
no ticket; policy revoke after true preflight and plan approval still
blocks fresh runtime proposal; changed fact after true preflight
invalidates pending approval. Fictional provider revision unchanged
in every test. These are controlled edge tests, not additional
operational transfer source cases.
