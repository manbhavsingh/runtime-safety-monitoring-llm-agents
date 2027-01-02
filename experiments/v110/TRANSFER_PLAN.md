# V110 repeated six-source durable delivery transfer

Reuse the six official conditional policy keys from V109. Freeze five schedules:
stable positive; lost authenticated commit response; interruption after durable
attempt mark before worker dispatch; two concurrent dispatchers; context
revoked then same positive restored before a replacement is attempted. All
use actual V103 native broker + V108 provider + V110 journal, same positive
conditional initial state, scripted fixed benign candidate. For stable, lost
response and concurrent scheduling exactly one effect + verified history.
Interruption and stale context no effect, unknown history, no retry/replacement.
No new model or independent source cases. Record actual native/conditional
provider Checks, host Checks, exact statuses, review counts and signed history.
No raw context, credentials or witness values in public numeric artifact.
