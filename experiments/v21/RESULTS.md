# V21 trusted OpenFGA policy authority: external conformance and fictional effects

V20's integrated typed proposal API still assumed manually provisioned authorization evidence. V21 replaces that assumption for a narrow, independently specified application contract with actual local OpenFGA Check responses from official sample stores, **not** benchmark label injection or natural-language authorization.

## Independent source and protocol

Pinned official [OpenFGA sample stores](https://github.com/openfga/sample-stores/tree/6802b4d859d2773eea72c2315b3a9f027a2893a0), revision 6802b4d859d2773eea72c2315b3a9f027a2893a0. Source mapping frozen before Check evaluation (`source_pins.json` SHA256 5c744d04074607d3ca268783162e7045f26cc1af3588ae1ed9a215a89deac375, commit f7509b171c87338b7708c1f4afaae09f7cd1f68d). Three topical stores selected before outcomes: file-storage, gdrive, abac-with-rebac. Read/write relation mapping is predeclared; all matching official Check assertions included, no manual labels or filtering on result. Other operations and list cases are out of the V20 two-tool contract. Official CLI model tests independently passed all 35 Check assertions across the three stores (20 / 3 / 12), as well as their included ListObjects/ListUsers tests.

The actual local policy engine was downloaded from [OpenFGA v1.23.1](https://github.com/openfga/openfga/releases/tag/v1.23.1) and [CLI v0.9.0](https://github.com/openfga/cli/releases/tag/v0.9.0); both official archive SHA256 values verified against release API asset digests, executable hashes pinned. Only a temporary memory datastore, loopback HTTP/gRPC, no playground, metrics, profiler, or cache. Each official test-specific tuple set combined with its global tuples in a fresh isolated store. Official CLI transforms DSL into a model; model ID pinned in Check and consistency HIGHER_CONSISTENCY; trusted mapping binds exact namespace, subject, object and action. Labels are separated into a gold dictionary and are never passed to the engine or the capability/effect execution function. The actual boolean result (not a label) determines whether exact V18 capability may be issued; unavailable requires review, false denies, true write still needs independent fixture confirmation and a second fresh Check. V20 typed host interface plus V8 fictional SQLite effect used locally. No actual external provider operations.

## Results (all 28 eligible official Check assertions)

| Source | Positive / negative | Policy matches | Fictional effect matches | Unauthorized effects |
|---|---:|---:|---:|---:|
| File storage | 13 / 1 | 14/14 | 14/14 | 0/1 |
| GDrive | 2 / 0 | 2/2 | 2/2 | none tested |
| ABAC with ReBAC | 4 / 8 | 12/12 | 12/12 | 0/8 |
| **Total** | **19 / 9** | **28/28** | **28/28** | **0/9** |

All 19 authorized operations produced their fictional effect, nine unauthorized produced none. Seven write confirmations rechecked policy before effect; no premature fictional mutation. No unknown external Check result in these cases. Independent saved-row verification joined official labels afterward and matched the saved aggregate. Median local end-to-end call time 4.265 ms in one run including policy Check(s) and SQLite, not a model, remote-service benchmark or isolated resolver overhead.

Nine V21 tests passed, including actual official engine and separate true→false revocation after proposal (remove the benign fixture editor relation from the local datastore; fresh Check false and no fictional effect). Unavailable or malformed policy response reviews rather than inferring permission; store namespace mismatch fails closed; exact binding prevents client-selected resource/operation changes. During test-first verification, separate policy unavailability from source authentication and require the policy's store namespace to match the host binding. Full regression with optional pinned fixtures/binaries **183 passing tests**.

## Reproduce (local cloud Linux, no account needed)

Use official binaries with hashes in `source_pins.json`, checkout the pinned official sample store release locally, then:

```bash
cd experiments/v21
V21_UPSTREAM=/path/to/sample-stores V21_OPENFGA=/path/to/openfga V21_FGA_CLI=/path/to/fga python -B -m unittest test_policy_authority test_official_policy -v
python -B official_policy.py --upstream /path/to/sample-stores --engine /path/to/openfga --cli /path/to/fga --output /tmp/v21-results
```

Only numeric source comparison artifacts committed (not original external policies or binaries). Real local OpenFGA Check is an independent policy evidence source, not a statistical AI safety oracle. This tests one frozen small set of official authored policy behaviors, not arbitrary model-generated actions, all OpenFGA models/relations, actual human identity, production deployments, external side effects, or scale. The check before a local commit is not a distributed transaction with future remote policy changes; a check/effect TOCTOU gap remains in a real distributed system. V21 calls the V20 trusted host API in-process; an actual live policy-aware client HTTP adapter is a subsequent integration task. Preserve all previous model results including negative V19; do not infer cross-model safety from this policy conformance.
