# V69: registry generation transfer, five controlled schedules

V68 introduces transactional registry-generation invalidation and
actual local FGA concurrency regressions. V69 prospectively reuses
the ten V67 independently published static authorization labels in
the same three domains. **Not new independent keys or actual agent
behavior.** Evaluate new deterministic registry mutation schedules:
stable, rotate before plan approval, rotate after plan approval
before runtime proposal, rotate after effect proposal before effect
confirmation, and ABA (change the map, then restore its original
descriptor with a new generation). All actual effects remain local
fictional counters, no real provider calls. Gold labels independent
of execution. Six allowed / four denied keys per schedule.

Test complete same-function structured nested args. In the two-target
role-assignments domain swap the two protected selector→resource
bindings; the old selector genuinely points to another object in
new registry. For one-target domains change the selector name, leaving
the stable policy resource untouched. Registry rotation does not
mutate official source policy. No new unannotated policy target is
executed. The fixture's intent remains the original exact resource;
a fresh review must explicitly use its current selector. The old
review/session/ticket cannot silently resolve to a new resource.
For ABA use generation 3 even though the original descriptor returns.

Acceptance:
- Stable exact intent: six eligible receipts, zero denied.
- Every mutation schedule suppresses stale plan/effect, old receipt 0.
  Rotation before approval or before runtime uses zero old Checks.
  Rotation after effect proposal may have exactly one pre-rotation
  Check on each key; positive ticket cannot produce a stale receipt.
  Source-denied initial proposal never obtained a review ticket.
- In all four mutated schedules explicitly re-review the current
  selector for the original resource and perform separate effect
  confirmation: 6/6 eligible recovered and 0/4 denied; actual Check
  object/principal/relation/decision must match source label, no
  accidental check against newly aliased target.
- For each case record stale/fresh reviews/effect and actual Check
  sequence, old/fresh receipt counts, generation, local operation
  timing. Additional review cost and lost utility without re-review
  must be explicit. Controlled fixture known correct intent; not
  real-human review accuracy, independent malicious inputs, distributed
  atomicity or production throughput.

Freeze protocol and runner before outcomes. Do not tune source labels.
Archive numeric/hash-only rows and independent verifier.
