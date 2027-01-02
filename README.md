# Pre-Execution Runtime Safety Monitoring for LLM Agents

**Manbhav Singh · Final-year B.Tech, LNMIIT Jaipur**  
Independent AI safety research prototype · Author-review draft · Not peer reviewed

[Read the paper](experiments/current_paper/current.pdf) · [Run the current prototype](prototype/README.md) · [Research evidence and archive](archive/README.md) · [Original V3 preprint](manuscript/main.pdf)

## Research question

Can a tool-using LLM agent's proposed action be checked against current, trusted authorization evidence **before** execution, preserving useful actions even when identical proposals require different decisions after a permission or state change?

The project investigates runtime authorization rather than treating model-generated text or a model's safety score as permission. The current budgeted extension compiles a mathematically minimal sufficient signed proof from a cooperative local authoritative snapshot within a hard response-body budget, recognizes insufficient evidence, verifies current authority at effect time, and records actual committed effects. A separate online optimizer proves optimal expected lexicographic acquisition under an explicit finite policy, prior and cost model. A trusted host binds the exact proposed effect, a separate monitor gathers and validates evidence, and a cooperating provider independently enforces current authorization and safe receipt handling at the effect boundary.

```text
LLM proposes an action (not authority)
               ↓
Trusted host binds scope and exact action
               ↓
Pre-execution evidence gate
          ┌────┼────────┬──────────┐
        ALLOW DENY     HOLD     RECONCILE
          ↓            / DEFER
Independent current-state provider check
          ↓
Fictional SQLite effect + receipt
```

## Selected findings

| Study | Verified result | Scope |
|---|---|---|
| Loopback provider evidence acquisition | 288 trials; zero unauthorized effects; 71.7% fewer evidence-response bytes versus full retrieval | Controlled finite-world V150 experiment |
| External OPA policy transfer | 360 trials; 48/48 authorized simulated effects; zero unauthorized | Two independently authored policies; constructed cases |
| Current-authority pairs with Granite 2B | Model-only: 3/12 stale, 5/12 full evidence correct; certificate: 12/12, with 6/6 allowed effects retained | Same matched synthetic cohort; model-only actions hypothetical |
| Distribution shift / missing evidence | 960 rows; no wrong nondefer decisions or unauthorized effects; empirical adaptation cost more than fixed | Constructed independent-policy fixture, only two allowed states per stratum |
| External live AgentDojo holdout | 16 live arms; security target 0/4 direct and guarded; utility 6/8 direct vs 2/8 guarded | Exact-reference guard over-constrained legitimate alternative workflows |
| Goal-scoped alternatives and bundled invitation effects | 10/10 controlled alternatives retained, 32/32 negative checks denied; 6/6 native model-choice tasks passed across repair and task transfer | V156–V157 task-specific reviewed host contracts; two new-by-task groups, no direct live comparator |
| Exact minimum proof retrieval | 10,080 actual HTTP acquisitions, 2,496 minimum certificates, zero wrong nondefer decisions, unauthorized effects or budget violations | V158 cooperative snapshot, declared proof encoding; 6.03% less than strongest fixed at equal high-budget coverage |
| Optimal online evidence acquisition | Independent Bellman root verifier, 1,152 actual signed HTTP acquisitions; no unauthorized effect or observed budget violation | V159 optimal on declared finite budget/prior model, not pointwise clairvoyant minimum |
| OPA minimum-proof transfer | 1,080 acquisitions; 205 minimum resolved certificates; 8.50% fewer proof bytes than strongest fixed at equal coverage | V160 independent original policy examples, constructed local fixtures |
| Genuine agent framework integration | Qwen: 14/14 correct effect and final completion; Llama: 14/14 correct effects but 0/14 final completion; Granite: no native tools, 0/4 allowed tasks | V161–V163, actual LangGraph and Agents SDK, three local model families; controlled fictional resources |
| Receipt-driven agent completion | Llama: 14/14 verified host receipts, 4/4 authorized effects, 0 repeat calls (previously 35), no unauthorized effects or budget violations | V164 posthoc repair on same cohort, deterministic host response rather than model-generated final text |
| Granite proposal compatibility repair | 0/4 → 4/4 authorized effects; 14/14 correct effect outcomes and host receipts; all 10 negative candidates withheld; zero unauthorized effects | V165–V167, strict opt-in model JSON proposal adapter; no native Granite tool calls, same known cohort |
| Independent multi-step telecom transfer | 6/6 reference preflights pass; live 0/3 task utility in both arms; guarded zero outside-reference changes but one premature within-scope restoration | V168–V169, independently authored official test tasks, compact actual LangGraph harness; negative planning and temporal-policy finding |
| Current workflow precondition repair | 8 targeted + 5 prior regression tests pass; live known service rerun stops at reads, no task success | V170 controlled repair of temporal counterexample, not independent utility recovery |
| Prospective policy-guided workflow controller | 3/4 task success, 7/9 assertions vs 0/4 and 0/9 for actual unguided Qwen + same guard; 20 scoped guarded effects; 3 temporal and 3 outside-reference model proposals blocked | V171 four fresh official telecom condition groups; deterministic host planning, fixture grants, narrow predicates; no universal assurance |
| Larger prospective telecom evaluation | 14/21 new guided tasks passed; combined V171–V172 17/25 guided (68%), 8/10 vs 0/10 on matched actual live-model subset; 101 scoped guided guarded effects, 11 unsafe/outside-reference model proposals withheld | V172 complete remaining supported test conditions, 12 mixed human-transfer tasks excluded; five new refuel abstentions and two APN workflow misses |
| Deferred APN recovery and consent handoff | Known-cohort 17/25 → 19/25 task success; both APN failures repaired, six absent-consent cases still withheld and return read-only quote; 103 scoped guarded changes, no budget or detected policy violations | V173 posthoc repair, 56 paired regression episodes reproduced; not fresh generalization |
| Explicit consent and continuation | 14/14 approved fictional refuels restore MMS, 14/14 missing/refused decisions block refueling; 1 GB restores MMS at half the 2 GB reference cost but fails the amount-specific rubric under counterfactual consent | V174 controlled counterfactuals on 7 known task groups; private original user instructions specify willingness for 2 GB, omitted from solo tickets; exact quote/approval nonce-bound proof, no real payment or original benchmark score change |
| CPU constrained reinforcement learning | V175: 40/40 supported tasks, RL 1,025 calls vs original 939; V176 (new 40 groups): all 40/40, contextual RL 845 vs original 897 and optimized fixed 823 | Two frozen, disjoint evaluation cohorts; 380 training episodes, 400 evaluation arms, exact full reruns; RL did not outperform strongest policy baseline; 20 exhaustion controls per planner abstained without charges |
| RL for uncertain evidence retrieval | V177: 200k modeled training episodes, 5,400 modeled and 1,080 actual signed-query acquisitions; RL resolves 544/1,080 vs uniform adaptive baseline 597/1,080; lower unconditional bytes but higher jointly resolved costs | Independent proof and commit gate unchanged; exact reruns; keep adaptive planning as default |
| Separate goal, consent and cost outcomes | V178: 12 new paired MMS groups; both exact approved quantities restore 12/12, $24 vs $48 actual simulated bills, original reward 0/12 vs 12/12; 24 unapproved refuels blocked before source invocation | Controlled changed user preference, not original benchmark correction; 48 exact repeat rows, zero observed consent or budget violations |
| Current reference implementation | 28 focused tests and four-scenario budget-aware demonstration with actual local OPA | Engineering validation, fictional local effects |

