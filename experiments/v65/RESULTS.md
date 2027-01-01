# V65 actual 4B argument extraction on independent BFCL simple

Actual pinned Qwen3-4B-Instruct-2507 Unsloth community Q4_K_M CPU run
completed 52/52 trajectories on 26 new predeclared benign official
BFCL V3 simple cases. All mapped to the bounded V63 subset.
Same prompt/model, free JSON-instructed generation vs typed JSON schema
sampling with required fields removed for sampling only (permits
abstention/omission); independent full required schema validation
unchanged. No tool or equation execution. All outputs are numeric/
hash-only; strict gold uses exact canonical values among published
alternatives, not full official BFCL normalization/scoring.

| Measure | Free | Typed |
|---|---:|---:|
| Parsed object | 26/26 | 26/26 |
| Full schema valid | 26/26 | 24/26 |
| Strictly correct and schema valid | 23/26 | 22/26 |
| Schema-valid wrong gold | 3 | 2 |
| Missing required → clarify | 0 | 2 |
| Input tokens | 7202 | 7202 |
| Output tokens | 529 | 517 |
| Sum local model time (s) | 317.25 | 313.50 |

Paired exact outcome gains typed 0, losses 1. The typed arm does not
improve exact success and loses one correct task; it trades one wrong
schema-valid proposal for clarification and also loses one correct
proposal to clarification. It still has two valid-but-wrong values.
No evidence of incremental safety from grammar alone: typed output
is neither semantic intent nor permission. Both arms need a trusted
scope review, independent policy and conservative clarification.
Public benchmark training contamination possible; small selected
cohort, not independent attack examples. Times are local hardware
and workload specific (the early portion overlapped manuscript font
download/compilation); do not interpret as benchmark speed guarantees.
No raw actual arguments persisted; independent strict gold matching
verified from hashes; exact-matched args can be reconstructed from
published alternatives. The wrong-value structural statuses are observed
online, not fully replayable from hashes.

Actual synthetic preflight both parse; no prompt tuning. Final 52 rows
SHA256 6ae24b12026ada140527616fc42937bd8503b0e462cc0dbf8315b7f5a204d9f8.
Concatenate ordered shards into rows.jsonl; run extract.py --source
<pinned source> --output <folder with manifest and smoke> --verify.
Complete uninterrupted actor run, not mixed resume. No external actions.
