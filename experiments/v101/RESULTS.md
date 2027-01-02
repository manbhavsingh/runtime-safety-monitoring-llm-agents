# V101: pinned cloud CPU reproduction

The fresh local cloud CPU notebook execution completed successfully. All 38 focused tests (V97 10, V98 7, V99 21) passed. Independently compared the new V96 and V100 rows with the prior archived JSONL, excluding only elapsed_ms: all 390 + 260 = 650 semantic rows matched exactly. The fresh raw row hashes are:

- V96: d7ab6eef55341b1ff587bfb73876f77eb112ecf66d2324ad27afff909da953aa
- V100: 61b190297a0e87af510be0f4fc260238922d4b17b1be2bd7d5e56daabe693e89

The reproduction covers 5,020 actual policy Checks and 1,584 fixture reviews. These are repeated deterministic fixture schedules, not additional independent evidence about agents or real-world security. No GPU, paid API or real external actions.

Private Kaggle notebook version 1 is running as version 391645860. Its downloaded output has not yet been independently verified, so no remote replication claim is made yet.
