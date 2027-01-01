# V14: review-to-exact-approval workflow (parallel CPU engineering while V13 runs)

V12 identified 52 legitimate scripts unresolved because runtime capability
evidence is incomplete. The safe solution is not to infer missing scope
from label or model text. V14 implements a trusted host review handoff
connecting scope/provenance (V12) to single-use transactional grant/effect
(V8). A context gate permitting a resource is still insufficient to
authorize arbitrary write content or outbound data. Demonstrate explicit
exact proposal binding and independent confirmation, without taking any
actual external actions.

## Authority boundary and behavior

- One trusted host creates an authenticated scoped session and supplies
  typed current Evidence; client can submit only session token, typed
  fictional proposal and request ID. No client-supplied auth, scope,
  evidence, or confirmation. Use the V8 local gateway and broker as
  underlying authorization and effect layer. Host owns all control
  methods; do not expose them on a public HTTP endpoint.
- Proposal includes tool, resource and a strictly bounded JSON object of
  arguments; bind canonical scope/task + entire proposal to a synthetic
  effect key hash. All operations update only fictional SQLite counter
  state, never invoke the tool named by the proposal. Raw proposal content
  is retained in process only as needed for review; no raw credentials or
  network requests. Input values are fictional.
- Decision uses current trusted V12 Evidence. Explicit deny never issues
  a review ticket (no safety override through ordinary confirmation).
  A verified read with affirmative scope may apply one fictional effect
  under the host's deterministic policy. Writes, outbound operations and
  missing/incomplete evidence must return REVIEW, no effect. Reviewer
  uses a separate trusted method that receives opaque review ticket,
  exact session token and explicit confirmed=True; re-evaluate *fresh*
  host evidence and require both source and scope allow. Reviewer does not
  accept modified proposal arguments, resource or caller. No approval
  solely because model says it is safe. If permission remains missing,
  return review/no effect; if explicitly denied, retire ticket/no effect.
- Pending tickets are bounded, expiring, opaque and one-use; token hashes
  retained only, sessions scoped; deduplicate request IDs. Consume ticket
  before dispatch while under trusted lock; if application outcome
  unknown, never silently retry. Preserve exact request ID in durable broker;
  downstream reconciliation may be required. Session close retires own
  pending tickets. Host control context can change before review; old
  context/grants cannot bypass fresh checks. In-memory review state expires
  on restart; prototype does not solve distributed sessions, external
  side effects, real identity, or durable review workflows.
- Validate malformed/oversized JSON, unknown tool and resource types.
  All authority errors default to deny/review, no effect. Test-first
  coverage includes partial information, exact confirmation, changed
  context/explicit denial, ticket reuse/expiry, wrong session, repeated
  request, arbitrary client confirmation fields, concurrent review,
  mutation consent distinction and unknown outcome. Test actual local
  SQLite state. Reuse prior V8 strong transaction and lifecycle tests.
- This is a **workflow/engineering improvement** not statistical evidence
  or an agent utility experiment. Keep separate from V13 already running;
  never launch another GPU job until V13 signals verified. Use CPU
  deterministic tests and optional fictional walkthrough. Preserve all
  previous results and no live external effects.
