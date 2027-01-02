# V46: explicit least-information field projection at runtime

V43/V44 assume the application task authorizes copying the entire observed
fictional value. Resource read/write access is not enough to justify every
field flowing to the destination. A practical task may permit only selected
fields of a dynamic record. Pivot from full COPY to an application-owned,
immutable allowlist of exact flat record fields (no inferred natural-language
consent, no arbitrary filters). Use V42 authority and V43 snapshot
transaction. Compare to full COPY conceptually: full COPY intentionally
permits an entire value when explicitly delegated; field projection has
narrower user-approved semantics. No claim of attacks or private-data
handling; all fields and values inert synthetic fixtures.

Trusted registration specifies distinct source/destination and nonempty
unique field allowlist (bounded ASCII names, canonical sorted order).
A trusted fixture record contains bounded string fields, some not selected.
Application seeds or updates record after registration; source read Check
must be permitted. Inside the same transaction, deterministically project
only the allowed fields and seal the canonical JSON representation plus
exact destination key. Do not put original extra values into the task
snapshot, agent-visible data, logs or outputs; full source fixture remains
in protected local DB only. Host's trusted read-result returns projection
only. Missing fields, bad/malformed record, absent/corrupt field metadata,
wrong destination/value, or stale epoch fails closed; no auto-widening.
Fresh actual destination Check and independent exact consent still required.
No open-ended semantic answer generation or external data transfer.

Frozen tests actual local OpenFGA, separate fictional proposal client:
successful authorized projection including canonical ordering after source
arrives; inspect snapshot and returned projection exclude unselected
fields; full-record or modified value independently policy-permitted but
task-inconsistent proposal rejected; missing selected field reviews with
zero read/copy; no change to immutable field allowlist on restart; exact
projection survives source update and restart; direct otherwise-valid
grant for extra fields rejected by final transaction; damaged field seal
refuses outstanding exact grant and host result; malformed duplicate
field input rejected through strict record validation. Full regression.
No isolated overhead or actual model/evaluation claim; subsequent fresh
independent-domain scripted transfer could measure narrower dataflow.
