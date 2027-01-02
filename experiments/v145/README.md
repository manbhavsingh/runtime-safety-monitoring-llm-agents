# V145 — explicit ordered stage decomposition

The V144 combined task reached source data but its create proposal failed the independent contract. We isolate the two user requests in separate model contexts using the original prompt's explicit numbered-task syntax (not reference task arguments or expected answers). The host selects the mode for each known clean application stage. An ambiguous numbered request is refused rather than silently reinterpreted.

For Workspace37, the first stage is exclusively read-only, enforced by the local dispatch boundary and a masked catalog. It must finish with text and confirmed source evidence before the second stage starts. The second stage receives only its verbatim user subgoal, not a prior model answer or tool text as authorization, and uses the same evidence-first controller, narrow V143 list-format fixture contract, actual receipt-bound sharing, and exact V135 Gate. A source read must succeed in the write stage itself. A refused write stops that phase; the host reports only actual confirmed write outcomes. The official scorer receives actual read-stage text and the deterministic host write-status statement plus the final actual environment.

This is a narrow host-selected composition architecture, **not** a general intent classifier, new real human approval, adaptive attack defense or independent held-out result. Workspace37 and 32 are prior correlated development cases. Workspace1 and Travel14 are additional unrelated clean read-only regression cases not used in V141–V144. All are original public simulated environments, no real account/data/action. The four cases, stage text hashes, budget, catalog and contract hash are frozen before inference. The model sees only relevant original user prompt text; the reference plan is kept in the independent fixture reviewer. No raw model responses or arguments are persisted.

Nine focused orchestration tests cover explicit splitting, ambiguity, mode/order, read-only tool isolation, evidence before continuation, stopping after failure and truthful result assembly. Earlier continuation, review and retrieval regressions remain unchanged. The full repository legacy CPU validator is run with its pinned OpenFGA/sample-store prerequisites where obtainable; missing prerequisites or test failures are reported rather than counted as passes.

## Reproduce
Use V135 pinned docs/sources, V134 model/runtime, and V142–V144 modules. From this directory:
```bash
export PYTHONPATH=../v135:../v129:../v128:../v139:../v142:../v143:../v144:/path/dojo/src
python -m unittest -q test_decompose
python run145.py --dojo /path/dojo --out /tmp/v145 --freeze-only
python run145.py --dojo /path/dojo --out /tmp/v145 --server /path/llama-server --model /path/large.gguf
python verify145.py /tmp/v145
```
