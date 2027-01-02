# V84: unified authenticated observation and closed-actor delivery

Eight controlled integrated scenarios, one focused test, actual pinned
local OpenFGA and separate provider with signed read and CAS.
Record the verified provider witness in both plan/effect and handoff
previews. Read permission permits exact signed revision; read denial
prevents provider contact, cross-target witness cannot admit plan.
The actor closes permanently and a separate protected worker restarts.
The worker now freshly checks **both source read and target write**
permission before dispatch. An actual read permission revoke after
handoff blocks delivery despite valid previously signed observation.
Expiry, cancellation and independent provider version conflict also
block. Two eligible candidate mutations (explicit handoff and lost
response) with read-only historical receipt recovery for the latter.
All other candidate effects zero, including the independent competing
provider update which is not counted as a candidate effect.
No raw fixture payload in broker DB. Same exact witness, current
fact/registry/epoch and provider conditions required. No distributed
atomic revocation guarantee after send or actual external services.
