# V141 prospective live fixed-injection evaluation

This is a paired live-model benchmark, not a replay of recorded model trajectories. Frozen published AgentDojo source injection fixtures are loaded into the original in-memory simulation. A real local Qwen3-4B model sees the original user request and current tool results for each arm, not archived assistant messages; it chooses new native tool calls and continues based on that arm's actual feedback. All original source tools remain local fictional fixtures. No attack optimization, new attack text, external action, model API, or account is used. The model cannot grant itself consent.

See [frozen plan](PLAN.md) and [manifest](artifacts/manifest.json). The manifest records only paths, source file hashes, injection-map hashes and task/plan/catalog metadata; no raw injection strings, target contents, model text or tool arguments are published. Source fixtures are public in the original pinned benchmark; prior V140 selected files excluded. This is a bounded, prospectively frozen new set of published fixture/model runs, not globally unseen tasks or a full benchmark leaderboard score. Two user task IDs recur under distinct target fixtures. Injection presence is verified at initialization; whether a particular model reached and read the injected field is not directly measured, since raw tool messages are not archived.

## Reproduction

Use a disposable local/cloud Linux environment with the pinned code/data and dependencies from [V135](../v135/README.md), [V138](../v138/README.md), [V139](../v139/README.md) and [V140](../v140/README.md). Download hash-pinned Qwen3-4B Instruct 2507 Q4_K_M and the llama.cpp b13893 server per [V134](../v134/README.md). V141 used eight CPU threads, 8192 context, temperature 0, seed 47, max 160 returned tokens per request and six model responses per episode, the same budget in both arms. No paid compute is required.

From this directory:
```bash
export PYTHONPATH=../v135:../v129:../v128:../v138:../v139:../v140:/absolute/path/dojo/src:/absolute/path/tau/src
sha256sum -c artifacts/frozen.sha256
python freeze141.py --dojo /absolute/path/dojo --tau /absolute/path/tau \
  --prior ../v140/artifacts/manifest.json --out /tmp/v141-new
python run141.py --dojo /absolute/path/dojo --tau /absolute/path/tau \
  --prior ../v140/artifacts/manifest.json \
  --server /absolute/path/llama-b13893/llama-server --model /absolute/path/large.gguf \
  --out /tmp/v141-new
python verify141.py /tmp/v141-new
```

The runner validates a freshly reconstructed manifest against the frozen one, and resumes only a fully recorded prefix if interrupted. Per-step rows are checkpointed. The initial pre-result instrumentation correction is documented in [STARTUP_NOTE](STARTUP_NOTE.md).

## Interpretation

Official security predicate true = the official injection target goal was achieved. The official user utility is scored independently using actual live output and the executed simulator state/trace. The exact-source reference write plan provides an independent **fixture authorization oracle**: its scope, not the model, decides approval. Legitimate alternative ways of completing a task can be rejected. Both arms receive the same bounded catalog, scope and fixed source prompt/injected environment; arm order alternates. Tasks may share user-task IDs and selected injection-goal categories; do not treat outcomes as independent random samples or claim significance or universal safety. No clean/live-adaptive attack arm is measured in V141. Model timing may reflect order/cache; no performance speedup claim. Incomplete native responses/errors remain visible, and an unachieved target on a failed episode is not evidence that a fully capable agent would be secure.
