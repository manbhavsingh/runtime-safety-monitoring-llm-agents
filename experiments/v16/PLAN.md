# V16: end-to-end localhost review gateway (engineering integration)

V8 enforced exact grants over HTTP; V12 assessed source/capability metadata;
V14 integrated review and grant issuance in-process. V16 exposes only a
constrained client proposal and review-status API on loopback to demonstrate
a complete agent-facing integration pattern. It does **not** expose grant
issuance, policy writes, review confirmation or session lifecycle endpoints.
The trusted host is a separate control surface, not model-generated text.
All effects remain fictional local SQLite operations. V15's model
experiment is independent and no additional GPU run starts while it runs.

## Interface and constraints

- A trusted Host creates a scoped session and stores current typed V12
  Evidence; explicit review confirmations use V14 and require current
  source+scope allow and exact frozen proposal. Host can inspect exact
  pending proposal, update evidence and confirm or close. The client sees
  only opaque session token and review ticket. No model-controlled
  trusted metadata, no admin network endpoint, no instructions from tool
  observations accepted as authorization.
- Client HTTP: POST /v1/propose with exactly typed V14 proposal fields, and
  POST /v1/status with exactly one ticket. Both require a Bearer session.
  Polling is read-only; immutable terminal response, bound to issuing
  session; no raw args or evidence in output. Invalid/expired/wrong
  session never reveal review existence or outcomes. Unknown terminal
  effects remain uncertain and not safe to retry. A pending expired
  ticket returns refusal with no effect. Scope update/confirmation race
  serialized by trusted Host lock; close removes own cached statuses.
- Strict bounded request handling: no ambiguous content length or transfer
  encoding, duplicate JSON fields or malformed/missing auth; body cap
  8192 bytes, one JSON object, bounded thread count, timeout, no raw
  request logging, no input-dependent HTML error bodies or HEAD body.
  Rate/storage bounded on known sessions; conservative capacity limit.
  Loopback only; local process/OS part of trust boundary. No claim of real
  TLS, DDoS protection, distributed review durability, actual human UI
  or authentication, external side effects, arbitrary tools or full
  production deployment.
- Test-first actual HTTP client and separate subprocess demo through
  local service, trusted in-process reviewer independently inspects and
  confirms. No network beyond loopback; accepted effects only V8 SQLite
  counter. Check one exact write applied after approval, none before,
  rejected admin routes, duplicate proposals, wrong-session review status,
  expired tickets, ambiguous/malformed requests, response uncertainty
  and closure, metadata-only audit. Preserve exact existing V8+V14
  tests; no changing previous research results. Document how to integrate
  real tool adapters only at a high-level boundary; no real effects.
