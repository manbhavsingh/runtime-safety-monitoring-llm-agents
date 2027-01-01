# V14 review and exact approval workflow

V12's missing capability evidence requires escalation, not label-derived
permission. V14 connects V12 source/scope policy to V8 exact durable grant
and fictional effect. The client can submit only scoped session token,
tool/resource/arguments/request ID. The trusted host alone controls evidence,
confirmation, ticket inspection and lifecycle. An in-process host is the
trust boundary, not a production remote authentication system.

A verified scoped **read** may execute a fictional local effect; mutation and
outbound proposals always require independent exact confirmation, even if
resource scope is valid. Review does not create permission. Before confirming,
the trusted host can inspect a defensive copy of the captured complete
proposal. The coordinator re-evaluates fresh trusted metadata. If evidence
remains missing, review stays pending; an explicit deny retires the ticket.
Only affirmative current evidence and confirmed=True issue a V8 exact
single-use grant. Tool/resource and actual argument target must match.
Ticket and session IDs are opaque/hash-tagged, bounded/expiring; duplicate
requests and concurrent confirmations cannot create a second effect. On
uncertain execution outcome the ticket is consumed, outcome remains unknown,
not safe to repeat.

## Verified engineering demonstration

Ten tests pass; initial tests failed while modules absent, then green.
Includes exact resource binding, client confirmation-field rejection, stale
and missing evidence, explicit denial, immutable snapshot, wrong session,
expiry, session closure, duplicate requests, concurrent review and uncertain
post-commit acknowledgement. A disposable local demo produces:

- authorized synthetic read: one effect;
- mutation review: zero effects before confirmation;
- unconfirmed review: zero effects;
- independently confirmed exact mutation: one effect;
- replay denied; unverified request denied with zero effect;
- metadata-only audit checked against fictional identifiers and raw values.

Run from this directory:

```bash
python -B -m unittest test_review test_demo -v
python -B demo.py
```

This prototype uses only a fictional SQLite counter, not actual files,
messages or HTTP requests. The coordinator's in-memory review table expires
on restart; no distributed review service, real identity authorization,
external state reconciliation, public admin UI, or actual human confirmation
system is established. A review workflow is not an empirical model result;
V13 agent-driven experiment remains separate. Missing proof of scope does
not become permission simply because a model or even an untrusted client
marks a request confirmed.
