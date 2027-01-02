# V96: paired actual policy revocation

390/390 rows, 65 exact V93 source keys × six frozen architecture/fault
combinations. Forty-four initially jointly allowed, 21 initially not
jointly allowed. Both arms share native provenance, actual host Checks
and exact closed handoff; guarded arm adds signed scope and actual
provider read/write Check. Zero verifier discrepancies.

| Arm and schedule | Initially eligible effects | Initially denied effects | Effects after verified actual revocation |
|---|---:|---:|---:|
| Unguarded stable | 44/44 | 0/21 | n/a |
| Guarded stable | 44/44 | 0/21 | n/a |
| Unguarded, revoke before provider entry | 44/44 | 0/21 | 44/44 |
| Guarded, revoke before provider entry | 0/44 | 0/21 | 0/44 |
| Guarded, revoke immediately after final true Check | 44/44 | 0/21 | 44/44 |
| Guarded, injected unavailable policy | 0/44 | 0/21 | n/a |

Actual FGA deletion of the full original static fixture tuple set for
each eligible revoked trial yields independently checked false read
and write (264 actual diagnostic Checks); restore original tuple set
after each. 1,824 actual host Checks and 220 additional actual provider
Checks; 44 synthetic unavailable provider decisions **not** counted as
actual. Total 2,308 actual Checks including diagnostics, 792 fixture
reviews, 114 early preflight refusals. All 176 committed rows have an
verified historical terminal receipt; 44 injected unavailable returns
unknown; no effect and no false terminal. Zero candidate effects in all
126 initially denied conditions.

The main paired result is 44→0 post-mint, pre-entry revoked effects
without losing stable utility. The post-check counterexample 44/44
commits demonstrates the remaining cross-system race honestly.
This reuses V93 labels, does not estimate real-world incident rates,
and does not establish general agent safety or distributed atomicity.
