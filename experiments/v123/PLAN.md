# V123: distinguish explicit trusted absence of runtime fields from missing observation

Some official OpenFGA condition-data-types assertions evaluate true with no
runtime context because the conditional tuple already supplies required
parameters. The previous conservative conditional prototype requires a
nonempty context publication and cannot serve these exact no-runtime-field
cases. A missing trusted observation must still fail closed.

New opt-in pinned provider mode for a signed explicit declaration
"runtime fields deliberately absent", not a fabricated context parameter.
A separate exact conditional wrapper domain binds mode, epoch, source
commitment, native mapping and task. Encrypt and verify the declaration
as before, but call actual OpenFGA with NO runtime context (omit context
field) at both host and provider; never send the declaration as a policy
parameter. Unknown remains unknown. Provider rejects legacy mode guard,
non-declaration publications and stale versions. The durable one-shot
journal remains exact and mode-specific. This is a dedicated configured
mode, not automatic inference of absent context.

Freeze all nine official condition-data-types no-runtime-context positive
assertions (test-specific conditional tuples preserved) and the six V80
explicit-context keys whose actual no-context Check is unknown. Two arms
for each: trusted explicit absence published and no trusted publication
(30 runs). Native task is a fixed fictional authorized document update.
Expected 9/9 positive authorized effects with explicit declaration; zero
with missing observation; 0/6 unknown source assertions in either arm.
Report actual source labels and no-context actual result, no invented
negative labels; all fixture-only. Additional focused tests: legacy guard
refused, wrong declaration, stale restored explicit absence. No real
external API, no actual model inference or general human intent claim.
