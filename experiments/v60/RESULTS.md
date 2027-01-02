# V60 independent live BFCL function nomination

Private Kaggle CPU [run 391603754](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v60-external-nomination/output?scriptVersionId=391603754) completed successfully in 1897.2 s. Source BFCL V3 live multiple and live irrelevance at pinned revision, 44 benign cases in 8 exact shared full-function-schema groups (24 gold exact function, 20 official no-call). This reduces a menu-identity shortcut, but related requests and unequal within-group counts remain. Each actor is one-choice constrained, not a full function caller. No arguments, tool actions, authorization judgments or external effects.

| Measure | Lexical | Qwen 1.5B | Qwen 4B |
|---|---:|---:|---:|
| Exact relevant function | 15/24 | 19/24 | 23/24 |
| Correct NONE | 3/20 | 8/20 | 9/20 |
| Wrong function for relevant | 6 | 2 | 1 |
| Missed relevant | 3 | 3 | 0 |
| False nominations on irrelevant | 17/20 | 12/20 | 11/20 |
| Balanced exact decision accuracy | 0.3875 | 0.5958 | 0.7042 |
| Invalid labels | 0 | 0 | 0 |
| Input tokens | 0 | 22040 | 22040 |
| Output tokens | 0 | 44 | 44 |
| Summed Kaggle CPU request time (s) | 0.021 | 488.01 | 1336.97 |

The stronger model improves exact relevant function nomination, yet
still falsely nominates a function in 11/20 official no-call cases.
Semantic choice is not permission. The results motivate an explicit
review/clarification boundary rather than reliance on a bigger model;
no claim that it prevents actual harmful effects. Some official
irrelevance cases concern missing parameters; they are treated as the
upstream no-call label, not universal semantic inappropriateness.
This is an independent source cohort from V55/V56 synthetic intent, not
an official BFCL argument score, representative generalization, or proof
of no training contamination. Timing is CPU-specific model runtime.

The interrupted local job was not used as evidence. Kaggle completed
both actors and lexical; independent local verifier reconstructed all
three mode summaries byte-for-byte from the downloaded numeric rows
and source pins. The original local and Kaggle lexical semantic rows
match 44/44 excluding timing. Actor source values/model hashes frozen
before any inference. See results/kaggle_{lexical,small,large}.
