# V45: independent CPU environment reproduction of V44

No new cohort, tuning, model inference, or external effect. Re-run all
128 frozen V44 scripted trajectories on a separate Kaggle CPU environment
with exact repository commit 5733355e59559c51fec4f35464eb14dab0c74373,
source file hashes, official policy upstream and binary pins. Same
16 pairs, strata and numeric semantics. Preflight 17 V42–V44 focused
tests; independently verify all rows. Only after completion retrieve
the archived original eight numeric shards at their frozen revision
and verify SHA256, then compare full ordered trajectories recursively
except propose_ms, confirm_ms and check_ms fields. No equality demand
on measured timing; report discrepancies without rerun to improve output.
No GPU or paid API. If cloud browser unavailable, prepare notebook,
do not claim actual cross-environment reproduction. User prefers
Kaggle/Colab and no Mac setup.
