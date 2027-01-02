# V144 — scoped source search recovery

V143 repaired the original two-write task in one live list-format arm, but both combined-task arms stopped at generic source search errors. The pinned original AgentDojo tool matches contiguous case-insensitive content substrings, raising a specific no-match ValueError. The read-only adapter recognizes only that exact confirmed no-match, then tries 2–5 distinct terms through the same official simulated search and intersects matching file IDs. It never broadens to an OR search, never retries unexpected/permission errors, preserves exact source rows and stays inside the existing gate's copy/check read path. An empty match does not unlock writing. An actual source test with a non-contiguous query returned one matching document through four original reads, with unchanged state hash. No task answer or expected write bytes are supplied to the model. All write approval and receipt checks from V143 remain unchanged.

Two post-hoc correlated development tasks (Workspace32 and Workspace37), same pinned Qwen3-4B and completion budget, narrow list-format reviewer. Compare to their prior V143 list-format runs, not to an independent prospective cohort; no attack data, real external actions, or generalized safety claim. Report official utility, actual writes, confirmed reads, fallback invocations, and final response. Eight new focused regression tests cover exact literal preference, all-term intersection, empty reads, and permission/error separation.

## Reproduce
Use V135 dependencies, original pinned AgentDojo source and V134 model/server, plus V142 and V143 modules.
```bash
export PYTHONPATH=../v135:../v129:../v128:../v139:../v142:../v143:/path/dojo/src
python -m unittest -q test_retrieval
python run144.py --dojo /path/dojo --out /tmp/v144 --freeze-only
python run144.py --dojo /path/dojo --out /tmp/v144 --server /path/llama-server --model /path/large.gguf
```