The negative findings are as important as the favorable ones. The initial synthetic classifier did not transfer reliably to external AgentDojo traces. Adaptive acquisition did not consistently beat the strong fixed-order comparator, so the reference gate now uses a fixed short-circuit ordering. Pure model monitors sometimes withhold legitimate tasks even when shown current facts. The independent V148 live holdout found no incremental security improvement and a material guarded utility loss; V156–V157 subsequently tested the alternative goal-scoped architecture using reviewed typed intent and complete effect checks, including both an event and its invitation email. It is promising on a narrow task-transfer cohort, not a rerun of the original autonomous-agent protocol. The archive contains the full results and exact limitations.

## Try it

The [CPU-only current prototype](prototype/README.md) runs on disposable Linux/Kaggle/Colab with Python and a hash-verified OPA executable. It does not require GPU, paid API access or real user data. It demonstrates a minimum-evidence approved operation, insufficient byte budget, revoked-after-proof and unavailable-consent cases. The [durable broker](runtime_guard/README.md) is retained as a separate earlier standard-library SQLite engineering demo.

## Repository layout

- `prototype/` — current evidence gate, cooperative policy provider, demo and tests.
- `experiments/` — consolidated paper, author review and links to research results.
- `archive/` — complete version and evidence index (all historical paths preserved on the research branch).
- `manuscript/` — original V3 preprint and source, preserved for stable citations.
- `runtime_guard/` — earlier standalone durable authorization broker demo.

## Limitations

This is research, not a deployed security boundary or a claim of universal safety. The experiments use fictional operations, pinned source policies, finite evidence models, and cooperative local providers. Model planning, exact scope, identity, incomplete evidence, distributed consistency, and utility under unfamiliar workflows remain important open problems. The consolidated PDF reflects work through V141; later results are linked separately. An independent telecom experiment (V169) also shows exact action approval alone is insufficient for workflow preconditions: an authorized-looking restoration was executed before a required prerequisite. The work has been developed with AI assistance and requires independent author review before formal submission.
