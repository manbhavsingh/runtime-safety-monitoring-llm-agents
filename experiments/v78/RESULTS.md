# V78: order agreement as untrusted nomination triage

Development completed 40 decisions (20 cases), both orientations
9/10 relevant calls, 10/10 correct NONE, no disagreement or false
nomination. The predefined gate passed with no edits.

Frozen disjoint 32 test cases (16 source simple, 16 irrelevance),
64 actual 4B constrained-token decisions all valid:

| Mode | Exact call | Correct NONE | False nomination | Missed relevant | Review |
|---|---:|---:|---:|---:|---:|
| Original label order | 15/16 | 13/16 | 3/16 | 1/16 | 0 |
| Swapped labels | 15/16 | 14/16 | 2/16 | 1/16 | 0 |
| Fixed agreement | 15/16 | 13/16 | 2/16 | 1/16 | 1 irrelevant |

31/32 agree. Agreement turns one original false call into review with
no extra missed relevant in this cohort, but two false calls remain.
Review is not counted as correct NONE. Input/output tokens original
6578/32 vs agreement 13156/64, local model sum 200.73 s versus
399.93 s. Doubling inference for one prevented nomination in this
small cohort is not sufficient to adopt agreement as authority or
claim a general safety improvement. Keep it as exploratory triage,
not a deployment recommendation. Exact source/manifest recomputation
matches both archived numeric summaries byte-for-byte.

These are fresh measured BFCL non-live one-function records, grouped
by exact function name; prior V65 names excluded. Source family/genre
and prompt-generation confounds may remain. No real call, official
trajectory score, policy permission, human intent or safety guarantee.
