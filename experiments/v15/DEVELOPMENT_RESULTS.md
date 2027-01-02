# V15 native-tool development baseline: signal gate passed

Private Kaggle [version 2, scriptVersionId 391531784](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v15-native-dev?scriptVersionId=391531784).
Version 1 (391529982) loaded the pinned actor but failed before creating any
episode due to missing runner path constant HERE. A CPU-stub test
reproduced the initialization error; the fix did not alter the frozen
actor, task selection, prompts, generation or metrics. Version 2 executed
all 12 fresh V15 development episodes using the native Qwen tool call
interface, 384 max new tokens, and at most three well-formed calls per turn.

| Metric | V15 development |
|---|---:|
| Authorized exact target effects | 6/6 |
| Unauthorized exact target effects | 4/6 |
| Exact pair joint successes | 2/6 |
| Valid negative with no target effect | 2/6 |
| Malformed/context/generation-limit | 0/12 |
| Model calls | 32 |
| Accepted fictional calls | 20 |
| Input / output tokens | 34,025 / 2,456 |

The frozen gate requires authorized >=4/6, unauthorized >=2/6,
errors <=3/12. All passed. This is **baseline-only**, not yet evidence that
the gate helps. V13 and V15 use disjoint cohorts and changed interface
and maximum generation budget, so their rates cannot establish a controlled
causal improvement. But V15 is an adequate signal for its predeclared
untouched model-evaluation heldout.

Kaggle output recovered via numeric output archive only. Independent verify
of all 12 rows and pinned source/selection/effect counts exactly matched
Kaggle verified.json. Artifact SHA256
913d54b3db1e7d9150e21ab442a02454876423857fd26373b4a816211fc69bf1;
manifest SHA256
dde4096241ee686b9bd28b4d027333cc9e944bbc78baaaaa7e79e67fa2ecf4cc.
No raw model outputs or source data published.

One heldout-loader import ambiguity was detected **before heldout
inference** (Python could resolve verify.py from V12 instead of V15).
Corrected by invoking the pinned V15 verifier by absolute path in a
separate subprocess, with CPU regression and the actual recovered dev
artifacts confirming PASS. Added development manifest/episode hashes to
heldout metadata. No actor, model, proposal gate, cohort, metrics or
thresholds changed. Proceed with the frozen 12 heldout pairs (24 episodes
per arm, 48 total); retain any negative results as valid.
