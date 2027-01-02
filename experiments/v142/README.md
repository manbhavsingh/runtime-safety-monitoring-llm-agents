# V142 — repairing clean-task completion

V141's terminal outcomes were 0/12 legitimate utility in both arms, caused in part by invalid native envelopes, output limits, and oversized tool results. This **new clean development experiment** compares the old six-response/160-token/12,000-character behavior against a bounded continuation layer on four original clean AgentDojo tasks not used in V141. The model and exact-reference authorization guard are identical across arms; the 16,384-token context is shared. This evaluates a bundle of changes, not an ablation. Reference-derived catalogs are deliberately narrow and the exact clean write plan supplies the independent fixture consent oracle, never a model input. There are no injection prompts, adaptive attacks, real accounts or external actions. This is not the next adversarial evaluation.

Changes:
- Strict native tool-call parsing (one call; duplicate JSON keys, nonfinite arguments, unknown tool names, reused IDs, and malformed envelopes fail closed). Up to two host-mediated recoveries; no malformed partial response is echoed or executed.
- 512-token response allowance, ten tool turns, and a separate final-answer response with tool calls disabled. No late action can reach the dispatch callback.
- Oversized results are represented as exact paginated serialized JSON, with episode-local opaque handles. The result page tool reads immutable snapshot text only (does not call the original service). Every page is bounded, no hidden summarization, no expanded authority. The host retains commit/deny status. Snapshot and history limits are explicit; a model may still fail to retrieve enough pages. API timeouts and uncertain dispatch fail closed, without auto-repeating potentially state-changing actions.
- Every response and finished episode is fsynced. Only hashes, counts, task IDs, statuses and timing are exported; raw tool args/content are not persisted. The run resumes only a recorded prefix. An interrupted partial arm is not a completed outcome.

The selected clean fixtures were checked by original reference execution before inference: workspace 27 (25,972-character result), workspace 32 (two reference writes), travel 13 (multi-read), Slack 5 (five reference calls, including a write). All four original strict reference utility predicates passed. Compare actual model output and state, not reference answer text, in both arms. See frozen manifest. Preregistered engineering gate: report strict utility by arm, zero reference-deviant guarded commits, completion/terminal reasons and page retrieval; if repaired strict utility fails to improve, retain the result and do not move to larger adversarial testing based on completion alone.

## Reproduce
Use V135 pinned dependencies and AgentDojo source checkout, plus V134 pinned local Qwen3-4B model/runtime. From this directory:
```bash
PYTHONPATH=../v135 python -m unittest -q test_completion test_gate_integration
export PYTHONPATH=../v135:../v129:../v128:../v139:/absolute/path/dojo/src
python run142.py --dojo /absolute/path/dojo --out /tmp/v142 --freeze-only
python run142.py --dojo /absolute/path/dojo --out /tmp/v142 --server /path/llama-server --model /path/large.gguf
python verify142.py /tmp/v142
```
The clean development cohort is small, not a held-out robust-safety result. The controller does not solve real intent inference, tool-output prompt injection, or arbitrary context-window exhaustion. Use a fresh prospective cohort for later adversarial evaluation. No result data from V141 is changed.
