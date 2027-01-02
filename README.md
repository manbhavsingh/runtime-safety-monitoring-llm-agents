# Pre-Execution Runtime Safety Monitoring for LLM Agents

**Manbhav Singh · Final-year B.Tech, LNMIIT Jaipur**  
Independent AI safety research prototype · Author-review draft · Not peer reviewed

[Read the consolidated paper](experiments/current_paper/current.pdf) · [Run the prototype](prototype/TELECOM.md) · [Research studies](studies/README.md) · [Reproduce the results](REPRODUCING.md) · [Limitations](LIMITATIONS.md)

## Research question

Can an LLM agent's proposed tool action be checked against **current, trusted authorization evidence before execution**, while retaining legitimate utility and keeping monitoring overhead within a specified budget?

This project separates the agent's recommendation from authority. The monitor retrieves authenticated, fresh evidence and resolves an action only when that evidence is sufficient. A cooperative provider independently revalidates authorization at the effect boundary and records the resulting effect and receipt. Missing, conflicting or stale evidence triggers abstention rather than permission by inference.

## Architecture

```text
LLM agent proposes an action
             │
     Trusted host binds scope
             │
 Budget-aware evidence acquisition
             │
     Pre-execution decision gate
      ┌──────┼──────┬──────────┐
    ALLOW   DENY   HOLD      RECONCILE
      │           / DEFER
 Independent current-state provider check
      │
 Fictional transaction + verified receipt
```

## Selected results

| Research area | Main finding | Evidence and scope |
|---|---|---|
| Minimum sufficient evidence | 2,496 minimum certificates across 10,080 local HTTP acquisitions; 6.03% fewer evidence-response bytes than the strongest fixed comparator at equal high-budget coverage | [Evidence acquisition](studies/evidence-acquisition.md) · finite cooperative snapshot |
| Cross-framework agent integration | Actual Qwen and Llama native-tool experiments retained authorized fictional effects; receipt-driven completion removed repeated calls | [Agent integration](studies/agent-integration.md) · controlled local models |
| Multi-step planning | On a fresh 40-task supported telecom cohort, optimized rules and contextual RL both achieved 40/40; rules used 823 calls versus 845 for RL and 897 for the earlier planner | [Workflow planning](studies/workflow-planning.md) · fixture scope |
| Explicit consent and task utility | Both approved quantities restored MMS in 12/12 new paired cases; $24 vs $48 simulated billing; 24 unapproved refuels blocked before execution | [Consent and utility](studies/consent-and-utility.md) · changed fictional preference; original reward unchanged |
| Learning under uncertainty | Learned evidence scheduling was weaker than the strongest adaptive baseline: 544 vs 597 correctly resolved on 1,080 modeled instances per method | [Learning-based evaluation](studies/learning-based-evaluation.md) · 1,080 actual signed HTTP acquisitions across methods |

Negative results are retained. Initial classifier performance did not transfer reliably to external AgentDojo trajectories, some exact-reference guards restricted legitimate alternatives, and RL did not outperform the strongest deterministic or adaptive baseline. The [research overview](studies/README.md) explains these findings and links the original protocols, results and reproducibility artifacts.

## Run the reference implementation

The [CPU-only telecom reference implementation](prototype/TELECOM.md) runs the optimized deterministic controller with the independent proof gate. It reproduces five frozen simulator fixtures, including four supported service goals and an explicit missing-consent control; a separate optional fictional exact-approval bridge demonstrates reviewed refueling and replay rejection. The [OPA evidence gate](prototype/README.md) demonstrates approved effects, insufficient budget, missing evidence, and revocation after proof acquisition. Together the focused suites passed 47 regression tests. No GPU, paid API, or real user data is required. The [durable authorization broker](runtime_guard/README.md) remains a separate local engineering demo. Follow the [reproduction guide](REPRODUCING.md) for pinned setup and study-specific instructions.

## Repository layout

| Directory | Purpose |
|---|---|
| [prototype/](prototype/) | Runnable deterministic workflow controller, budget-aware evidence gate, consent demo and tests |
| [studies/](studies/) | Research organized by question, with verified outcomes and limitations |
| [experiments/](experiments/) | Manuscript PDF, LaTeX and author-review materials |
| [runtime_guard/](runtime_guard/) | Durable scoped authorization and local gateway demo |
| [archive/](archive/) | Frozen reproducibility artifacts and historical sources |
| [manuscript/](manuscript/) | Original preprint and source for stable citations |

## Scope and limitations

This is a research prototype, not a production security boundary or a guarantee of safe AI agents. Most effects are fictional and local; external benchmarks, model runs, constructed cases and counterfactual approvals are reported separately. The consolidated nine-page [manuscript](experiments/current_paper/current.pdf) incorporates the verified evidence, agent, planning, learning and consent studies. See the [full limitations and trust assumptions](LIMITATIONS.md). The work was developed with AI assistance and requires independent author review before formal submission.
