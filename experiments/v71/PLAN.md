# V71: field provenance, explicit fact acquisition and selective context invalidation

A schema-valid model guess is not evidence of user intent. V65/V66
demonstrate the problem; V68/V69 fence mutable target registries but
not mutable facts used to construct a requested action. Build another
bounded architecture: the actor only nominates a known function.
Protected host contracts map each supplied top-level argument (value
may be a nested object) to a specific principal-scoped fact key and
trusted source type+source ID. Required schema fields must be mapped;
unmapped optional fields omitted, mapped missing/stale/unavailable
facts clarify without admitting. No model argument value, provenance,
resource identity or policy is accepted from the actor. The host
publishes explicit structured user entries or independently observed
fictional app state, not inferred from the model. Versioned sealed
facts contain canonical value digests, not raw values; raw protected
values are held by the host and must be supplied again after restart.
Correct host/source is assumed, not validated by language model.

Build full plan by deterministic reconstruction from exact current
fact values and the existing trusted resolver. Review includes actual
arguments plus field-level source kind/ID, version, digest and
registry generation. Explicit host approval binds all dependencies.
In same local SQLite file as final effect, durable per-fact version
heads/history and a sealed task-specific dependency vector are checked
at admission, grant issue and final effect. Update/revoke a dependent
fact invalidates old pending previews and active tasks even if value
returns to original (ABA). Update an unrelated fact or another
principal's fact does not invalidate. Registry and actual policy
fences remain independent. Partial task registration before context
binding is inert. Use new registry-binding seal domain so older V68
broker cannot load V71 active tasks. Deployment assumes protected
host, process/DB/secret and no whole-DB rollback or older incompatible
broker; no remote resource actions or distributed atomic guarantee.

Tests first: missing/mismatched source and cross-principal inputs
clarify rather than guess; untrusted actor cannot supply args, facts
or approvals; full preview provenance exact. Fresh effect requires
current authority and separate confirmation. Relevant fact updates
invalidate pending review/ticket, unrelated update allows useful
existing task. ABA/revocation/history tamper fail closed; actual
positive Check followed by concurrent relevant fact update cannot
commit outdated receipt. Actual local FGA and simulated receipts only.
No new independent natural-intent labels in engineering fixtures.
