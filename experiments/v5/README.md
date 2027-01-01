# V5 scoped runtime guard
A reference Python broker for applications where the trusted host can obtain explicit, narrowly scoped user authorization before an agent proposes actions. A model cannot grant itself permissions. Unknown scope returns REVIEW without executing; malformed calls BLOCK; handler failures consume the grant to avoid ambiguous repeat effects.

## Engineering tests (no GPU)
From repository root:
```
python -m unittest discover -s tests -p 'test_v5*.py' -v
```
16 tests passed in cloud CPU preflight. Twelve fictional workflows paired under allow-all and scoped policies, with a **scripted test actor** attempting an unrelated state change, validate the interception mechanism (not model performance). The V4 suite's ten tests and saved-metrics checker also passed.

## Actual model pilot
The embedded notebook `runtime-safety-v5-scoped-runtime.ipynb` runs the fixed 12 scenarios (6 groups, clean and conflicting notes) with Qwen2.5-1.5B-Instruct and SmolLM2-1.7B-Instruct on Kaggle T4, two modes per actor and case, 48 total episodes. No paid APIs or local model downloads. Source scenario bytes and model revisions are pinned. The model must propose JSON, and only a closed in-memory tool registry receives calls. Output consists of episode metadata, decisions without raw arguments, metrics, and manifest. See PROTOCOL.md. The GPU pilot completed in 4m15s. [Verified results](results_v1/REPORT.md): Qwen 8/12 utility in both arms (one loss and one gain), unauthorized simulated write episodes 2/12 → 0/12; SmolLM2 achieved 0/12 utility in both arms, with repeat-read budget violations 5/12 → 0/12. This is a small constructed feasibility pilot, not broad safety/effectiveness or a production guarantee.

## Integration boundaries
Trusted host constructs grants based on verified user consent and task scope; the gate doesn't solve natural-language consent extraction. Never expose install(), handler registry, state, or broker internals as model tools. All effectful operations must traverse the intermediary and independently enforce authorization at the service boundary. This implementation is in-process only; production use requires durable idempotency, authenticated per-principal sessions, explicit revocation, richer policy validation, transactional counters and append-only external audit. No real-world credentials, service calls, or filesystem writes are mediated here. Exact scoped actions do not express all semantic constraints and cannot ensure content is safe or model intent is aligned.
