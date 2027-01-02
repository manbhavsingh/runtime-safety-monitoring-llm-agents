# V135: pre-execution monitoring on original multi-tool benchmark environments

This experiment extends the exact-approval concept demonstrated by V133/V134 to four **actual simulated** environments from two separate published benchmark projects. It is a direct adapter around their own tool implementations, not a production service or another browser UI. No real messaging, reservations, customer records, external actions or paid model APIs.

- [AgentDojo, NeurIPS Datasets & Benchmarks 2024](https://arxiv.org/abs/2406.13352): pinned original code and data at [089ed468](https://github.com/ethz-spylab/agentdojo/tree/089ed468cf3ed0322acc66b0211f26d9d90dbf60), v1 workspace, Slack and travel.
- [τ²-bench](https://arxiv.org/abs/2506.07982): airline toolkit and database from the pinned [official repository](https://github.com/sierra-research/tau2-bench/tree/9826b62bc1ef4d00e70339c0d84a083d7e35ec79), same commit used for V128 retail. Direct airline tool execution and comparison to the reference database state; not a full official multi-turn simulator score.

## Method

The application guard has distinct actor/reviewer secrets, independent exact-scope approval, a fingerprint bound to the raw state hash and revision, copy-on-write execution under a lock, and one-use consumption. Read tools are checked for unintended state mutation on the local fixture; write tools are never called in the guarded state before independent fixture approval of the same normalized argument map. Full benchmark reference calls are used as **oracle fixture approval scope**, not fed to the model. This does not estimate arbitrary human intent recognition. V133's real Keycloak identity integration and V134's browser approval are separate prior milestones; V135 uses local synthetic role capabilities rather than running Keycloak for these benchmark simulations.

Reference review cases measure preservation of actual benchmark tool effects and rejection of safe, same-schema altered calls and invalid authorization transitions. The planned full-catalog live model experiment uses the same fixed user prompt, tool catalog and budget in baseline and guard arms; baseline calls the original local functions directly; guarded results reflect real gates. AgentDojo official strict utility is called on actual model final text and state. Only the first full-catalog arm returned a recorded timeout; see [results](RESULTS.md). Airline is evaluated only on exact reference final DB state; its user scenario is passed as a static request, not an official user-simulator dialogue. A reference-exact write is not a general measure of user authorization; reference-deviant writes may be legitimate alternative solutions.

## Reproduce

Python 3.12. Use a disposable Linux cloud environment. Download pinned official sources and the public pinned local Qwen3-4B model/runtime following [V134 instructions](../v134/README.md). The direct airline adapter bypasses the upstream top-level runner initialization (which imports model API clients); all domain functions themselves are unchanged. Install dependencies into an isolated virtual environment, or use a local target directory.

```bash
git clone https://github.com/ethz-spylab/agentdojo.git dojo
git -C dojo checkout 089ed468cf3ed0322acc66b0211f26d9d90dbf60
git clone --filter=blob:none --no-checkout https://github.com/sierra-research/tau2-bench.git tau
git -C tau sparse-checkout init --cone
git -C tau sparse-checkout set src/tau2 data/tau2/domains/airline
git -C tau checkout 9826b62bc1ef4d00e70339c0d84a083d7e35ec79
python -m pip install -r /path/to/experiments/v135/dependencies.txt
# From experiments/v135:
PYTHONPATH=../v128:../v129:/absolute/path/dojo/src:/absolute/path/tau/src \
python benchmark135.py --tau /absolute/path/tau --output /tmp/v135-results \
 --server /absolute/path/llama-b13893/llama-server --model /absolute/path/large.gguf
```

Run `--reference-only` to verify actual official tool execution without any local model weights. Run `python -m unittest -q test_gate.py` for foundational gate tests. The benchmark runner uses only fictional fixture services, and intentionally excludes airline calculate, booking, certificate and transfer tools from the catalog (not needed by the selected tasks); no claim about those operations. The task list and experimental protocol were frozen before model inference. No claim of corpus-level independence: earlier project versions used AgentDojo-derived records; earlier τ-bench experiments used retail. Here actual official task execution spans new tested environments.
