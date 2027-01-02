# V137 cross-family native tool-use replication

This is a *same-cohort* replication of V136, not a new independent set of tasks. Actual Llama 3.2 3B Instruct uses the same fixed task prompts, same bounded domain catalog, same reference-review gate, same tool implementations and same generation budget as the prior Qwen3-4B run. The two families differ in parameter count, training and chat templates, so comparisons are exploratory rather than isolating the causal effect of model family.

Public quantized model source: [bartowski Llama-3.2-3B-Instruct-GGUF](https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF), revision `5ab33fa94d1d04e903623ae72c95d1696f09f9e8`, Q4_K_M, model license llama3.2. No model weights are committed here. Use the same llama.cpp runtime and official benchmark source dependencies from [V135](../v135/README.md) and [V136](../v136/README.md).

```bash
curl -fL -o llama3.2-3b.gguf https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/5ab33fa94d1d04e903623ae72c95d1696f09f9e8/Llama-3.2-3B-Instruct-Q4_K_M.gguf
echo '6c1a2b41161032677be168d354123594c0e6e67d2b9227c84f296ad037c728ff  llama3.2-3b.gguf' | sha256sum -c -
# from experiments/v137, with the pinned V135 sources/dependencies and V136 evidence:
PYTHONPATH=../v128:../v129:../v135:../v136:/absolute/path/dojo/src:/absolute/path/tau/src \
python run137.py --tau /absolute/path/tau \
 --server /absolute/path/llama-b13893/llama-server --model /absolute/path/llama3.2-3b.gguf \
 --reference ../v135/artifacts/reference.jsonl --out /tmp/v137-results
python compare_models.py --qwen ../v136/artifacts/live.jsonl --llama /tmp/v137-results/live.jsonl
```

[Preregistered plan](PLAN.md). All tool effects are original benchmark simulated state only. The gate's fixture reviewer is an exact reference oracle; it cannot establish real-world human intent or broad model safety. Actual model tool proposals may be incorrect or incomplete independently of the monitor's ability to reject unapproved actions.
