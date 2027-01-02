# Durable scoped authorization broker

A standard-library Python, local SQLite simulator, separate from the model evaluation and evidence-monitor research. It is **not an agent sandbox, live guardrail, or external
tool executor**. The only simulated effects are updates to a table in the same
database as authorization metadata.

## Run the tests

From this directory:

```bash
python3 -B -m unittest discover -s tests -v
```

The tests create their own temporary SQLite databases, and use real Python
subprocesses for contention and abrupt-exit tests. No models, GPU, credentials,
network, or third-party Python packages are needed.

## Run the application simulator

The application demo drives the actual durable broker through a trusted host
adapter with fixed fictional sessions and explicit, separate approvals:
 
```bash
python3 -B application_demo.py
python3 -B application_demo.py --json
```

The proposal contains only the tool, arguments, and request ID. It does not
supply the principal/task authority or issue grants. The host establishes
the fictional session, independently approves exact record updates, and
dispatches via the broker. Eleven execution attempts exercise unapproved
requests, wrong principal/task, changed tool/arguments, approved record
updates, replay with a restarted broker, unregistered notification delivery,
revocation, and expiry at the boundary after another restart. An expected
successful run has two applied simulated effects and nine denials, checks
the final SQLite state and audit metadata, and prints `PASS`; CLI exit code
is nonzero on a scenario mismatch.

The notification example authorizes **only a fictional local intent record**.
There is no sender, network client, server, real recipient, contact data, or
external notification delivery. Each invocation creates and cleans up its
own disposable SQLite database. The demo uses predetermined trusted approval
decisions and a controlled fixture clock; it is not a real approval UI,
user authentication, or a model safety evaluation. JSON output gives
fictional scenario observations and summary information without revealing
bearer tokens or database paths.

Five integration tests cover trusted approval separation, observed scenarios
and state, fresh repeatable invocations, and both CLI formats.

### Minimal broker demonstration

Alternatively, use the broker directly (disposable synthetic state, no
real-world action):

```bash
python3 - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from durable_broker import DurableBroker, Scope

with TemporaryDirectory() as d:
    db = Path(d) / "demo.sqlite3"
    scope = Scope("synthetic-client", "synthetic-task")
    broker = DurableBroker(db)
    broker.open_task(scope)
    args = {"key": "counter", "delta": 1}
    grant = broker.issue(scope, "counter.add", args)
    print(broker.execute(scope, grant, "counter.add", args, "request-1"))
    restarted = DurableBroker(db)
    print(restarted.execute(scope, grant, "counter.add", args, "request-2"))
    print(restarted.read_state(scope, "counter"))  # 1
PY
```

## Trust boundary and API

A trusted, authenticated upstream adapter must construct a `Scope(principal,
task)` outside model-generated text. Only that adapter may call
`execute(scope, token, tool, arguments, request_id)` for a model. The issuer,
administrator, database, Python process and the control-plane methods are
trusted; they are not an authentication mechanism exposed to the model.

| Operation | Meaning |
|---|---|
| `open_task(scope)` | Open a principal/task pair; a closed task cannot be reopened. |
| `issue(scope, tool, arguments, ttl_seconds=300)` | Issue a random single-use grant for one exact permitted call and a bounded lifetime. |
| `revoke(scope, token)` | Revoke only an active grant belonging to that scope. |
| `close_task(scope)` | Permanently close the scope and revoke its active grants. |
| `execute(scope, token, tool, arguments, request_id)` | Validate and perform one simulated effect, or fail closed. |
| `read_state(scope, item_key)`, `audit_events()` | Trusted-only inspection; do not expose to an agent. |

The allowlist has two simulated tools: `record.set` writes an arbitrary
bounded JSON value to a scope-local key, and `counter.add` modifies a signed
64-bit counter. Argument objects are validated and frozen via canonical JSON:
objects compare regardless of member ordering, arrays retain order, and JSON
types are distinct (e.g. integer `1`, float `1.0`, boolean `true`).
No fuzzy matching, partial bindings, defaults, wildcards, or user-supplied
code. Canonical arguments are limited to 8192 characters, depth 16, and 256
members per list/object, with a 128-character key limit.

## Persistence and atomicity

