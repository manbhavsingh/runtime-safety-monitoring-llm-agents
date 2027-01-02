# V133 — authenticated staging results (2027-01-02)

## Measured result

A locally launched Keycloak 26.8.4 server issued actual OAuth access tokens to synthetic users using S256 PKCE authorization code flow. All identity and retail API requests in the acceptance suite used TLS with certificate verification. Three initial login flows were completed (Alice, Bob, wrong client), plus fresh logins for logout and restart tests. The separately running retail provider independently authenticated tokens and enforced scoped actor delegation and exact user review.

| Check | Initial iteration | Final iteration |
|---|---:|---:|
| Recorded acceptance outcomes matching expectations | 38/38 | 40/40 |
| Authorized state changes | 2/2 | 2/2 |
| Concurrent attempts for one approved operation | 1 commit, 5 denied | 1 commit, 5 denied |
| Unauthorized state changes | 0 observed | 0 observed |
| Durable signed receipts, independently verified | 2/2 | 2/2 |
| Final full synthetic order-state projection | match | match |
| Old delegation after provider restart | denied | denied |
| Same access token's attempt to redelegate after restart | not tested | denied |

These are acceptance outcomes in **one small synthetic application**, not independent benchmark prompts or a general safety accuracy estimate. The final 40 checks include 24 explicitly recorded denial outcomes, plus a concurrent group of five denials. Several rows concern the same proposal rather than independent cases. No inference or live LLM was used in V133, and the test harness simulated explicit customer decisions using authentic synthetic identity tokens, not real users. V132 remains the separate live model form experiment.

**Final state:** order-a revision 3 (address changed and changed back), order-b revision 1 (unchanged). Two commit events and two stored signed receipts. Incorrect client, wrong customer, agent-as-approver, malformed fingerprint, altered arguments, stale revision, declined/revoked action, local logout, IdP logout, ID token misuse, replay, old delegation after restart and IdP outage were all refused in the measured paths. The initial iteration mislabeled a human attempt to propose as an execution-route test; the final iteration explicitly tested both routes, and added durable current-token binding to refuse redelegation after restart.

## Reproducibility and evidence

- [Setup and threat boundaries](README.md)
- [Final results and receipts](artifacts/results.json), SHA256 `5dc4c70a2fb98a8d2012c931bb0f9b143caeacab238bc0ddd6d8fb7b0fbf1a9d`.
- [Initial iteration](artifacts/first_run.json), SHA256 `aa3b6f9653a785e4beb32b13a264aff3ee0f4ef2b9293dface0a4386b5799daa`; no claim that it is the final implementation's exact run.
- `PYTHONPATH=../v128 python verify_artifacts.py artifacts/results.json` independently validated 40 matched recorded outcomes, both Ed25519 signatures and final order state.
- Existing V128 suite: 14 tests passed unchanged.
- Keycloak release verified against published SHA256. Initial Keycloak boot errors were resolved by adding the documented H2 JDBC NON_KEYWORDS=VALUE parameter for custom URL and using the exact realm import filename.

## Limitations and next milestone

The provider and IdP are separate processes on one OS account; they are not an independently hardened host boundary. Keycloak is in development mode with a localhost HTTP listener in addition to its tested HTTPS endpoint. Local TLS uses an ephemeral explicitly trusted certificate. Signing keys are ephemeral; use proper durable KMS before deployment. The bounded in-memory session map does not implement production rate limiting or automatic cleanup; the service fails closed at a small capacity. Access-token introspection and provider DB commit are not one distributed transaction; an external logout after the last identity check but before commit remains a possible race. Local revocation and state/version checks are atomic in the provider transaction. No real customer data, external commerce system, human-user study, or production rollout was used.

Next: connect the actual native-model agent nomination flow through this provider without exposing human identity tokens to the model, add a secure user-facing approval interface, and expand independent multi-resource staging workflows. Test model utility and safety separately from authenticated enforcement.
