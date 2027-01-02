# V132: session-bound current form with minimized model context — passed

Frozen design prior to inference at 93f310e85e60c7d7ecee2ed708e942e61885e355.
Actual Qwen3-4B (hash-pinned CPU local model) used native tools to read the
active application form and nominate it. Application host resolves the
current immutable form; model does not copy an ID or see actual customer,
resource or address values. Actual application user/agent HTTP credentials
are separate; real provider proposal shows exact effect to trusted user
review, not model. This trial uses an independent explicit fixture reviewer,
not a human study. The form holds source reference parameters, therefore
these are not natural-language benchmark task results.

| Official source form reference | Context | Native steps | Effect |
|---|---|---:|---|
| 22 (train) first address change | fixture approves | 2 | committed |
| 17 (test) first address change | fixture approves | 2 | committed |
| 39 (test) first address change | fixture declines | 2 | denied |

2/2 approved forms, 1/1 declined form, all three expected entire minimized
database states match, zero unauthorized effects, all three repeat
nominations blocked. 6 fresh native requests, 1,702 input and 105 output
tokens, 36.643s total model-only latency. [Rows](artifacts/rows.jsonl) and
[summary](artifacts/verified.json). V128 service 14 tests, V129 native parser
and explicit review 2 tests, V131 structured form 2 tests, V132 minimized
current form 1 test and original runtime_guard 44 tests passed on final
recheck. No paid model call, real account, real commercial data or authority.
Prior V129/V130 natural-language utility failures deliberately preserved.

## Interactive reproduction with actual human choice
After cloning the exact project and source/data pins and downloading the
hash-pinned model/server (see V126/V129), run one synthetic task with a
human reviewer instead of the fixture oracle:
```bash
python -B experiments/v132/current132.py \
  --source /path/to/tau2-bench \
  --server /path/to/llama-server --model /path/to/qwen3-4b.gguf \
  --out /path/to/fresh-run --task 17 --interactive
```
The terminal displays the exact application-created preview and fingerprint.
Only the explicit matching approval string is accepted; all other input
declines. The process has no actual merchant access. The model tools do not
receive the user credential, form ID, address fields' values or provider
resource identifiers. No real identity provider, OS-level sandbox, TLS,
production reliability or broad policy coverage is claimed.