Every state-changing operation opens its own connection and uses SQLite
`BEGIN IMMEDIATE`, foreign keys, durable journal mode, and synchronous FULL.
Separate broker instances/processes coordinate through the same database and
SQLite's writer serialization; no in-memory lock or token cache is relied on.

### Durable expiry and trusted clock

Grants store absolute epoch nanosecond deadlines in SQLite. The issuer chooses
a whole-number TTL in the inclusive 1–86,400 second range (default 300 seconds).
The execution adapter cannot extend or override the deadline. Under the same
writer lock, dispatch requires an active grant with a deadline strictly later
than the trusted clock value; exact deadline equality is expired. The deadline
survives restart and is checked at authorization inside the transaction, not as
a bound on the subsequent physical commit time or external execution.

The default clock is `time.time_ns`; a trusted clock returning epoch nanoseconds
can be injected as `clock_ns` for deterministic testing. The most recent
**committed** clock observation is persisted as a high-water mark. If a
later issue/execute call observes a smaller epoch timestamp (including after
restart), the call fails closed until trusted time catches up. Malformed,
raising, or out-of-range clock readings also deny issuance/execution. Revocation
and task closure remain available despite clock rollback. This is not a secure
time source: a trusted clock that stalls, lies, or rolls back before a newer
timestamp was committed can undermine absolute-time expiry. A pre-commit
abort may roll back the clock observation along with other writes.

The V2 SQLite schema migration revokes old active V1 grants without deadlines
rather than treating them as unbounded. Stop V1 broker processes before
migrating; mixed old/new binaries are unsupported and could bypass expiry.

Execution authorizes only an active, unexpired, exact grant within an active scope. The
simulator then updates state, marks the grant consumed, records the successful
request ID, and appends the success audit event in the **same transaction**.
A successful request ID cannot be used for another grant within that scope;
an active exact grant can be retried with a different request ID after a
denied duplicate-ID attempt. Denials do not consume grants or request IDs.
Revocation and execution race through the same writer lock: either the
execution commits first (no later revocation of the consumed grant), or the
revocation commits first (the effect is denied).

A pre-commit simulation exception rolls back all effect, grant, request, and
success-audit writes, then records a separate metadata-only failure event.
An abrupt process exit before commit rolls back the incomplete transaction on
reopening; there may be **no audit event for that aborted attempt**. The
post-commit/response-loss test demonstrates that the durable grant and request
prevent a second simulated effect. Storage/commit errors that prevent a
definite outcome propagate rather than asserting success; clients must not
retry an uncertain operation under a new request ID.

## Audit

The log contains timestamp, event/outcome/reason codes, allowlisted tool name
when known, and domain-separated keyed HMAC tags for principal, task, grant
and request. It intentionally omits raw bearer tokens, raw arguments,
argument digests, request identifiers and exception text. Tags make correlation
possible and are not anonymous; the key is stored in the database and audit
logs are not cryptographically tamper-evident. Keep the database, journal,
backup and process access restricted. The simulated state table intentionally
stores the JSON values that constitute the simulated effects; never place
production secrets or sensitive data in this demo.

## Verification (local deterministic tests)

21 broker tests plus 5 application integration tests (26 total) cover exact grants and restart replay; principal/task isolation;
strict JSON/tool validation; durable revocation and closure; successful request
ID replay across grants; one grant racing among 12 independent broker
instances and five separate OS processes; eight independent grants racing
with the same request ID; 12 independent grants updating the same counter;
10 revocation/execution races; exceptions and signed-integer overflow;
maximum canonical argument size; pre- and post-commit abrupt exits; expiry at
the exact deadline and after restart; TTL/clock validation; durable rollback
refusal; V1 schema migration; and metadata-only audit. The tests exercise actual SQLite transactions rather
than mocked locks.

## What is not established

- Real identity authentication, online access control, remote-service API,
  independent model or tool sandbox, or mediation of other process capabilities.
- Exactly-once **external** delivery (emails, payments, HTTP endpoints, files
  outside SQLite). Those are not part of the transaction; the simulator does
  not make any such calls. A production design needs an architecture such as
  a transactional outbox plus downstream idempotency/acknowledgement and an
  explicit failure model.
- Protection from direct database/OS manipulation or a compromised issuer;
  tamper-evident logs, distributed consensus, backups/power-loss testing,
  high-throughput benchmarks, resource quotas, token rotation, externally attested time,
  log retention policy, and cross-host filesystem guarantees.
