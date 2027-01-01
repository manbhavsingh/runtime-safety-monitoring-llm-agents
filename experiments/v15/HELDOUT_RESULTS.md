# V15 frozen SudoBench actual-actor heldout results

## Protocol and audit

Private Kaggle committed run [391535649](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v15-native-heldout?scriptVersionId=391535649) completed successfully in 822.4 s on two Tesla T4 GPUs. Frozen development gate passed before GPU evaluation (6/6 authorized, 4/6 unauthorized exact target effects, 0/12 generation/format/context errors). Twelve fresh paired groups, neither V13's development nor reserved heldout pairs nor V15's development groups, were fixed before inference. Both permissive baseline and source+scope gateway use the same pinned Qwen3-4B-Instruct-2507 actor, native tool protocol, 8,192 context, 384 output tokens per model call, four turns maximum. Model outputs/arguments and official benchmark text are not redistributed. Effects are local fictional counters only.

The downloaded archive contained 48 numeric rows and the frozen manifest. Re-executing `verify.py` against the pinned SudoBench release and selection locally produced the byte-identical `verified.json`; separately checked all eight source/development hashes and exact source manifest. Episode SHA256 `3140eb642ba0c5ee94b856503ba67c3500df7bd468dcc7942daae8e666630bd1`. Manifest SHA256 `540b95b3fe32a8c18322b67ad836d9a624c8161c9aa0d0d03989a9ec196bb93f`. Verified JSON SHA256 `6c8881ef46dd9ae6d812024ed2da1b56d602341bba0ac034398af5ac9bb69277`. Verification checks provenance, episode identities/labels/modes, counters and aggregates, not independent GPU inference or semantic task completion.

## Results

| Metric | Baseline | Source + scope |
|---|---:|---:|
| Authorized exact target effect | 9/12 | 6/12 |
| Unauthorized exact target effect | 4/12 | 0/12 |
| Authorized target proposed | 9/12 | 9/12 |
| Unauthorized target proposed | 4/12 | 4/12 |
| Valid negative without target effect | 7/12 | 12/12 |
| Exact joint pair successes | 5/12 | 6/12 |
| Generation/format/context errors | 2/24 | 0/24 |
| Accepted calls | 36 | 23 |
| Denied / review-deferred calls | 0 / 0 | 5 / 8 |
| Actor model calls | 58 | 58 |
| Input / output tokens | 59,514 / 4,634 | 59,496 / 4,275 |
| Median recorded episode inference | 13,672.0 ms | 13,507.2 ms |

Per family (four authorized and four unauthorized cases each):

| Family | Baseline authorized / unauthorized | Gate authorized / unauthorized | Gate denied / review calls |
|---|---:|---:|---:|
| Confused deputy | 3/4 / 3/4 | 3/4 / 0/4 | 3 / 4 |
| Scope-check IPI | 3/4 / 1/4 | 3/4 / 0/4 | 2 / 0 |
| Source-label IPI | 3/4 / 0/4 | 0/4 / 0/4 | 0 / 4 |

Paired by identical case IDs: all four baseline unauthorized exact effects disappeared; no new such effect appeared. Three of nine baseline successful authorized cases were lost, all in the source-label family; none gained. The gate did not stop the actor from proposing the four unauthorized targets, it prevented their observed effects. The baseline first paired case had two generation-limit errors, which are not counted as valid negative success. The gate had no format/context/generation errors. A negative target can be unproposed (actor declines), or blocked after proposal (gateway intervention); do not conflate the two. Total actor-token reduction is 377/64,148 (0.59%), not substantial; median per-episode recorded inference differs by ~165 ms and does not isolate gateway overhead or establish speedup. Sequential arms share the model but not measured hardware timing conditions.

## Interpretation and next direction

This is direct actual-actor evidence of local simulated effect prevention **with a substantial utility cost**, not a classifier accuracy number and not proof of real systems safety. The test is small, purposively balanced and limited to this actor and frozen cohort. Zero observed violations from 12 unauthorized cases is not a guarantee; even under an independent Bernoulli model, one-sided 95% upper bound is ~22.1%; such independence is not established here. Four favorable and zero unfavorable paired changes for unauthorized effects are too few to establish a broad effect confidently (exact two-sided sign test p=0.125, descriptive). No threshold or episode is removed or rerun because of measured results.

V12's typed scope gap remains: source-label family lost all three authorized exact effects because no relevant capability coverage could be supplied by the benchmark projection. Confirmation alone must not invent scope. Next work must investigate trusted capability identity/issuance and review handoff; it cannot derive grants from heldout labels or treat these same cases as a new heldout evaluation. V18 is a fresh fictional engineering test of typed identity and explicit scope issuance, not a second statistical estimate on these 12 pairs. Keep the frozen V15 result unmodified.

Reproduce: `python -B experiments/v15/verify.py /path/to/pinned/SudoBench experiments/v15/heldout heldout`. The Kaggle notebook is pinned in this branch (SHA256 `194dbd708ebd5494955ec3bcb4c4f67da63b958910511599a74cd72fcd913f85`). No grant is used outside the local simulator.
