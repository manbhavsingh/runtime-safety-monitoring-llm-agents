# V122: CPU workshop for actual framework and mapped subject routes

Pin research commit cd3c7cdd46fcf0a4f971f71284a9ad0c22a9b14e, official OpenFGA sample-store revision and exact
engine/CLI binaries. Isolated Python environment with all V115 package
versions pinned as in Linux CPython 3.12 lock; enforce hashes for CPython 3.12
(the exact tested wheel set), for other minor versions use identical package
versions with binary wheels and report that platform-specific hashes are not
pinned. No new actual model inference; V116 archived nomination manifest is
copied and verified. Run V115 (7), V118 (5), V120 (5), V121 (5) focused tests,
22 total. Repeat 56 V115, 32 V116 and 24 V119 rows exactly against original
archives including verification summaries. All source cases repeated,
not new independent data. Private CPU only; actual Kaggle result requires
download and independent verification. Do not launch another run if one is
still running. No paid API or real external effect.
