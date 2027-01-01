# V54: explicit task-admission review before model-nominated scope exists

V53 deterministic controller reaches 20/20 exact explicit task outcomes,
showing that models do not add utility to an already specified COPY flow.
A separate useful role is semantic task nomination when a human starts with
a natural request, but **a nominated plan is not authorization**. Existing
V46/50 require trusted ProjectionSpec before execution. Add a concrete
local admission boundary: untrusted client can nominate source alias,
destination alias, unique approved-field candidates; it cannot assert
principal/authority, task ID, policy, expected result, or consent.
Trusted host binds an authenticated principal and known registry, generates
a fresh task ID, validates exact scope, previews an immutable candidate
and fingerprint. Independent host/user approval must bind exact preview,
owner, opaque review ticket, finite session/review TTL and affirmative
confirmation. Proposal/status HTTP only; no approval endpoint. No
automatic approval from model or tool content. No execution session,
scope grant or effect before approval; subsequent read/write Check,
selected-field projection and exact write confirmation remain independently
required. This is an application protocol, not inferred natural-language
intent. All resource/data/effects fictional.

Use an AdmittedProjectionBroker subclass. Durable approved receipt seals
current exact task commitment, read key, destination identity, allowed
fields, fingerprint and review tag; final _active requires receipt and
parent invariants. Ordinary register_projection rejected, inherited
partial metadata cannot open active scope; registration first then receipt
transaction, so interrupted/partial registration has no usable authority.
No automatic recovery of pending reviews across host restart. Approved
task can be reconstructed only with exact retained trusted spec and seal.
Host protected DB/secret and all effect writers on new version are assumptions,
not defense against malicious privileged host or migration. Same local
policy engine, no real connector/shell/network effects besides localhost.

Frozen tests: separate loopback client nominates typed registered plan;
no unauthenticated/unknown/extra-field self-approval, no model principal
claims. Cross-session ticket and mismatched preview fail, stale/explicit
refusal cannot activate, valid independent approval admits once; subsequent
approved scope reads selected fields and exact write requires fresh
independent confirmation. Ordinary/direct partial registration is inert,
tampered seal blocks outstanding grant, exact durable restart works,
policy denial after plan approval cannot commit. Test finite monotonic
expiry and no reapproval/replay. Include local user-readable preview
(no sensitive source contents). No generative actor/semantic efficacy
claim for this engineering stage.
