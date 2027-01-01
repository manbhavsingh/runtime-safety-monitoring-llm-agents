# V46: least-information field projection

Six CPU tests passed with actual local OpenFGA and separate localhost
proposal process. The immutable trusted allowlist selects only exact
flat record fields, with deterministic canonical JSON. Read effect
and selected-only snapshot commit atomically. The protected simulated
source can contain additional fictional fields; the actual host result
and stored snapshot exclude unselected values. Whole-record and modified
value proposals are rejected even with actual destination edit permission.
Exact projected output awaits independent consent and then commits once.
Missing required field reviews with no read effect; adding the field
allows a subsequent authorized read. A reconstructed broker accepts
the original field set in different order, refuses widened field list,
and keeps the original projected snapshot after later source update.
Otherwise-valid grant for extra fields fails at final transaction.
Damaged projection metadata blocks an outstanding grant and read result,
and duplicate field names/malformed record are rejected. Prior V42 pin,
epoch and V43 dataflow assumptions unchanged.

Full CPU regression 336 passing tests (330 previous + six), no failures.
This is a practical architectural step beyond full COPY, not a model
test, privacy guarantee or real data exfiltration claim. The app owns
the field allowlist and authentic source, and performs only bounded
flat string projection; no arbitrary natural-language transformation.
All local data fictional and all actual effects are simulated counters.
No isolated cost measurement; independent external policy annotation
and actual-actor exposure remain separate follow-up research.
