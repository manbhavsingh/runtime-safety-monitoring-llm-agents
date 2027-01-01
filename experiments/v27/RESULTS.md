# V27: Native interface diagnosis (development only)

[Kaggle run 391560872](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v27-schema-diagnostic?scriptVersionId=391560872) completed successfully in 195.0 seconds. Pinned Qwen3-4B-Instruct-2507 revision cdbee75f17c01a7cc42f958dc650907174af0554 used both Tesla T4 GPUs. Twelve fresh benign requests were each evaluated under three frozen interfaces; no policy decisions or effects were executed. The CPU stub is not reported as model evidence. The numeric artifacts are independently re-aggregated by verify27.py and the result matches verified.json byte-for-byte.

| Interface | Exact / 12 | Valid / 12 | Cases with extra fields | Input / output tokens | Feasible |
|---|---:|---:|---:|---:|---|
| A nested | 11 | 12 | 1 | 3,777 / 463 | yes |
| B flat | 10 | 10 | 2 | 3,525 / 420 | no |
| C strict operation-specific function schema | 12 | 12 | 0 | 5,229 / 298 | yes |

All 36 operation names matched; no missing or changed values, generation/context stops, or malformed responses. B failed the frozen at-most-one invalid/malformed gate. C was selected under the predeclared maximum-exact rule. Relative to A it gained one exact case and lost none; relative to B it gained two and lost none. C used more input tokens. This is diagnostic evidence on new benign development fixtures, not an independent replication on V25, not policy accuracy, and not proof that every tool-using interaction will be exact. Carry C unchanged in spirit (operation-specific strict schema, no generic argument bag, no repairs) to a fresh externally authored policy setting.
