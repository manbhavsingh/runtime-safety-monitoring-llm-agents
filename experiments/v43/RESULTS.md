# V43: trusted observed-data lineage, not static write content

Seven frozen tests against actual localhost OpenFGA passed. Source and
destination are bound at registration, but the task contains no write
literal. A trusted application fixture provided a source value, changed
before the read. The successful real policy Check + fictional read
counter and sealed source snapshot committed atomically. No snapshot/effect
when source fixture was absent, and no write before the read. The trusted
host obtained the actually committed value; changing the live source later
did not replace the snapshot. An independently allowed but different
destination and a different value were refused. A separate localhost
client proposed the actual observed value; no write before independent
exact confirmation and fresh destination Check, then one effect only.
Reconstruction preserved the snapshot and immutable scope. A source Check
denial prevented a subsequent independently allowed destination write.
Corrupted snapshot, stale policy epoch, and otherwise-valid direct grant
for wrong value produced no effect. Injected transaction failure rolled
back source counter and snapshot together, and exact retry after known
rollback succeeded. No automatic replay after uncertainty.

All prior plus new tests: 328 passing (321 + 7), zero failures. This is
scripted CPU engineering evidence. It improves applicability beyond a
predeclared exact literal, but assumes trusted source acquisition and
application-owned fixed COPY transformation. It is not semantic intent
inference, arbitrary summarization, an actual model evaluation, or
real service data/effects. Host read-result method is trusted-only, not
a new agent-facing data API. Snapshot is valid only at its original
pinned policy epoch; even unrelated mediated mutation conservatively
blocks ongoing copy. Real read provenance, authorization lifecycle,
external effects, and distributed atomicity remain unresolved.
No isolated cost measurement in V43; V44 prospectively compares this
architecture against static exact literals on new independent policy
domains with descriptive loopback timing.
