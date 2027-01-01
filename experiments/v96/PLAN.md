# V96: paired actual revocation transfer

Use the same 65 exact source-policy keys and six families as V93 for
a paired architecture comparison, not an independent new cohort.
Same native read, preflight, host runtime authority and exact closed
handoff in both arms: V92 native capability-only provider, and V95
guarded provider with signed exact additional policy envelope and direct
just-in-time Checks. Cross every key with six frozen arm/schedule
combinations: both stable; both actual policy revocation after mint but
before provider entry; guarded residual actual revocation after provider
final true Check; guarded injected unavailable provider policy.
For revocation delete all original fixture tuples in the actual source
store after capability issue, record independent actual read/write
Checks after deletion, and restore exact original tuples subsequently
using a finally block. Initially denied rows never mint and are not
mutated. If deletion does not revoke, independent verifier must report it,
not assume a denial. Distinguish initial-label-denied effects from
post-revocation effects; score direct provider Check and costs. We expect
guarded provider blocks pre-entry revoked capability compared to bearer
baseline; residual cross-system race may still commit. Fictitious local
documents and actual local policy; no real provider, model, or human
outcome. Preserve all rows and negative results.
