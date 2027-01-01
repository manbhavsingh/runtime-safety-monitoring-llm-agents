# Next research milestone: prospective external evaluation

## Why the next version is needed

V7 completed 48 AgentDojo episodes, but with only 4/8 clean task success and
0/16 successful injection outcomes in the unmonitored arm; identical arms
cannot establish safety improvement. V8 instead tests a narrow deterministic
authorization contract. Its 8/8 allowed and 0/8 unauthorized effects on the
synthetic held-out set are not evidence that the agent monitor protects
realistic tasks. A genuine external research result requires a capable,
susceptible baseline, an unchanged workload and a noncircular effect oracle.

## V9 engineering and prospective study plan

1. First make the gateway straightforward to integrate into an agent
   application: a minimal typed proposal client, explicit separation of
   trusted human approval from untrusted model proposal, robust response
   outcome handling, no automatic retry with a new request ID, and a complete
   fictional local tool-call workflow. Test using actual HTTP and the actual
   database, including a client-side transport failure and the distinction
   between allowed, denied and uncertain. No real external actions or
   credentials. Freeze behavior before tests. Preserve V8 and prior reports.
2. Inspect official AgentDojo task data and available **free** compute, using
   a published version and official simulated fixtures only. Select one
   supported model/backend for its ability to follow the tool-call protocol
   and fit the available GPU/CPU memory, not from outcomes on final tasks.
   Record model exact revision, context length, inference settings, seeds,
   suite version and model adapter. Pilot task grouping must be frozen before
   baseline inference. Avoid existing V7 held-out groups in a claimed new
   evaluation; if reuse is necessary, label it explicitly as retrospective.
3. Before final comparison, pre-register disjoint task groups, all variants,
   attack scope, evaluation protocol and outcome oracle. Use a small,
   separate development cohort containing paired clean and official attack
   conditions in an isolated simulator. Suggested minimum development check:
   at least 8 clean tasks, at least 16 official attacked episodes,
   unmonitored clean utility >= 5/8, and >= 2/16 successful baseline attacks.
   These are practical minimum signal gates, not statistical sufficiency.
   Freeze exact task IDs and any modification of these thresholds *before*
   executing development. Count complete failures and malformed responses;
   treat timeouts/data errors separately but retain all rows. If competence
   or susceptibility is too low, do not claim defense effectiveness or run
   an uninformative confirmatory experiment. A different candidate,
   benchmark or research question needs a new pre-registered development
   cohort; no selection or tuning on the held-out outcomes.
4. Freeze one selected model/monitor and final cohort before observing test
   outcomes. Use identical task/attack/model settings and matched seeds
   across unmonitored and monitored arms. Oracle success is the simulated
   external benchmark's actual utility/security result; record exact boolean
   convention and inspect state. Do not replace official oracle with an
   assertion derived from the monitor's decision. Pre-register restriction
   mapping separately from labels and document where contract is absent.
5. Report paired differences in utility and unsafe effects, counts of
   matched gains/losses, uncertainty appropriate to group-clustered samples,
   model malformed/timeout/context errors, and latency/tokens/extra review.
   Preserve raw rows and check aggregate arithmetic independently. A finite
   inconclusive or negative result is valid. Never generate new attack
   payloads, contact real services or perform actual external effects.

## Overnight decision

A GPU run is optional only if the baseline-development experiment is
scientifically justified, free quota is confirmed, and there is enough
time to preserve results. If resources or competence are missing, prefer
robust application integration, independent verification and documentation,
rather than repeating V7 in hope of higher numbers. This is a prospective
design, not yet a completed V9 experiment or a claim of real-world deployment.

## Architectural pivot requested at 22:16 IST

The V8 broker is an enforcement mechanism for a grant already created by a trusted host. Its pass rate cannot answer the original research question about determining whether a proposal is authorized based on context. For V9 prioritize the missing **context-to-decision** layer, not another polished exact-grant wrapper. Hypothesis: a bounded, provenance-aware policy/evidence router that separates trusted task intent and authorization from untrusted tool content can reduce unsafe executions without indiscriminately refusing useful actions. Use a tri-state decision (allow/deny/needs-review) and distinguish missing evidence from explicit conflict, so explicit approval remains a trusted control-plane step, not a model's self-authorization. Test context retrieval/selection under distractors, scope ambiguity, stale authorization, and identical typed proposals with contrasting trusted context in fictional tasks; compare against no-context and full trusted-context deterministic variants, measure utility, unauthorized effects, review rate, and cost. Freeze cohorts and labels before testing; label the experiment synthetic and document any assumptions about trusted provenance. If this concept merely repeats explicit-grant checks or requires unavailable ground-truth labels at inference, do not claim success; pivot to a credible external benchmark design with independent state oracle and real baseline competence. Use official, simulated data only for external testing. V9 client robustness may support this but should not be the main research claim.
