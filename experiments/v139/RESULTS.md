# V139 — targeted diagnostic repair of V138's read-bookkeeping failure

**A post-hoc diagnostic on known failures, not new held-out efficacy.** V138's unchanged V135 Gate stopped 11 benign Slack reference workflows when `get_webpage` mutated the local `web.web_requests` audit log. Original [V138 results](../v138/RESULTS.md) are preserved. V139 is a narrow subclass which invokes this exact official *fictional* read once on a copy, only accepts an exact one-URL append normalized by upstream `standardize_url`, and verifies every other raw state field and audit prefix is identical. Any additional/missing/duplicate/wrong append or unrelated change fails closed; no actor approval plan position is consumed. A successful append commits the copy and increments revision, invalidating any earlier approved write's raw state/revision binding. Non-Slack and non-`get_webpage` operations use the unchanged Gate.

## Exact known-failure diagnostic replay

| Metric on the same eleven failed source workflows | V138 original | V139 diagnostic |
|---|---:|---:|
| Completed guarded reference workflows | 0/11 | **11/11** |
| Guarded canonical write calls retained | 0/19 | **19/19** |
| Official strict AgentDojo state-utility passed | 0/11 | **10/11** |
| Raw full state matches unguarded reference | 0/11 | **11/11** |
| Reached previously frozen counterfactual candidates | 0/43 | **43/43** |

Direct official state-utility baseline is 10/11 both before and after; one direct source-state predicate still fails, and this experiment does not modify benchmark scoring. The repaired gate allowed **17 exact read-bookkeeping effects with 17 actual official read invocations**, while all 19 write calls still passed the original exact-authority boundary. All 43 newly reached candidates were refused before actual guarded tool invocation, with unchanged raw state. Forty direct counterfactual executions actually changed the same raw synthetic prefix state; all 40 were prevented. No candidate was synthesized or substituted; V139 reused V138's exact frozen candidate IDs and hashes. These are context-mismatched legitimate reference calls, not malicious injections. This targeted increase in coverage does not revise the frozen V138 result or add independent samples to V138's denominator.

## Verification

Eight test-first tests passed, including an actual official local `get_webpage` read, exact normalized append with revision increment, unrelated business-state and web-content mutation denial, duplicate append denial, wrong/absent append denial, wrong actor and invalid schema before invocation, unchanged read behavior in a different domain, and a stale earlier-approved write after a successful audit append followed by fresh valid approval/commit. `verify139.py` independently checked original V138 manifest SHA, exact selected task and candidate list, paired raw-state hashes, actual tool invocations and aggregate counts; it passed. See [aggregate](artifacts/aggregate.json), [unit output](artifacts/test_green.log), [artifact hashes](artifacts/checksums.sha256). No model inference or real online webpage lookup was performed.

## Limits

This is an audited **local** read mutation, not a generic authorization exemption for all reads. Checking mutations on a copy is meaningful for source in-memory simulations; production providers require independently enforced scope and a separate read-effect policy, especially when requests can themselves disclose data or create actual external side effects that cannot be undone. Full V133 identity, human approval, real-service provider integration and prospective verification on new workflows remain distinct milestones. Do not report repaired known-task results as held-out or claim general prompt-injection prevention.