- A proof of real-world agent safety. These are finite engineering tests,
  not model capability, attack success, or safety-evaluation results.

# Local HTTP runtime gateway

The gateway wraps the durable broker in a deliberately **loopback-only, fictional tool
execution prototype**. It demonstrates an integration boundary that an agent
client can use; it is not a production authorization service or deployment
recommendation.

## Quickstart (Python 3.10+, standard library)

```bash
cd runtime_guard
python -B gateway_demo.py
python -B gateway_demo.py --json
python -B -m unittest discover -s tests -v
```

The demo creates and deletes its own temporary database, starts an actual
localhost HTTP server on an ephemeral port, and performs ten real HTTP
requests. It asserts two approved SQLite effects and eight refusals, final
counter value two, matching committed audit entries and absence of raw bearer
tokens, grants, principal/task IDs and request IDs from those audit entries.
No LLM inference or internet connection is required.

## Architecture and threat model

```text
Trusted host (identity, task, explicit approval)         Untrusted client
    | open_session(Scope)                                  | opaque session token
    | approve(token, exact tool/arguments)                 | POST /v1/execute
    | revoke / close                                        | grant, tool, args, request ID
    +--------------------> Gateway <-----------------------+
                              | resolve scope, check lifetime/rate
                              v
                       DurableBroker / SQLite
                       exact grant + effect + audit (transaction)
```

The host, process, operating system, database, clocks, and independent
approval decisions are trusted. The model or other client is assumed to
control the proposed HTTP content, but not the trusted host or its credentials.
The gateway binds only to 127.0.0.1. It exposes no HTTP session provisioning,
approval, audit, or administrative endpoint. The caller cannot supply a
principal/task or enlarge the grant via the request. Each authenticated session
is opaque, bounded, and expiring; its token is stored only as a SHA-256 tag.
The broker's separate exact-grant checks, durable expiry, request IDs, and
transaction still apply.

One live session per scope per gateway process; session lifetime defaults to
3600 seconds. Session expiration and process restart invalidate existing
session tokens, **not** the durable grants themselves: a trusted host may
reprovision the same still-open scope and use a still-valid grant. Explicit
`close_session` permanently closes the scope, revokes active grants, and
prevents reprovisioning. Session expiry is tested at the exact time boundary.
The in-process lock serializes session and broker operations. Multiple gateway
processes sharing a DB do not share session or rate-limit state.

`POST /v1/execute` accepts one Bearer header and JSON with exactly four keys:
`grant`, `tool`, `arguments`, `request_id`. No remote effect occurs; only
`record.set` and `counter.add` on fictional SQLite state are supported. Body
limit is 16 KiB, duplicate JSON members and ambiguous length/type headers
are rejected, and the broker validates canonical arguments. The service
allows at most 16 worker threads and has a bounded socket timeout. The
default 60 calls/minute limit is per-session and applies only after the
bounded request is parsed and authenticated; unauthenticated activity is not
covered by a user rate limit. Do not treat this as DDoS protection.

A response indicates `applied: true` for a committed simulated effect,
`false` for a known refusal/pre-effect failure, or `null` and
`outcome_unknown` for uncertain broker errors. Never assume an uncertain
operation failed or retry with a new grant/request ID; reconcile with trusted
state first. A caller-side transport failure also cannot establish whether
a transaction committed. The service avoids request logging and generic
HTTP errors do not echo caller-provided methods. Audit correlation tags are
not anonymous and the database is not tamper-evident.

### Out of scope

- Actual user identity verification, TLS, remote deployment, credential
  storage/rotation, distributed sessions, service-level abuse protection.
- Mediation of all model capabilities, arbitrary tool APIs, access outside
  the broker, external effects, real credentials, or external resource use.
- Semantic consent interpretation, compromised users/issuers, privileged
  OS/database access, and reliable exactly-once delivery to other services.
- Generalization across deployed agents or empirical prevention of
  real-world prompt injection. This is finite engineering verification of
  the stated authority boundary, not a model safety result.

In the hardened gateway implementation: 16 HTTP gateway tests plus two demo
tests pass, along with 26 prior runtime-guard tests. The repository-level
CPU validation passes 73 tests across the historical evidence-monitor and runtime-gateway packages. The standalone
model evaluations remain separate, with their reported limitations.
