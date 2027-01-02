# V123: explicit signed absence vs no trusted observation

A conditional source can already contain needed parameters in its declared
policy tuples. The earlier nonempty-runtime-context prototype conservatively
requires a trusted runtime observation, so does not serve these no-runtime-field
positive cases. V123 adds an opt-in mode in the mapped fictional provider:
trusted publisher explicitly declares runtime fields absent, version and
commitment are encrypted/signed independently, and the mode-specific host and
provider Check omit the runtime context field (no fabricated parameter).
Unknown or no trusted publication remains nonauthorizing. The exact mode,
scope, native mapping, epoch and ticket are signed; the durable one-shot
journal refuses replacement/replay.

Five focused tests pass (four frozen original plus one separate independent
provider unknown diagnostic). The sole declared-no-fields fixture succeeds,
without publication no preview; unrecognized declaration denied, stale
republished mode refuses old wrapper, legacy context-mode wrapper denied.
A structurally signed diagnostic wrapper cannot bypass actual provider
unknown Check even when both native permissions allow.

| Actual source no-context Check | Trusted explicit absence published | No trusted publication |
|---|---:|---:|
| True (9 official no-context assertions) | 9/9 authenticated fictional effects | 0/9 effects |
| Unknown (6 reused V80 explicit-context keys) | 0/6 effects | 0/6 effects |

All 30 rows verify; 9 exact historical receipts, 18 native provider Checks,
9 conditional provider Checks (partial count). The nine official source
assertions use declared test-specific tuples; they were not selected for
V113 explicit-runtime-context transfer. This preserves useful work when
no parameters are explicitly and authentically declared, without equating
missing evidence with successful policy evaluation. The existing explicit
runtime-context provider remains a distinct configured mode. No actual
financial transaction, live provider, model inference or human evaluation.
