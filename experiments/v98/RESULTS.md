# V98: trusted durable mutation operator

Seven focused actual-policy tests pass. Operator records exact
unconditional tuple mutation and expected actual Check outcomes in
signed local journal, obtains authenticated close receipt and fresh
current closed status before actual mutation, persists started marker
before request, checks exact tuple readback and actual expected
authorization decisions before open. Local shared journal flock prevents
concurrent operators using this journal. On lost close response no
mutation; exact retry recovers. On unknown mutation response no replay
or open; explicit trusted quiescence and exact readback needed. Failure
before delivery remains closed even with quiescence if state doesn't
match. Lost open acknowledgment recovered by exact retry + fresh
current status; conflicting or modified journal and wrong expected
Check leave provider closed. A coordinated delete then restore reopens
new activations, old escaped guard never acquires effect; new current
guard succeeds if actual policy permits.

This is cooperative single-provider / trusted single-journal control
plane only. No guarantees for out-of-band mutation, multiple mutually
uncoordinated admins, malicious authority/provider, or full journal
rollback. Exact readback assumes local fixture quiescence; does not
establish universal distributed linearizability.
