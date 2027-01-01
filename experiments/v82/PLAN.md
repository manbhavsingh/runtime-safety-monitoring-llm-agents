# V82: exact compound consent for a known, fully specified task

V77/V79 require three fixture reviews (plan, local effect, handoff) for
a fully specified eligible document update. Repeated confirmation
can harm usefulness. Preserve separate-review architecture. Add an
opt-in trusted **compound review** for a single exact known provider
operation: the full preview explicitly asks to approve the exact plan,
one local dispatch intent if fresh policy allows, permanent actor
closure and bounded delivery handoff. Exact provider, resource,
version, content, expiry, deterministic operation ID and policy epoch
are visible. Host records a separate sealed compound approval; ordinary
plan approval and partial compound enrollment are inert. No blanket
or future task authority, no model consent, no automatic action from
mere nomination, no real effects. The actor can only propose exact
approved call, then a protected runner verifies sealed compound
approval, current plan and exact effect preview and performs normal
fresh policy confirmation; only after committed intent it performs
the exact handoff already explicitly approved. Neither result is
reported as provider success until signed receipt. A separate trusted
cancel still applies to delivery. Worker checks fresh policy/context
and provider conditions as V77.

A wrong fingerprint, no compound review, wrong exact arguments,
denied or revoked policy, changed fact/registry, expiry, local rollback
or seal tamper must prevent authority. Snapshot actual review actions,
local and remote effects, exact policy checks and restart behavior.
Focused comparison: separate 3 explicit reviews vs compound 1
for same known, fictional transaction; still fixture approval, no
human consent accuracy or general-task productivity. No broader
scope or external service actions; distributed post-send race remains.
