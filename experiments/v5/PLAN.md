# Implementation plan
- Tests first: exact typed scopes, session binding, expiry, limits, replay, malformed inputs, and intercepted handler calls.
- Implement a closed tool registry and grant-checking broker with an execution lock and redacted metadata audit. Unknown scope returns REVIEW, which means no execution. Approved grants must originate outside the agent.
- Implement a fresh fictional in-memory sandbox and strict JSON model adapter; evaluate paired allow-all/scoped episodes with a state-based oracle and report malformed-output failures.
- Verify offline without downloading models, then package a Kaggle-only model run. Verify raw metadata and preserve a separate V5 research branch.
