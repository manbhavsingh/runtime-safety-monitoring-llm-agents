# V42: pin actual policy authority, not a logical namespace alias

V38 binds task scope and mutation receipts to a logical namespace. However,
`RecoveryCoordinator` accepts a new store descriptor merely with the same
namespace; a configuration error on host reconstruction can select an
unrelated actual store or model with conflicting permissions. This is a
trusted-control-plane misconfiguration, not a model attack or a claim that
OpenFGA is broken. Hypothesis: an immutable durable binding to exact
OpenFGA store and authorization-model IDs, independently supplied at
bootstrap, can preserve correct authority across reconstruction.

Alternatives: trust configuration labels (status quo, weaker); pin a
backend identity at bootstrap (chosen); infer authority from task/actor
text (not a trustworthy source). V42 uses a dedicated sealed immutable
pin in the same SQLite DB and initializes it atomically with the policy
epoch. No migration of unpinned state and no rotation in place. Exact
actual IDs checked at every automatic observation, including before grant
issue and final effect via `_epoch`; positive observations need the new
authority argument. Recovery/mutation require same pinned store and model.
Coordinator copies the provided descriptor into a frozen local Store
binding and uses the official pinned local engine. Exact IDs are not
cryptographic proof of remote service integrity. Protected host, database
secret, local engine, and cooperative mutation assumptions remain.

Frozen CPU acceptance: use actual local OpenFGA with two independently
created fictional stores sharing one logical label, one allows and one
denies the same operation; explicitly show legacy namespace-only check
can return opposite outcome. New broker must refuse no-pin/preexisting
legacy DB, reject second store and same-store different model, refuse
legacy coordinator's positive grant evidence, accept exact restart, deny
previously issued grant after pin tamper, reject wrong-provider mutation,
and retain successful authorized read->independent-confirmed write on
exact authority. Test original input descriptor mutation cannot silently
redirect snapshot. No raw tuple payloads in result report; no real
effects, production security guarantee, benchmark generalization, or
policy identity proof for arbitrary remote services. Use actual localhost
read/Check/write/delete with pinned binary, synthetic counters only, and
separate proposal client for the live workflow. Full regression required.
