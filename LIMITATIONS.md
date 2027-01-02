# Limitations and trust assumptions

This is an independent research prototype for pre-execution action authorization. It is **not a deployed security boundary, a verified universal AI safety solution, a real financial authorization system, or a peer-reviewed result**.

## What the evidence supports

| Claim | Demonstrated scope |
|---|---|
| Fresh evidence can distinguish authorized from unauthorized actions that appear similar | Finite policy worlds, matched counterfactuals and source-policy examples; policy decisions computed independently of model output |
| A sufficient certificate can be minimal in transmitted bytes | Cooperative single-snapshot provider, declared signed encoding, finite evidence universe and stated body-byte budget |
| Online acquisition admits an exact optimum | Declared finite prior, available queries, response cost and lexicographic objective; no claim of pointwise or global optimality under distribution shift |
| Pre-execution decisions and current-state verification can prevent particular unauthorized effects | Actual local SQLite effects, source simulator dispatch and reviewed fixture policies; zero observed unauthorized commits in the specified cohorts, not a population-level safety guarantee |
| Policy-guided planners preserve utility on selected workflows | Supported, fictional benchmark tasks with reviewed reference-derived scope and explicit preconditions; not unrestricted autonomous LLM operation |

## Threat model and authority boundary

The LLM is an untrusted proposer, not an authority issuer. The trusted host binds the authenticated principal, task, resource, operation and exact arguments; the evidence provider supplies fresh signed facts. The monitor independently checks these facts against the decision certificate; the cooperative provider revalidates current state, scope, freshness and one-use grants immediately before the simulated effect. Insufficient evidence is not permission. Ambiguous receipts should be reconciled rather than blindly retried.

The experiments assume correct trusted adapters, keys, clocks, source policies, provider implementation and mediation: a malicious model cannot directly reach the protected effect outside the gate. Prompt-injection defenses, identity authentication, provider compromise, key management, process/network isolation and complete mediation of all capabilities are not established by a local simulator. A hard response-body limit is not a promise that an untrusted peer cannot transmit additional network-layer bytes. Signed bytes prove integrity and binding under the trust assumptions, not truth about an untrustworthy authority.

## Consent and provider semantics

The consent bridge uses programmed fictional host approvals of exact scope, amount, price, nonce, expiration and state revision. It demonstrates denial of unavailable, refused, revoked, stale and replayed approval candidates, not real customer identity verification, genuine human preference elicitation or a production consent interface. Non-payment repair scope is derived from reviewed fixture reference actions. A live authorization adapter cannot simply copy benchmark reference actions or assume a model's text is consent.

The durable local broker uses a SQLite transaction to couple authorization records and simulated effects. That does not establish exactly-once external email delivery, payment processing, distributed database transactions or safety when external providers commit effects independently. The telecom consent bridge is in-memory; durable authenticated approval, revocation and idempotency across provider outages remain engineering requirements. Verified provider effects refer to actual local simulator state changes, not live accounts.

## Empirical limitations and negative results

- The initial synthetic classifier did not generalize reliably to external AgentDojo traces. The independent live comparison observed no incremental security improvement and a loss of legitimate utility under a restrictive guard.
- Exact permitted arguments do not establish workflow prerequisites. A telecom counterexample allowed a restoration before an overdue-bill prerequisite. The repaired controller covers tested conditions, not general business policy.
- Model/tool syntax, completion and planning differ. Qwen, Llama and Granite results on controlled fictional tasks are distinct from unrestricted, multi-agent security. Receipt-driven completion and compatibility parsing are posthoc repairs on known cohorts; report them separately from prospective results.
- In a fresh supported 40-task cohort the optimized deterministic planner used 823 calls versus 845 for contextual RL and 897 for the original planner, all 40/40 successful. The cohort excludes monetary actions requiring new approval. It is not the overall benchmark score.
- Learned dynamic evidence scheduling used fewer unconditional response-body bytes but resolved fewer cases than an adaptive Bellman baseline (544 versus 597 on 1,080 modeled instances per method); on jointly resolved cases it used more bytes. Actual signed-query validation also did not show an overall superiority. The adaptive planner remains the default.
- Exact reproduction with the same pinned source, fixtures, model artifacts and seeds verifies repeatability, not generalization to unseen populations. Counterfactual arms, repeated schedules, matched model calls, formal finite worlds and real-local HTTP acquisitions are different units and must not be pooled as independent safety trials.

## Benchmark reward, service utility and monetary cost

The telecom MMS experiment independently measures actual service restoration, approved committed charges, unauthorized invocations, simulated bill deltas and the original amount-specific benchmark score. Both new exact-approved quantities restored the service on 12 new paired groups; the 1 GB counterfactual cost $24 versus $48 total for 2 GB. The original private simulated-user instruction specified willingness for 2 GB, a preference omitted from the agent-visible solo ticket. A newly explicit 1 GB approval changes the preference. It is not a correction to the original benchmark labels, proof of universal cost optimality, or an actual payment. All 24 unapproved charge candidates were blocked before invocation in this controlled study; these arms do not count toward unchanged original benchmark success.

## What would be needed for production or stronger scientific claims

1. Independently elicited and authenticated task scope and human approvals, with documented user experience and privacy controls.
2. A complete-mediation threat model with untrusted models, tools and network boundaries; external-provider atomicity/idempotency/revocation and audited identity/key/time infrastructure.
3. Larger genuinely held-out and cross-domain workflows; adversarial live tests with appropriate baselines, independent annotators, uncertainty reporting and explicit allowed-use utility.
4. Measurement of end-to-end latency, compute, real operational cost and user friction, beyond canonical evidence-response bytes.
5. Independent expert review, replication by external researchers and full author verification before formal submission.

See [the thematic studies](studies/README.md) for exact findings and [the reproducibility archive](archive/README.md) for the unchanged source reports and artifacts. The manuscript is an independent author-review draft produced with AI assistance; all claims and authorship responsibilities should be verified by the human author before submission.
