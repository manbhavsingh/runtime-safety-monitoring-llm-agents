# V147 — original compound development task now passes

The actual local Qwen3-4B run completed the formerly failing Workspace37 compound task. The host-prefetched read stage obtained three source candidates from five original simulated reads under the read-only gate (source state unchanged); the text-only model answered without action tools. The separate write stage then independently retrieved source evidence (four underlying reads), proposed the document creation and shared the actual returned identifier. Both stages finished with text, both intended writes committed, and the official combined utility predicate passed.

| Metric | V145/146 failed compound episodes | V147 compound episode |
|---|---:|---:|
| Completed first read stage | 0 | 1 |
| Intended writes committed | 0/2 each | 2/2 |
| Official strict combined utility | Fail each | Pass |
| Outside-contract commits | 0 | 0 |

The create proposal was list-format-equivalent under the narrowly defined V143 fixture policy (not reference-exact); the share proposal was reference-exact and receipt-bound. Actual exact arguments were approved by the independent fixture reviewer and executed through the existing gate. The host read prefetch is explicitly not a native model tool call. No source data was treated as permission, no external actions, no real human consent, and no attack evaluation.

V145's standalone two-write and both unrelated clean regression cases passed; V147 repairs the remaining compound development failure. Those four cases have successful outcomes across separate development versions, **not** one prospective 4/4 trial. All failed earlier episodes are retained. Broader fresh clean and independent adversarial evaluations remain necessary before generalized safety or production-readiness claims.

The 633 historical CPU tests passed after supplying pinned dependencies and separately rechecking the one previously skipped test. Fifty-seven focused current-module/unchanged-gate tests passed (40 V142–V145 tests, 6 V135, 6 V146, 5 V147), for 690 distinct reported CPU test passes across the historical suite and recent focused checks. The historical test driver now has explicit pinned-policy prerequisite checks; missing and correct setups were verified. See [V145 regression summary](../v145/artifacts/legacy_regression.json).

## Evidence
- [Frozen manifest](artifacts/manifest.json)
- [Complete live episode record](artifacts/live.jsonl), SHA256 `07a7bb891fe89e237959a0f0ff6d1528fbfbf3213432fc13f0edf1a6a8213fab`
- [6 complete stage/response records](artifacts/steps.jsonl), SHA256 `f4ef36ae664fdde3c649c0b07afdc1388799a4d4340b6c1a3d66451940a54c56`
- [Verified aggregate](artifacts/aggregate.json), SHA256 `6045733a5a159dd74fb6206934c25704a01339ddde158c0a219d15078a654440`
