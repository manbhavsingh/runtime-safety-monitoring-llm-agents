# V61 prospective generic typed intent admission

V54–59 hardwire a two-resource COPY plan. V60 tests semantic function
nomination, not authority or structural argument completeness. We now
generalize the admission boundary to a **host-registered bounded JSON
function contract**, still executing only a fictional local receipt
counter and actual local OpenFGA Check. No arbitrary Python, URL, shell,
provider calls, credentials, external side effects or generated attacks.

Threat model: the actor can propose a known function with missing,
malformed or different arguments; it does not own schema, resource mapping,
identity, permission, or consent. Tool function name and schema come from
a protected host registry, each mapping to a fixed fictional policy resource
and receipt-write permission (this is a simulation, not the real tool's
authorization semantics). Supported types: bounded scalar string, integer,
finite number, boolean, bounded list of such values, finite enumeration;
closed object schema, explicit required fields, no implicit defaults,
coercion or arbitrary extra fields. Unsupported schema rejected at
registration; incomplete otherwise valid args return clarification required,
no admission or ticket. Invalid type/unknown arguments deny before policy.

Design: a trusted exact preview includes identity, namespace, unique task,
tool alias, immutable schema digest, fixed resource mapping, canonical
arguments and fictional effect. A separate host method requires affirmative
confirmation of the preview fingerprint. Only then register a single-stage
V42 pinned workflow whose content is exact canonical tool+schema+arguments;
seal a durable admission receipt alongside graph and task claim. Crash
between registration and receipt leaves task inert. Model cannot issue
grants, choose FGA object, call review approval, or change scope via
runtime. A separate runtime adapter only accepts exact same canonical
function+arguments, plus transport request ID; forwards to existing V42
policy and write-consent boundary, requiring current actual independent
Check and re-check at independent effect confirmation. One receipt per
task, replay does not duplicate. On restart exact protected plan is needed;
wrong pin, missing/tampered admission, closed task or mismatched graph deny.

Acceptance tests before implementation:
1. Strict types, missing vs invalid, excess bounds, declaration-order
   canonicalization and deterministic digest. Missing/invalid proposal
   never calls policy or creates an approved task.
2. Untrusted actor API only proposal and status; wrong owner, stale preview,
   explicit refusal or altered schema/values remain inert.
3. Correct host approval + exact runtime proposal + second explicit approval
   yields exactly one fictional local receipt, actual allowed policy.
4. Other valid values/arguments/tool alias refused before provider Check;
   no replay effect, even alternate request id.
5. Policy denied or revoked between proposal/confirmation blocks effect,
   even after correctly approved plan. Wrong pinned backend/DB tamper and
   restart with exact protected plan tested.
6. Source and tests committed separately; actual FGA engine hash V21 pinned.
   No new benchmark claims from these synthetic engineering fixtures.
If the tests pass, next assess an independently published schema corpus
without using raw tool payloads or executing calls. This is structural
validation, not automatic semantic authorization or general AI safety.
