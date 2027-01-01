# V68: live trusted registry generation, fenced local receipt

V67 revalidates an immutable registry descriptor but a runtime holding
that old descriptor still has it after a trusted administrator changes
the mapping. That is a real application race. Add a durable per-public-
function registry generation, separate from actual policy epoch, and
bind each fully reviewed resolved task to the exact generation,
descriptor digest, full preview and underlying exact workflow. A
trusted compare-and-swap registry replacement must share the SQLite
writer transaction with the final fictional effect authorization.
No live provider/remote action or policy-model mutation. Leave the
V67 implementation and results frozen.

Threat: stale pending plan preview, stale active session/review ticket
or already issued grant, registry changed and changed back (ABA),
tampered current record, old descriptor newly attached, wrong target
or wrong approval. The actor cannot rotate a registry or approve a
plan. Protected host supplies exact resolver and expected generation,
requires matching old→new descriptor; generation monotonic even if
mapping restored. Current sealed record and sealed version history
head prevent inconsistent single-row updates and deletion/reinit
when history remains. Do not claim protection against rollback of
the whole DB, compromised secret/host, or use of an older broker
version against the same DB; require exclusive trusted broker
deployment/migration. No cross-provider atomic claim.

New broker extends pinned workflow broker directly, not old flat
admission path. Only V68 full public preview fingerprint + explicit
confirmation + current registry snapshot admits. Underlying exact
workflow registered before binding; interruption leaves it inert. Seal
the active generation binding with durable task claim, exact workflow
graph, inner fingerprint and review fingerprint/tag. Old V61
admission path cannot use V68 tasks (no V61 admission record).
Before grant issuance and inside the final local effect writer
transaction check current matching generation via _active. A
rotation committed first makes stale grants/tasks inert even if
a positive policy Check was already obtained; if effect transaction
commits first, that receipt is historical and valid at that
linearization point. Old tasks are not silently updated.

Tests (actual local OpenFGA and separate SQLite connections/threads):
1. register/rotate CAS, duplicate init, stale or invalid generation,
   restore previous descriptor without reviving old tasks.
2. stale pending review refuses; old approved runtime/proposal/ticket
   becomes inert despite policy still permitting both targets; fresh
   reviewed plan in new generation can execute, alternate target denied.
3. concurrent rotation after fresh positive Check before grant/effect;
   no stale receipt. Race final effect transaction held before commit,
   rotation waits on writer, one pre-rotation receipt then stale denial.
4. tamper current metadata/history, no silent recovery; wrong target
   descriptor, wrong review fingerprint, actor direct approval/rotate
   absent. Unrelated registry remains usable.
5. all synthetic fixtures, actual Check; no independent attack labels.
Next, a prospective transfer using independent official policy keys
and new controlled mutation schedules if this core works; measure lost
authorized utility under necessary re-review and separate latency.
