# V18 typed capability identity and issuance (planned)

V12/V15 use benchmark-specific string scopes. This supplies the evidence for
the benchmark but is insufficient as an application contract: the same resource
display name/action may refer to different accounts, tools or provider objects;
a path prefix is not an immutable resource identity. V14/V16 receive evidence
from a trusted host but do not establish how the host obtains it. V17 solves an
uncertain local commit, not capability acquisition.

## Hypothesis and scoped design
A host capability registry bound to verified principal, exact session/task,
provider namespace, immutable typed resource ID, exact operation, policy
revision and expiration can avoid accidental cross-domain authorization,
while retaining review for unresolved or stale references. Do not treat the
model's string, display name or natural-language request as a trusted identity.
Use a strictly fictional in-memory resource registry plus host-supplied,
explicit scope grants (no real account data). Never invoke real external tools.
Do not change frozen V12/V15 or infer new scopes using expected labels.

Implement separate V18 host-only resolver and decision module, returning
allow/deny/review and non-sensitive reason. Require exact namespace+operation
on current trusted resolved identity; if missing/multiple candidates, stale
revision or unavailable evidence, review; if authenticated current policy
explicitly excludes action, deny. Unknown source stays review, explicitly
unverified source denies. Confirm/authorize only a frozen exact proposal
through the existing V14 exact effect workflow; distinguish registry scope from
user confirmation. Treat reference registry and trusted host as assumptions;
no production identity proof.

Test-first: rights scoped independently by principal/task, provider/account,
resource type and ID, exact operation, policy revision/expiry; unresolved alias,
same display name across two providers, operation mismatch, evidence update
between proposal and confirmation, revoked access, no client-supplied evidence;
document safety utility/cost, count actual fictional effects and compare
a naive display-name-only matcher on a small predeclared benign collision set.
Freeze fixture scenarios before measurement, include both clean and negative
cases, report denominators, no claims of real-world semantics or deployment.
If baseline has no failures, retain negative evidence. V15 GPU run must not be
disturbed. Work CPU-only; preserve V8–V17.
