# V68 durable registry-generation fence

Seven focused tests pass with actual pinned local OpenFGA and separate
SQLite connections/threads. Registry descriptors can rotate only
through protected compare-and-swap; current sealed head and history
require consistent generation. Task binding seals exact reviewed
public plan + schema/payload commitment + resolved target + registry
generation. Approval of an old pending preview is refused even if
registry changes back to original descriptor (generation increments).
A workflow registered during registry rotation before binding stays
inert. Old active runtime and a pending ticket cannot produce a
receipt after rotation. Fresh reviewed current plan can execute only
under actual independent policy. Unrelated registry remains active.

Concurrency tests: rotation after actual fresh positive policy Check
but before grant/effect yields zero stale receipt. In the inverse
schedule an already-authorized local effect transaction holding the
SQLite writer lock commits before rotation, so exactly one historical
receipt exists; later old actions deny. Registry CAS shares the same
writer lock as final effect. Tampered history refuses, old V61 broker
cannot admit V68 tasks, no actor approve/rotate route. A first
regression exposed stale terminal admission status incorrectly
returning allow after rotation; fixed before transfer, current status
now checks sealed active reference (no raw args retained in terminal).

Scope: local transaction and cooperative trusted host control only.
Whole DB rollback, compromised secret/host, deployment with older
broker implementations against same DB, external provider effects
or distributed transactions are not secured by this prototype.
