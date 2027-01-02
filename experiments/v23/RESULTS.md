# V23 mediated policy mutation fence

Fresh V22 Check is still not atomic with an independently writable policy service. V23 tests a narrower single-host guarantee: all policy mutations and fictional effect execution are mediated by one trusted coordinator around the same local OpenFGA policy store. A shared reentrant lock spans V22 fresh policy Check, exact consent validation and durable SQLite effect. Trusted local tuple write/delete uses the same lock and advances a monotonic observed epoch on a verified successful response. An ambiguous policy mutation response makes the authority unavailable; no new permission or automatic mutation retry. Client receives only the existing V22 bound proposal/status API; no policy administrator endpoint is added.

## Actual verified behavior

- Actual pinned local OpenFGA process: one thread pauses in fictional SQLite execution after the policy Check while the coordinator fence is held. Another thread starts a mediated tuple deletion. It cannot complete until the effect commit releases the fence. After release observed exact order `effect_commit → policy_revoke`, fictional effect counter 1, epoch 1. A subsequent proposal is denied; counter remains 1. This tests synchronization with thread events and exact outcome ordering, not a wall-clock race heuristic.
- Reverse ordering: mediated revocation before pending confirmation results denied/no effect (unit fixture; actual local engine reverse case also independently verified by V22).
- Ambiguous local mutation response: no epoch increment, future Check returns unavailable, further write not retried, pending confirmation has no effect. Coordinator checks correct trusted namespace and all contexts must use the same coordinator.

Four V23 tests passed including actual OpenFGA concurrent mediation; consolidated regression **198 passing tests** with optional pinned source and binaries. Reproduce: `cd experiments/v23 && V21_OPENFGA=/path/to/pinned/openfga python -B -m unittest test_fence -v`.

## Boundary and limits

This is a single-process serialization guarantee relative to **mediated** trusted policy writes, not global atomicity across independently writable stores or live agents. Action-first may legitimately commit before revocation; no assertion of cancellation or retroactive denial. Epoch is observed mutation order, not a remote authorization token or grant by itself. Unmediated external mutations, multi-host partitions, process failure, database replay, actual identity and service action semantics remain outside the prototype. All effects are local fictional counters. Previous actor and independent policy evaluations are unchanged.
