# V122: framework and mapped-route reproducibility workshop

Fresh pinned local cloud CPU completed: all 22 focused tests (V115 seven,
V118 five, V120 five, V121 five), 112 semantic rows reproduced exactly
against original archives, and all numeric verification summaries match.
All three raw row-file SHA-256 values match. The local runtime is CPython 3.12;
the full 46-wheel exact hash lock was applied and installed versions
checked. Original recorded V116 actual nominations are copied and verified;
no fresh model inference. Local checksums: local_verified.json.

[Private Kaggle CPU version 391668442](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v122-framework-cpu-reproduction?scriptVersionId=391668442) completed in 242.8 seconds. All 17 output files were downloaded and independently verified against both the original artifacts and fresh local output. All 112 semantic rows match exactly, including all three raw JSONL file SHA-256 values; all 22 focused tests pass, and all 46 installed package version pins match local. Kaggle CPython 3.13.18 used version-only pins as planned, not the CPython 3.12 wheel hashes. ZIP SHA-256 10f5e7b5b2d1a198167f8431f6d7b236455474ebaf1ed61a1ba5c1dbcb699f78; see kaggle_verified.json and kaggle_output.zip. No GPU, model
weights, real external tool or paid API.

Version 1 (Kaggle 391666893) failed at setup after 27.4 seconds:
the actual Kaggle Python 3.13 venv bootstrap's ensurepip command failed.
Pinned repository/source/binary setup passed; no framework tests or transfer
rows had run, so this is an environment failure, not a research result.
Corrected the notebook to create an isolated venv without pip and use the
notebook's existing pip --python to install/check that interpreter. Exact
package versions, research commit, frozen rows, tests and acceptance remain
unchanged. CPython3.13 uses version pins without the CPython3.12 wheel hashes,
as explicitly planned; dependency verification records this distinction.
