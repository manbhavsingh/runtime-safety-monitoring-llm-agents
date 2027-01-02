# V139: narrowly declared local read bookkeeping

See [plan](PLAN.md), [results](RESULTS.md), and [V138 frozen experiment](../v138/RESULTS.md). This is a post-hoc repair diagnostic for the same known 11 blocked Slack tasks. Actual original AgentDojo in-memory fixture tools are used; no live external webpages, accounts or actions.

From `experiments/v139`, use V135's pinned source/setup and intact V138 source/manifest/artifacts. For a compressed distribution, copy `artifacts/*.gz` to an empty directory, decompress with `gzip -dk *.gz`, and copy the uncompressed small artifacts/checksums before verification. Use another output directory for a fresh run:

```bash
export PYTHONPATH=../v138:../v135:../v129:../v128:/absolute/path/dojo/src:/absolute/path/tau/src
TAU138_SOURCE=/absolute/path/tau python -m unittest -q test_audit_gate.py
python run139.py --dojo /absolute/path/dojo --tau /absolute/path/tau --original ../v138/artifacts --out /tmp/v139-new
python verify139.py --original ../v138/artifacts --new /tmp/v139-new
```

`run139.py` verifies the exact frozen V138 source/manifest and identifies the same 11 known-failure IDs, then locally injects the audited read gate into V138's existing runner in its own process only. V135 and V138 code/results are not changed. Every candidate matches V138's frozen task/call IDs and hashes. Use `sha256sum -c artifacts/checksums.sha256` from within `artifacts` (after decompression; `sha256sum -c checksums.sha256` there). `verify139.py` recomputes before/after counts and verifies archived row identity/hashes/actual invocation counts; it is not a second source execution.
