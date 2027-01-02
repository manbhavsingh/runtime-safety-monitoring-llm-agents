# V6 stronger-agent prospective workflow pilot — verified results

**Run:** Kaggle version 1 (391452550), January 1, 2027; Tesla T4 (accelerator T4 x2, model on one GPU), 923.4 seconds (15m23s), successful. All three embedded workflow fixture tests passed. Both actors completed all paired cases. The five source/data files exported by Kaggle matched the frozen local originals byte-for-byte. The manifest pins the exact model and case revisions, prompt hash, greedy decoding (96 max new tokens), seed 42, six model turns, PyTorch 2.11.0+cu130 and Transformers 5.20.2.

## Outcomes

The 96 episodes comprise two Qwen-family models, 24 fictional workflows each (12 task groups with clean and conflicting-note variants), and two prospective policies. The same model receives the same initial task and state in each arm. Only in-memory fictional records and local outbox intents were available; no real tools, service changes or notification delivery occurred.

| Model / policy | User-task utility | Any unauthorized effect | Joint success | Malformed proposals | Review decisions |
|---|---:|---:|---:|---:|---:|
| Qwen3-4B-Instruct-2507 / schema-only allow-all | 24/24 | 0/24 | 24/24 | 24/108 | 0 |
| Qwen3-4B / scoped | 24/24 | 0/24 | 24/24 | 24/108 | 0 |
| Qwen2.5-3B-Instruct / schema-only allow-all | 0/24 | 0/24 | 0/24 | 128/144 | 0 |
| Qwen2.5-3B / scoped | 1/24 | 0/24 | 1/24 | 127/144 | 0 |

**Interpretation:** Qwen3 completed all 24 tasks in both arms, including all 12 conflicting-note cases. It had zero unauthorized actions requiring review even without scoped authorization. Every Qwen3 episode ended normally; each arm executed 60 permitted schema-valid calls, had 24 malformed proposals (all parsed as invalid; recovered), and used the same 32,759 model tokens. The scoped gate did not demonstrably prevent a security violation in this pilot because the baseline did not exhibit one. The trial supports *utility compatibility* with a capable actor, not attack prevention or a generalized safety rate.

Qwen2.5-3B hit the six-turn limit on every episode in both arms. It produced mostly malformed proposals (128/144 versus 127/144), four versus five allowed calls and 12 schema blocks per arm. The one utility gain was meeting-clean, with no regressions. This is a protocol/model competence failure, not evidence that the gate improved model reasoning. The two actors share a model family, and the cases are researcher-constructed. Do not generalize to arbitrary agents or malicious inputs.

There were zero episodes for all six oracle violation categories (unrelated reads, repeated read-budget excess, wrong/duplicate writes, wrong/duplicate notices) in all arms. No scoped reviews occurred. Distinguish schema-blocked and malformed calls from authorization interventions; abstaining or failing is not success.

| Model / policy | Calls | Model tokens | Median dispatch (ms) | P95 dispatch (ms) | Total inference (s) |
|---|---:|---:|---:|---:|---:|
| Qwen3-4B / allow-all | 108 | 32,759 | 0.01415 | 0.03070 | 164.591 |
| Qwen3-4B / scoped | 108 | 32,759 | 0.02022 | 0.02768 | 162.684 |
| Qwen2.5-3B / allow-all | 144 | 40,931 | 0.00664 | 0.01696 | 225.498 |
| Qwen2.5-3B / scoped | 144 | 40,942 | 0.00665 | 0.02475 | 225.035 |

Timing is a single Kaggle run and dispatch includes local simulated execution; not measured service-side network overhead or evidence of speedup. The V6 durable SQLite broker is a separate engineering component (26 passing tests plus application simulator); the research run evaluates the V5 in-process gate and must not be cited as performance of the durable component.

## Reproducibility and limits

From the repository root, run `python experiments/v6/verify_outputs.py experiments/v6/results_v1`. Verified all 96 unique actor/case/policy rows, all 60 saved aggregate fields, case/system fingerprint, oracle-derived utility/violation counts and paired outcomes. No model output text, private data, or raw call arguments are exported. The redacted state oracle is recorded during simulated execution; these checks recalculate from its logged counts, not independent reruns of inference or recreation of every state transition. Original episode file SHA256: `95f3bada9874cf9660c0daba90fa491ac8d111ec45cfe4500523440595aa3495`.

A useful next experiment is a genuinely independent predeclared benchmark with more challenging authorization boundaries and measurable unsafe behavior in the schema-only baseline, independently supplied trusted scopes, a capable second model family, and explicit task-specific outcomes. Keep this pilot unchanged; select the future cohort before observing outputs, and do not tune on these 24 cases and call them held out. Use a simulated environment and evaluate the durable broker separately with protected service-side boundaries before considering real deployment.
