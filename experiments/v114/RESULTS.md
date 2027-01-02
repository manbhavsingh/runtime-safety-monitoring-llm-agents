# V114: failure containment across independent authorities and delivery

Five actual focused integration tests pass with two separately running owned
local OpenFGA processes and the V103/V108/V110 fictional workflow.

- Conditional process stopped before additional review: no wrapper, no effect.
- Conditional process suspended during actual provider Check: transport
  timeout produces unknown rather than permission, no effect. Resume restores
  a true actual conditional policy result, but the already attempted journal
  remains blocked against another send; read-only history remains unknown.
- Native engine stopped after durable wrapper: independent conditional engine
  still gives true, yet provider returns unknown and no effect.
- Unreachable reserved loopback port after durable attempt mark: unknown,
  no effect, no retry to healthy fictional provider.
- Wrong independent encrypted witness key: no wrapper and no effect.

All five fault cases leave revision 1. This validates a small controlled
availability/safety tradeoff, not production high availability or automatic
recovery. Unknown provider receipt is not proof of nonexecution in general.
No users, real provider credentials, external policy server or paid resource.
