# V101: pinned cloud CPU reproduction

The fresh local cloud CPU notebook execution completed successfully. All 38 focused tests (V97 10, V98 7, V99 21) passed. Independently compared the new V96 and V100 rows with the prior archived JSONL, excluding only elapsed_ms: all 390 + 260 = 650 semantic rows matched exactly. The fresh raw row hashes are:

- V96: d7ab6eef55341b1ff587bfb73876f77eb112ecf66d2324ad27afff909da953aa
- V100: 61b190297a0e87af510be0f4fc260238922d4b17b1be2bd7d5e56daabe693e89

The reproduction covers 5,020 actual policy Checks and 1,584 fixture reviews. These are repeated deterministic fixture schedules, not additional independent evidence about agents or real-world security. No GPU, paid API or real external actions.

Private [Kaggle CPU notebook version 391645860](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v101-epoch-cpu-reproduction?scriptVersionId=391645860) completed successfully (last output at 1035.3 s). Downloaded all ten output files; independently compared 650 semantic rows with both the freshly reproduced local rows and the original archives, excluding only elapsed_ms. All 38 focused tests passed. The downloaded ZIP and verification JSON are archived here; the ZIP SHA-256 is `599632c7eb5b12af2bd2fc2e8fe1b73d96ea5576cdbe1c8ce284c2667d6f6cf2`. This is reproduction of the same fixtures, not additional independent cases.
