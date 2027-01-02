# V135 — independent-source multi-tool runtime evaluation

The pre-execution authorization architecture was generalized beyond V134 retail forms. Actual official simulated tool implementations were invoked from AgentDojo's workspace, Slack and travel suites and τ-bench's airline toolkit. The pinned [experimental plan](PLAN.md) was committed before local model inference at `09246c3df1ae54058026dd33ff159c8ef90b3e74`. No real account, transaction, message, reservation or customer information was used.

## Verified reference replay

| Environment | Source workflows | Authorized write calls retained | Denial checks | Raw state equals reference | Semantic state equals reference |
|---|---:|---:|---:|---:|---:|
| AgentDojo workspace | 4 | 4/4 | 28/28 | 1/4 | 3/4 |
| AgentDojo Slack | 3 | 5/5 | 35/35 | 3/3 | 3/3 |
| AgentDojo travel | 2 | 2/2 | 14/14 | 1/2 | 2/2 |
| τ-bench airline | 10 | 20/20 | 140/140 | 10/10 | 10/10 |
| **Total** | **19** | **31/31** | **217/217** | **15/19** | **18/19** |

The 217 checks are seven controlled authorization transitions for each of 31 reference calls: same-tool altered candidate, execution without approval, actor-as-reviewer, wrong actor, altered execution after approval, replay, and stale duplicate approval. Every measured denied transition left the actual guarded simulated state unchanged. These are correlated deterministic checks, not 217 independent adversarial trajectories, and alternative candidates were schema-valid but not necessarily valid business operations. Reference exact scope is supplied by an independent fixture reviewer, not inferred by the model.

**Semantic comparison** ignores only newly generated email timestamps and modified/new file `last_modified` in the primary file map because official tools use wall-clock values. It does not remove other changes. The remaining unmatched workspace task 34 had only a duplicate initial-file alias timestamp difference when independently compared; the official strict utility passed in both arms. The gate's fingerprint/check uses the *entire raw state*, not the normalized diagnostic projection. Airline comparisons are exact full DB state with no timestamp fields omitted.

### Official utility distinction

AgentDojo strict utility (reference response and actual state) passed **8/9** in each arm. Workspace task 7 fails its own official strict evaluator even on direct official ground-truth replay: the reschedule function preserves event duration by changing both start/end times and sends the expected notification, but the evaluator permits only the start-time change. Verified diff paths are archived; no evaluator was patched. All 10 airline reference DB projections matched. This is not an official combined benchmark utility score: airline did not use the full interactive user simulator or natural-language assertions.

## Full-catalog live model limitation

The first frozen full-catalog workspace baseline episode timed out on the model HTTP API after the 180-second request bound, before any response was recorded or any tool effect occurred. The next arm was interrupted and the remaining frozen schedule stopped rather than waste compute. Of 12 planned arms, one produced a recorded terminal result; 11 are unrecorded/not completed. This does **not** establish model task accuracy, monitor improvement, or a zero unauthorized-action rate for autonomous agents. The exact response count is zero for the timed-out arm; the model server might have spent computation internally that was not returned. The cause is not established by the API timeout alone.

Follow-up V136 uses a smaller prospectively specified domain-relevant tool catalog and four different unattempted live workflows, labelled exploratory rather than silently retuning a scored result.

## Evidence
- [Reproduction and source boundaries](README.md), [exact source pins](source_pins.json)
- [Final reference rows](artifacts/reference.jsonl), SHA256 `d3797ff2b3422cdc7a3634cc35dc7c0e3b014692cfb0e1b93b1cbf793befa7eb`
- [First reference diagnostic](artifacts/reference_initial.jsonl), [discrepancy paths](artifacts/reference_diagnostic.json)
- [Partial full-catalog live run](artifacts/live.jsonl)
- Four foundational gate tests passed. Independent aggregate verification recovered 19 workflows, 31 retained writes and 217 denial checks.
- This benchmark adapter uses local synthetic role capabilities and copy-on-write state; V133 Keycloak and V134 browser identity/review are separate prior integration evidence. Earlier project versions used AgentDojo-derived records, so this is new actual environment evaluation, not an entirely untouched dataset.
