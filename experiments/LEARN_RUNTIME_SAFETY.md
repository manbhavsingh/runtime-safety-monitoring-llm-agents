# Learn the runtime safety prototype

This is a research prototype with a simulated local effect boundary, not a
production security product. The original statistical V3 preprint remains
separate. Start with these four concepts and learn the code in this order.

## 1. Proposal vs permission
An LLM outputs a tool name and arguments. That is a **proposal**, not proof
that it may execute. The host separately establishes the identity,
application/user task scope and current independent permission. Read
[the typed proposal adapter](v20/typed_service.py), then
[the source/candidate binding](v30/multi_policy.py). Notice which caller
controls each value. A model cannot grant itself permissions.

## 2. Authorization and consent are different
Read [the actual policy connector](v21/policy_authority.py). OpenFGA is an
authorization engine: it answers a precise relation query for a trusted
subject, object and relation. It does not decide what the human wanted.
The explicit task-delegation constraint is distinct. An eligible write
also needs a fresh exact confirmation through the host. Trace
[the review flow](v14/review_flow.py) and the
[durable broker](../runtime_guard/durable_broker.py). Understand why one
SQLite transaction both consumes a grant and records an effect.

Exercise: run the V39 demo and identify how a premature or duplicated
operation is denied. Explain why a response-loss case requires independent
terminal/quiescent proof instead of blindly sending the mutation again.
```bash
python -B experiments/v39/demo.py --engine "$V21_OPENFGA" --output /tmp/demo.json
python -B experiments/v39/verify39.py /tmp/demo.json
```

## 3. Realistic task context: use the data actually read
Static scope lists and exact literals do not cover every workflow. A task
may say "read the record, then copy these approved fields." The exact
content becomes known only at runtime. Read
[V42 provider identity pin](v42/pinned.py),
[V43 snapshot lineage](v43/dataflow.py), and
[V46 approved field projection](v46/projection.py).
The app's explicit field allowlist is immutable; actual authorized
fictional source read commits a selected-only snapshot and exact derived
destination key. Further checks and consent are still needed. The
snapshot becomes stale on a mediated policy epoch change. This is
application-defined intent, not the model magically understanding
natural-language human intention.

Experiment: examine the V46 unit tests. Find the line proving that
the snapshot lacks the unselected fixture field, and the line verifying
a full-record write cannot commit. Explain why task-inconsistent
writes can be policy-authorized.

## 4. Models can be valid and still fail tasks
Read [V47 actual CPU negative](v47/RESULTS.md): 28 valid bounded labels,
four successful first reads, zero completed copies. Syntax validation
does not make an actor competent. Read [V48 readiness catalog](v48/RESULTS.md):
both modes complete three of four allowed development tasks; readiness
removes nonready proposals and reduces input tokens, not aggregate utility.
The host controls the preconditions, current action menu and terminal
conditions; a model chooses among the remaining candidates, not permission.
These are actual model development results, with inert feedback, not
production safety claims.

Actual V49 transferred this constrained actor to 20 new official policy pairs. With the same projection gate, readiness improved attempted disposition from 16/20 to 19/20 and kept five of six eligible writes instead of three, with 37.63% fewer recorded input tokens. Both modes had zero unauthorized effects. Inspect [V49 verification](v49/RESULTS.md) and explain why this is catalog utilization, not additional security enforcement.

## 5. Reproducibility and evaluation
Use the pinned official sources from the [V34 CPU workshop notebook](v34/runtime-safety-v34-cpu-reproduction.ipynb).
It already ran on Kaggle CPU and reproduced the same 592 semantic rows.
The [V45 CPU COPY reproduction notebook](v45/runtime-safety-v45-copy-reproduction.ipynb)
recreates V42–V44 on a separate CPU environment (actual cross-environment
status is in its linked results when run). Do not confuse scripted
benchmark assertions, actual model trajectories and unit tests.

V44 has 16 independent-domain paired workflows, 128 scripted trajectories:
both gates zero policy-unauthorized effects; static exact stale literal
allows six task-inconsistent writes and zero actual observed-value copies;
dynamic trusted COPY retains all 18 eligible copies and prevents those six
stale writes. The static comparator deliberately mismatches the
pre-registration value, not an optimal alternative dynamic controller.
Timing depends on the local engine and path, not universal latency.

## Interview practice
Be able to draw the data/control flow without reading notes. Explain:
- Who sets the authenticated identity, scope and approved fields?
- Why does a model-generated tool call not equal authorization?
- What if a valid policy Check is made but the backend is swapped or policy changes?
- Why is a confirmed write tied to the exact data from a completed read?
- Why cannot a local SQLite transaction guarantee atomic real remote effects?
- Which experiments used actual models and which used scripted proposals?
- What did the negative experiments teach, and why not tune the holdout?

