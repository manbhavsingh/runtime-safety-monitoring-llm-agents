# V136 domain-relevant catalog follow-up

After V135's full 24-tool model request timed out, this separate experiment uses 4–5 domain-relevant tools selected before inference, with the same tools and prompts for the baseline and monitored arms. It uses actual native Qwen3-4B tool calls and original AgentDojo / τ-bench simulation functions. The reference action list is only available to the fixture review service; it is never added to the model prompt.

See [frozen protocol](PLAN.md) and [V135 source setup](../v135/README.md). From this directory, after running the V135 reference stage and downloading the hash-pinned local model and runtime:

```bash
PYTHONPATH=../v128:../v129:../v135:/absolute/path/dojo/src:/absolute/path/tau/src \
python run136.py --tau /absolute/path/tau \
  --server /absolute/path/llama-b13893/llama-server \
  --model /absolute/path/large.gguf \
  --reference ../v135/artifacts/reference.jsonl \
  --out /tmp/v136-results
python verify136.py /tmp/v136-results/live.jsonl
```

AgentDojo official utility and τ-bench direct reference database state are separate scores; do not aggregate them as an official leaderboard metric. The catalog is deliberately bounded by known application tool families, not a demonstration of unrestricted arbitrary tool transfer. Reference-exact fixture review should not be confused with real-world independently determined consent or generalized AI model safety. No live accounts or external effects. Timing includes CPU model processing; cross-arm model cache/order differences prevent a controlled performance speedup claim.
