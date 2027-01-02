# V114: fail-closed behavior when independent authorities or delivery are unavailable

Use two actual local OpenFGA processes (native and conditional), existing V103
native broker, V108 conjunctive provider and V110 one-shot journal. Inject only
owned local fixture faults: conditional process exited before review;
conditional process suspended during provider Check then resumed;
native process exited after persisted wrapper; unreachable loopback dispatch
port after durable claim; wrong independent witness key before confirmation.
Require no fictional effect, distinguish denial vs unknown, no automatic
retry, and show recovered actual conditional policy after transient timeout
does not retroactively permit a previously attempted delivery. Preserve prior
lab results. Not a general network outage simulation or production SLA.