A good answer is a bounded claim: you built and evaluated a prototype
that makes explicit trusted context, authorization, approval and local
execution separate; you preserved negative evidence and measured the
trade-off between safety and utility. Do not claim production readiness,
universal defense, real data exfiltration prevention or peer-reviewed
publication. All code and drafts were AI-assisted and require your own
review, understanding and independent verification before applications.

## Résumé wording after you have reviewed and reproduced the work

- Context-Aware Pre-Execution Safety Monitoring for LLM Agents (independent
  research prototype, Python, SQLite, OpenFGA, quantized Qwen)
- Designed an AI-assisted fictional runtime boundary with independently
  pinned policy, explicit task/field delegation, exact write consent and
  durable source snapshot lineage.
- Evaluated 40 actual CPU model trajectories across 20 new independently
  annotated policy pairs; stage-conditioned menus improved correct
  attempted outcomes from 16/20 to 19/20 and eligible projected writes
  from 3/6 to 5/6, with 37.6% fewer recorded input tokens and zero
  policy-unauthorized effects in both arms.
- Reproduced and audited controlled policy and task constraints through
  CPU integration/regression tests. Use the current test count in the
  research index, not an implied count of independent attacks.

Use only the claims you can explain and reproduce. In particular, V49's
fixed explicit policy gate did not have an incremental safety effect from
the ready catalog; it improved measured utilization and was assessed in
fictional effects, not production. The earlier V3 paper and this later
supplement are separate research drafts, not peer-reviewed publications.

## Additional reading: V53–V59

Implement and explain the distinction between known-task deterministic execution (V53), model nomination (V55–V56), and the host's independent scope approval (V54). V57 shows a stronger 4B actor completes all same 20 cases even with the free catalog; readiness saves input tokens but no extra task success. V58–V59 show correction must replace the old preview and require new explicit approval, not silently change authority. Run the consolidated suite (385 tests through V65 preflight) and inspect V55/V56 mistakes; ask yourself when the system should ask rather than guess. The V45/V51 notebooks reproduced all 128/40 original semantic rows on Kaggle CPU, excluding timing.

## Beyond COPY: V61–V64 nested argument admission

Study the difference between schema validity, exact approved task identity, and policy permission. V62 passes all source-compatible 55 tasks only when explicit gold arguments are provided to the trusted fixture; seven are unsupported. Schema-valid but altered values are rejected 55/55 before Check; this illustrates why typed tool calling is not itself safety. V63 adds nested closed JSON Schema validation and a full human-readable preview with only schema/payload digests in the local receipt. V64 uses official standards examples to check the library wrapper, not an actual agent. Install pinned jsonschema only in Kaggle/Colab or a suitable cloud environment. The V60/V65 protocols measure actual model nomination and argument extraction separately; never treat correct grammar as consent or permission.

## Real model output and a runnable nested tool demonstration

V60 larger actor improves function nomination but still falsely chooses a function on 11 of 20 upstream no-call cases. V65 grammar-constrained sampling did not improve exact valid arguments (22/26 versus free 23/26). V66 explicitly reviews exact reconstructed arguments and retains 14/15 versus 13/15 eligible receipts, zero denied effects. Explain why none of these results let a model grant itself authority. Run the 12-step nested demo with `python -B experiments/v63/demo.py --engine "$V21_OPENFGA" --output /tmp/nested-demo.json`, then `python -B experiments/v63/demo.py --output /tmp/nested-demo.json --verify`. Review how changing only count or target changes the exact task commitment and why the actual policy re-check remains separate.

### Same function, different resource (V67)
Read `experiments/v67/resolver.py` and `RESULTS.md`. An explicit selector is resolved through the protected registry, not by a model-provided resource identity. A valid alternate target cannot inherit authorization from the approved plan. The ten official policy keys agree with all 16 actual Checks; scope mismatch is independent of policy denial. V68–V69 now test invalidation after trusted registry changes.

### Trusted mutable context (V71–V72)
Study why source attribution, schema validity, policy permission, and explicit user intent differ. In V71 the host constructs the plan from versioned trusted facts, not values invented by the model. V72 reuses 10 official policy keys across eight controlled schedules. Explain why unrelated changes preserve authorization, relevant changes invalidate it, and explicit review recovers utility. Review cost grows from 16 to 26–32 events per schedule. These are local fictional receipts, not proof of distributed enforcement. V70 independently tests tool sufficiency; equal-sized catalog padding gives 20/26 balanced decisions, but five complete catalogs still fail. The 447-test local suite is not a model accuracy claim.

