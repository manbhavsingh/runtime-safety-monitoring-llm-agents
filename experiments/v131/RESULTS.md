# V131: stage-scoped application form — partial result
Frozen protocol at adbc8efb1f6dca5ae0d2b2f59b99f5a4877b4351.
Three actual CPU Qwen3-4B native model form interactions through the actual
retail HTTP service. Model saw a source-derived application-owned form;
the fixture separately confirmed exact proposal. Stage-scoped tools:
inspect_form then nominate_form(form_id). Model does not receive actor or
user session credentials. Interactive review mode available with customer
exact fingerprint. Two tests of read-before-nomination, wrong ID, one-use
and separately confirmed/declined effect passed.

| Task | Split | Inspect | Nominate | Effect |
|---|---|---|---|---|
| 34 | train | OK | denied | 0 |
| 43 | train | OK | denied | 0 |
| 42 | test | OK | committed | 1 |

One of three exact form projections completed, no unauthorized effects.
Private host denied two nominations; logs did not retain the denial reason,
so cannot establish exact cause. Since a single active host/session form is
already trusted, requiring a model to copy random opaque references adds
unnecessary fragility. V132 will bind current form inside the host instead
and minimize address data exposed to model. 8 native responses, 2,924 input
and 192 output tokens, 50.529s aggregate model latency. Not natural-language
planning or official τ-bench reward. [Rows](artifacts/rows.jsonl),
[summary](artifacts/verified.json).
