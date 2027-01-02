# V103: one explicit compound approval for an already known exact task

The V99 epoch-bound architecture normally uses plan, local-effect,
and handoff reviews separately. V103 offers an explicit optional
compound preview naming all three decisions, exact source context,
fixed provider activation/lease, exact operation ID and permanent actor
closure. The consent is separately sealed in the local broker and
checked again inside the handoff and capability mint transactions.
Actor cannot confirm it; normal approval and direct effect confirmation
refuse. No future/unknown task authorized. Twelve actual local tests
pass (wrong consent/candidate, expiry, policy revoke, tamper before and
after handoff, coordinated epoch change, lost receipt, restart,
legacy broker incompatibility). The separate V99 path is unchanged.

On the exact previously frozen V102 actual 4B nominations, 28 matched
compound replay rows have identical document effects, issuance,
dispatch/history, observations and actual policy decisions. Useful
effects 13/13, invalid effects 0, 119 actual host/provider/operator
Checks in both. Fixture reviews 52 → 20 (61.54% fewer).

Independent engineering repeat of all 260 V100 frozen actual policy
schedules over the same 65 source keys also matches **all 260** other
semantic fields exactly, excluding review count and elapsed time;
actual Checks remain 2,712. Reviews **792 → 264** (66.67% fewer).
Stable 44/44, 88/88 fresh eligible after coordinated restoration;
0/88 stale coordinated effects and 0/84 initially denied; the 44/44
deliberate out-of-band residual still commits. These are repeated
source conditions, not independent new agent observations.

The quantitative saving is in fixture review events, not proof that
a person understands a compound prompt, less deliberation time, or
a production user study. Explicit low-risk exact scope and informed
review remain preconditions. No external service or real mutation.
For transfer verification, decompress archived rows.jsonl.gz to a
separate output folder containing manifest.json, then run
transfer103.py --verify against the official pinned source.
