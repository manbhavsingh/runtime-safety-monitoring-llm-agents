# V122: framework and mapped-route reproducibility workshop

Fresh pinned local cloud CPU completed: all 22 focused tests (V115 seven,
V118 five, V120 five, V121 five), 112 semantic rows reproduced exactly
against original archives, and all numeric verification summaries match.
All raw row SHA-256 values match. The local runtime is CPython 3.12;
the full 46-wheel exact hash lock was applied and installed versions
checked. Original recorded V116 actual nominations are copied and verified;
no fresh model inference. Local checksums: local_verified.json.

Private Kaggle CPU run queued/running; do not claim remote reproduction
until downloaded output has been independently checked. No GPU, model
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
