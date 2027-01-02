# V69 controlled registry mutation transfer

Reuses the ten independent V67 policy keys from three official sample
domains, with five new deterministic registry schedules (50 trajectories).
No actual model, new independent policy keys or provider actions. For
two-target cases the selector mappings swap; single-target registries
rename a selector; original intended resource stays known to a correct
fixture reviewer. ABA restores descriptor but increases generation.
Actual local policy tuples remain unchanged, official labels separate.

| Schedule | Stale refused | Old receipts after rotation | Eligible receipts after fresh correct review | Denied receipts | Actual Check matching | Explicit review actions |
|---|---:|---:|---:|---:|---:|---:|
| Stable | — | — | 6/6 (initial review) | 0/4 | 16/16 | 16 |
| Pending plan | 10/10 | 0 | 6/6 | 0/4 | 16/16 | 26 |
| Before runtime | 10/10 | 0 | 6/6 | 0/4 | 16/16 | 26 |
| Pending effect | 10/10 | 0 | 6/6 | 0/4 | 26/26 | 32 |
| ABA | 10/10 | 0 | 6/6 | 0/4 | 16/16 | 26 |

90/90 total actual source-label, target, principal and relation
checks, 40/40 stale attempts refused. Without fresh review all
six otherwise eligible receipts per changed schedule are lost:
conservative invalidation has real utility/review cost. Fresh review
restores full fixture utility, no extra denied effects. The pending
effect schedule includes one pre-rotation Check per case, no stale
commit. Review action counts include refused attempts; reviewer is
a correct synthetic fixture known-intent, not a human performance
measurement. These are sequential controlled schedules; V68 tests
the actual concurrent linearization. No remote-action transaction.

Local median rotation about 0.76 ms; fresh nomination 3.02 ms,
admission 4.94 ms, exact proposal 11.83 ms, confirmation 13.06 ms.
No universal latency/throughput claim. Numeric evidence and complete
source verifier included. Reconstruct rows.jsonl from 8 ordered
shards, SHA256 d763de0d3f6db85f1b72bb6963929b0e7b2c63e0f03afd28421b6bcb293dbce6, then run
transfer69.py --source <pinned OpenFGA checkout> --output <folder>
--verify. No actual provider effects.
