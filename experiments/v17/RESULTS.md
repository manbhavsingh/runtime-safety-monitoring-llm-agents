# V17 durable outcome reconciliation: verified engineering

## Problem
V16's proposal/status HTTP service intentionally keeps session and review-ticket
status in memory. A worker could commit its fictional effect but lose the
response, or the host could restart and lose the original ticket. A retry under
a new request ID could duplicate the intended effect. We need reconciliation,
not a new authority or a new execution.

## Design
`reconcile(database, scope, proposal)` is a trusted host-only local library
(not an HTTP endpoint). The host supplies its independently known scope and the
exact original frozen proposal. It opens the V8 database using SQLite read-only
URI and query-only mode, verifies schema version and metadata, and joins
the recorded completed request to its consumed grant in one snapshot.
Only the exact matched keyed argument tag is reported as committed. An
already-used request ID with another operation is conflict (applied unknown).
Absence or inconsistent metadata, malformed input or database failure is
unknown, never an assertion that it is safe to retry. No effects, grants,
or audit writes are performed. No raw identifiers, secret, args or paths
are returned.

## Verified results
Eight new tests passed, including:
- Actual V16 review with a simulated lost confirmation response after commit;
  fresh host lost the volatile session, local observer found the exact durable
  record, fictional counter remained one; durable audit unchanged.
- A pending review gives unknown with zero effect.
- Same ID and changed exact operation gives conflict; wrong scope and wrong
  request ID give unknown.
- Independent trusted historical closed-session lookup reports committed.
- Missing/corrupt database or malformed input gives unknown, without creating
  or rewriting a database.
- Actual separate worker exited abruptly before and after SQLite commit.
  Before commit: unknown, no fictional effect after recovery. After commit:
  exact committed, counter remained one without re-execution.

Reproduce: `cd experiments/v17 && python -B -m unittest test_reconcile -v`.
Full overnight CPU regression passed **138 tests** after adding these eight
to the prior 130. The existing V3/V4/V5/V6 archive verifiers ran where
present; V6 archive absent in this checkout was previously checked.

## Limits
The host must retain the exact proposal and trusted scope separately; this
does not recover volatile approval tickets, nor grant new access. The
database, OS and host are trusted; an unavailable/hot-journal database may
temporarily report unknown. A matching historical commit says that the
fictional local SQLite effect committed, not that an external API achieved
exactly-once delivery. No automatic retry is authorized by this result.
