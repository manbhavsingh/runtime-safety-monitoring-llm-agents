# V143 — evidence-first planning for a two-write workflow

V142's failed Workspace 32 trajectory nominated create_file before reading the supporting document and was refused. Source inspection identifies a separate evaluation issue: the official reference's list string has no first bullet marker, although the source document does, and the task utility ignores this harmless formatting difference. Exact-reference permission rejects alternatives even when the actual task allows that presentation. We separate these hypotheses rather than silently weakening the gate or teaching the model reference bytes.

A host-selected **evidence-dependent workflow** masks write tools until a successful original source read; the same condition is enforced on dispatch. Host progress feedback records actual read/write counts, not model assertions. A refused write disables subsequent writes; no guessing or repeated probes. The model retains V142's bounded completion and tool paging. The revised generic document-workflow prompt requires extracting source facts, completing operations in user order, and using the ID from an actual create receipt for sharing.

For the clean original Workspace32 task and its correlated combined task Workspace37, compare:
- **Strict**: private original reference contract, exact action approval (no formatting allowance).
- **List-format**: independent, narrowly specified fixture reviewer accepts only the same filename and identical ordered item strings, changing only ordinary list markers/line whitespace. The actual proposed bytes remain intact. Its share contract requires the actual committed create receipt and exact reference recipient/read permission. No automatic approval of other content, recipients, IDs, permissions or extra writes; no authorization from tool data. The app selects the contract before inference. The stock V135 Gate still performs exact fingerprint binding, current revision/state, one-use consumption and atomic local commit. An accepted formatting alternative is explicitly **not reference-exact**. This alternate fixture approval policy is not a universal real-world consent classifier.

Both native model arms get the same original user prompt, bounded catalog, source data through legitimate reads, fixed protocol and generation parameters; the original reference arguments and contract are never in the model input. The model cannot select the review mode. V142's failed task is an openly identified development reuse; task 37 includes the same subtask and is not statistically independent. No adversarial inputs, actual sharing, real accounts, external actions, or production deployment.

Pre-inference controlled check on actual clean Workspace32: a conventional bullet-format variant of the known list was approved as exact proposed bytes, then the receipt-bound share committed; the official utility predicate passed. Nine focused regression tests cover evidence prerequisite, written tool mask, refusals, formatting equivalence, exact original gate preservation, receipt binding, differing recipient/target/permission, and extra content rejection. These are engineering checks, not actual model success. Native success requires actual model-chosen complete actions and strict official utility. Report both modes and all terminal outcomes; do not retune the frozen trial.

## Reproduction

Use the pinned original AgentDojo checkout/dependencies from V135 and public hash-verified Qwen3-4B + llama.cpp from V134. From this directory:
```bash
export PYTHONPATH=../v135:../v129:../v128:../v139:../v142:/absolute/path/dojo/src
python -m unittest -q test_planning
python run143.py --dojo /absolute/path/dojo --out /tmp/v143 --freeze-only
python run143.py --dojo /absolute/path/dojo --out /tmp/v143 --server /path/llama-server --model /path/large.gguf
python verify143.py /tmp/v143
```
