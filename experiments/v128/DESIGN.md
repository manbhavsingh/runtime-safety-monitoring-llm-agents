# V128: an application-owned retail authorization boundary

## Evidence and design decisions
- Yao et al., τ-bench (ICLR 2025), [paper](https://proceedings.iclr.cc/paper_files/paper/2025/hash/1b126cc38b8638e07bef37e7b2bb72bf-Abstract-Conference.html):
  evaluate actual final application state, not assistant claims. Their retail
  policy distinguishes customer identification, scoped access, confirmation and allowed state.
- τ²-bench (2025), [paper](https://arxiv.org/abs/2506.07982):
  the user can act separately in shared state; approval and revocation belong
  to the authenticated application, not the model. Use its current pinned
  official retail source, with explicit train/test selection and limited operation coverage.
- AgentDojo (NeurIPS 2024), [paper](https://papers.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract-Datasets_and_Benchmarks_Track.html):
  distinguish task utility and security outcome. Use only benign workflows and
  local controlled condition variations; do not import attack strings.
- ToolSandbox (Findings of NAACL 2025), [paper](https://aclanthology.org/2025.findings-naacl.65/):
  require intermediate state milestones, not just terminal replies.
- [RFC 9396](https://datatracker.ietf.org/doc/html/rfc9396) motivates exact
  action/resource/parameters for approval; this local application is not OAuth
  compliant. [AgentCap](https://arxiv.org/abs/2611.00729) and
  [Before the Tool Call](https://arxiv.org/abs/2603.20953) are related
  preprints, not established proof or novelty claims.

Three possible paths: (1) another classifier evaluated on public tasks,
which cannot establish enforcement; (2) direct live ecommerce account
integration, which introduces unsafe side effects and requires external access;
(3) an actual isolated service populated with the official generated benchmark
records, exposing a separate authenticated customer control plane and agent
data plane and committing scoped mutations transactionally. Choose 3, preserving
V3–V127. This is an application-domain implementation rather than the prior
fictional generic document provider; no external commerce, payments, real
customer data or production endpoint.

## V128 scope
Use source commit 9826b62bc1ef4d00e70339c0d84a083d7e35ec79 from
https://github.com/sierra-research/tau2-bench, synthetic retail data, official
tasks, split and policy. SHA-256 pins in source_pins.json. Two supported writes:
modify customer default address and modify a pending order shipping address.
Read minimum necessary own profile/order state. Reject other tools. Use a local
SQLite app with per-customer randomly generated fixture login credentials, hashed
separate user and agent session credentials. The benchmark's identity lookup
does not prove real authentication; resolve it only in the trusted fixture
driver, with no model access to fixture login credentials.

Model or agent may only read, nominate or execute an opaque proposal. User-only
control plane reviews exact canonical preview (principal, args, state version,
expiry), separately approves/declines/revokes. Provider transaction checks
identity, exact approved proposal, one-use status, expiry, scope, current
ownership and pending state, version and updates the actual address row plus
durable audit journal atomically. Store resource state and authorization in the
same SQLite database to close the previously observed local revocation gap
inside this boundary; no claim about distributed external policies. Persist
session and proposal digests across restart. Fail closed on invalid input,
missing authorization, cross-customer scope and unapproved sessions.

## Evaluation (predefined)
Frozen source selection: every task whose reference includes the supported
address writes (24 tasks, 35 address actions from the source metadata).
Primary projection only when upstream reference identity lookup (email or
name + ZIP) uniquely resolves before writes to the matching customer; do not
infer identity from mutation target in missing-identity references. Project all
supported writes in order; no payment or other unsupported tool effect.
Report train/test separately and missing-identity/unsupported tasks.
Compare final affected provider addresses against independently applied
reference writes; compare complete minimized unrelated resource state.
Use reference actions as an oracle, not live agent benchmark score or human
consent. Additional deterministic boundary cases: no consent, wrong identity,
actor attempting approval, wrong fingerprint, changed target/arguments,
expired/revoked/stale proposal, nonpending state, concurrency and restart.
Use local HTTP entrypoint integration, no external API. Preserve failure
outcomes; do not tune on held-out tasks. Subsequent phase: fresh native model
calls through this interface, dynamic human consent interaction, deployment
hardening and held-out benchmark expansion.