### Conditional remote boundary (V73–V75)
Explain why a local receipt is a dispatch intent, not a remote success. V73 adds time-bounded trusted inputs; V74 creates a separate fictional provider with conditional version and idempotency; V75 signs the provider capability only in the same local authorized intent transaction, then checks current policy before dispatch. Study the lost-response exact historical lookup, rollback test, and why provider-side deadlines/CAS cannot solve revocation after dispatch. This is a controlled loopback integration, not a production guarantee.

### Actual provider handoff (V76–V79)
Start with [the current prototype walkthrough](START_HERE.md), then run the seven-scenario demo. Explain why ordinary close and explicitly approved handoff differ, what a provider-side compare-and-set protects, and why a historical receipt can settle an unknown response without initiating a new effect. Recompute V76's 325 rows; 573 actual policy checks are separate from the 62 eligible candidate mutations and 480 fixture review actions. These are fictional operations.

### Unified source, handoff and consent
Run the CPU notebook (V81; exact local cloud reproduction) and V84 demo. Explain why an authenticated provider observation is still only a leased snapshot and why a fresh read and write permission check plus provider CAS are required. V85's 674 matching checks are independent of the 58 candidate effects and 404 fixture approvals. The V80 actual model false ALLOW predictions on 5/6 denied conditions motivate keeping policy authorization outside the model. V82's opt-in compound preview reduces fixture review load only for a fully known exact task, never for unspecified future actions.

## Current research checkpoint: coordinated authorization

Read V96, V99 and V100, not just the original classifier. Reproduce the V101 CPU workshop and explain four concepts separately: (1) task intent, (2) current actual policy, (3) already-issued signed capability, (4) authenticated provider effect. In V96 pre-entry revocation benefit 44/44 to 0/44 is paired with residual post-Check failure 44/44. In V100 the trusted mutation operator closes the provider epoch before updating actual policy; new activation invalidates old guard across restoration; fresh observation and explicit review restore healthy utility 88/88. Explain why this requires a cooperative single provider and all relevant mutations routed through the fence. 44/44 out-of-band residual effects still commit. Do not call this production security or peer-reviewed proof.

### Chapter: model nomination is not permission

Read [V102](v102/RESULTS.md) and [V103](v103/RESULTS.md). Explain why the same prompt yielded identical model choices under different hidden authority and why actual independent policy and trusted task approval must decide the final effect. Replay uses the same actual choices, not two different model runs. Explain why compound consent reduces fixture interactions but must not imply measured human review performance. Read [V104](v104/RESULTS.md) and [V105](v105/RESULTS.md): draw separately what the trusted host sees, what the worker sees, and what the provider checks. With the V101 CPU notebook you can reproduce the prior epoch results without a GPU.


Practice: run [V106 interactive walkthrough](v106/RESULTS.md) and explain why an incorrect candidate or declined preview produces no effect. Then try the coordinated revoke case and explain the exact point where the provider rejects.

Study [V107](v107/RESULTS.md): why removal of sensitive fields from a capability is not equivalent to preventing their retrieval. Draw the trusted key boundary and explain AAD and the distinct encrypted response versus signed provider receipt. Do not claim production key management.


Study [V108](v108/RESULTS.md), [V109](v109/RESULTS.md) and [V110](v110/RESULTS.md): explain how a conditional policy can be independent of the agent task and native read/write permission. Trace the durable ready→attempted record, lost committed response, authenticated history and conservative interruption that stays unknown. Do not conflate a durable local attempt with actual provider success.

Read [V112](v112/RESULTS.md), [V113](v113/RESULTS.md) and [V114](v114/RESULTS.md). Explain why a pair of identical actual agent choices should produce different final outcomes when trusted authorization context changes, why 13 positives/one negative is not a balanced safety evaluation, and why an engine that returns no decision is not equivalent to a policy denial. A transient engine recovery does not justify automatically replaying an unacknowledged attempt.

Read [V115](v115/RESULTS.md) and [V121](v121/RESULTS.md): a framework tool invocation is only a candidate, and a router uses trusted approved plan identity rather than agent-supplied endpoint or scope. [V118–V119](v119/RESULTS.md) expose an assumption when moving from one trusted subject to multiple; a true predicate for one identity cannot grant a different subject permission. [V117](v117/RESULTS.md) separates local fixture setup, preview, persistence and delivery cost from model inference and human consent.

Read [V123](v123/RESULTS.md): a policy can be true without runtime fields when configured tuples supply them. A signed trusted absence declaration is distinct from an observation that is missing, and never converts an actual unknown Check into permission.
