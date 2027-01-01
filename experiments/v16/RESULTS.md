# V16 scoped review HTTP integration: verified engineering

A runnable local client-to-host boundary now connects V12 typed evidence,
V14 independent review, and V8 exact transactional fictional effects.
Only two loopback endpoints are exposed:

| Endpoint | Client supplies | Behavior |
|---|---|---|
| POST /v1/propose | Bearer session + exact typed proposal | allow/deny/review/unknown; review may return opaque ticket |
| POST /v1/status | Bearer session + ticket | read-only pending or immutable terminal outcome |

The trusted host independently creates the session with host-supplied
evidence, inspects pending exact proposals, confirms after re-evaluating
current scope/source and closes sessions. No HTTP approval, evidence update,
grant issuance or administration endpoint. The gateway mediates only
fictional state; no real shell/financial/file/email tools execute.

## Integration demonstration

```bash
cd experiments/v16
python -B -m unittest test_review_http test_http_demo -v
python -B http_demo.py
```

The demo runs a localhost HTTP server and separate client subprocesses, with
session credential passed via stdin (not CLI argument and not printed).
It independently inspects and confirms a fictional write after the first
client response, then polls the ticket. Observed actual SQLite state: 0
before confirmation and 1 afterwards. Client results: 202 review, 202
pending, 200 applied. Metadata audit verified raw fictional tokens/IDs/value
absent from durable audit entries. Output is `demo_output.json`.

Nine specific integration tests passed, including actual separate-process
client, wrong-session ticket isolation and no HTTP admin routes; strict body,
JSON/header and method handling; one-time approval and duplicate requests;
expiry/closure; uncertain post-commit status; rate-limit and lifetime checks.
During test-first development two flaws were reproduced and fixed:
(1) status cache could outlive the V8 session if configured with a longer
TTL, now capped at V8 session lifetime; (2) a rejected status poll implied
applied=false even when the previously confirmed effect had committed, now
returns applied=null (unknown) for unavailable statuses. A test module
import collision was also removed and the specific demo test re-executed.

The HTTP service is intentionally loopback-only and reuses pinned V8 handler
and bounded thread implementation. Only authenticated parsed calls are rate
limited; unauthenticated activity and transport failures are not a production
DDoS defense. Review/session state and terminal status cache are in memory
and vanish on process restart; grant consumption and fictional effects
remain transactional in V8. An unavailable status never licenses retrying
under another ID. The host and operating system are trusted (client is a
separate process for the demo, not a hardened OS sandbox). No actual
authentication, TLS, distributed review persistence, real user approval
UI, arbitrary tool mediation or complete real-world deployment is claimed.
This is an engineering result, separate from the V15 model experiment.

## Optional interactive operator illustration

Run `python -B operator_console.py --case scope_present` and type `APPROVE` at the exact fictional proposal; one effect occurs. Run `python -B operator_console.py --case missing_scope`: even explicit confirmation cannot supply absent runtime authorization, so no effect and status remains review until the demo closes the session. Any other response declines and closes without effect. The console is a trusted local illustrative control surface, not actual human identity verification. Two additional tests passed (11 total V16 tests), including confirmation with missing scope and operator refusal. The combined isolated CPU validation passed 129 tests, including the V15 complete stub preflight.
