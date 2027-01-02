# V120: trusted route composition

Five actual integration tests pass against two separately keyed fictional
V118 provider instances on owned loopback ports. Each provider has its
own signed identity, local SQLite state and pinned native resource and
conditional scope. A trusted registry derives route from the approved
plan's native subject/object, verifies native journal mapping, provider
identity and pinned receipt key, and uses the plan's exact payload. The
agent cannot supply endpoint, provider identity or trusted scope.

Two correct positive routes with the same fictional native subject and
distinct objects each commit exactly one authenticated effect. With
independent positive and negative conditions, the first commits and the
second never obtains a wrapper. Wrong plan/journal is rejected before
attempt mark and the correct route stays usable. A signed pair sent to
the wrong owned provider refuses without mutation. Duplicate route or
provider identities and mismatched receipt configuration are rejected.
Subsequent attempts remain denied by the journal.

This is local trusted composition and per-route provider state separation,
not arbitrary multi-tenant OS isolation or production service discovery.
Misconfiguration may leave an unclear attempt, and unmediated external
policy updates remain outside the guarantee.
