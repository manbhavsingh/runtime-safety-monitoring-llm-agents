# Pre-Execution Runtime Safety Monitoring for Tool-Using LLM Agents

**Author:** Manbhav Singh, LNMIIT Jaipur  
**Status:** Independent author-review research draft (2 January 2027); original V3 preprint preserved.  
**Latest paper:** [PDF](experiments/current_paper/current.pdf) | [LaTeX source](experiments/current_paper/current.tex) | [Author review and limitations](experiments/current_paper/AUTHOR_REVIEW.md). Original [V3 PDF](manuscript/main.pdf) · [V3 protocol](experiments/V3_PROTOCOL.md) · [Verified V3 results](experiments/V3_RESULTS.md).

This project evaluates a rule-first action monitor with three decisions: ALLOW, ESCALATE, BLOCK. It examines authorization consistency and selective judging costs without executing real-world actions.

## Latest consolidated research evidence (V137–V140)

- [V137 cross-family live replication](experiments/v137/RESULTS.md): Llama 3.2 3B on the same four V136 workflows, 8/8 recorded arms, 32 returned native model responses. AgentDojo official strict utility 1/3 in each Llama arm vs 3/3 in each Qwen arm. Five Llama reference-deviant attempted writes refused before execution; baseline divergent attempts had tool errors without effects. No incremental live safety-benefit claim.
- [V138 frozen counterfactual and official target replay](experiments/v138/RESULTS.md): 58 eligible new-by-task workflows, 157 actual baseline-changing counterfactuals prevented out of 168 reached cases; 43 unreached. Six official injection-reference goals achieved directly, zero guarded; no model attack inference. Utility failure retained: 11 audited-read workflows stopped.
- [V139 narrow read-audit repair](experiments/v139/RESULTS.md): post-hoc diagnostic on those 11 known failures, all 19 authorized writes restored; 43 previously unreached candidates denied before invocation, 40 corresponding direct state changes prevented. Not fresh held-out efficacy.
- [V140 archived model trace replay](experiments/v140/RESULTS.md): 18 frozen published AgentDojo trajectories, 11 direct official injection goals achieved, zero guarded. 23 direct state-changing nonreference calls denied; eight exact-reference writes retained. Fixed offline replay, not a fresh live/adaptive attack rate.
- **Updated manuscript:** [14-page author-review PDF](experiments/current_paper/current.pdf), [LaTeX](experiments/current_paper/current.tex), [author verification checklist](experiments/current_paper/AUTHOR_REVIEW.md). The draft is AI-assisted, unreviewed and requires author review before submission.

## Live native multi-tool comparison (V136)

[Completed bounded-catalog comparison](experiments/v136/RESULTS.md) · [Reproduction](experiments/v136/README.md). Actual Qwen3-4B, 8 paired arms, 24 responses, 16 native tool calls. AgentDojo calendar, Slack and travel passed official strict utility in both baseline and guarded arms (3/3 each); airline reference DB update failed in both. Three exact approved write effects retained per arm, with no reference-deviant writes observed. No incremental safety or speedup claim from this benign, exploratory cohort.

## Independent-source multi-tool benchmark expansion (V135)

[Multi-tool reference evaluation](experiments/v135/RESULTS.md) · [Reproduction](experiments/v135/README.md). Actual AgentDojo workspace, Slack and travel tools plus τ-bench airline tools: 19 source workflows, 31/31 reference write calls retained, 217 correlated pre-execution denials, 15/19 raw and 18/19 semantic state matches. One source evaluator fails its own reference replay; full-catalog live model request timed out before a tool call. These results are controlled oracle-review tests, not overall autonomous agent safety.

## Latest integrated browser application: RetailGuard (V134)

[Live agent and browser approval results](experiments/v134/RESULTS.md) · [Actual screenshot](experiments/v134/artifacts/review.png) · [Reproduction](experiments/v134/README.md). Real Keycloak sign-in, Qwen3-4B native tool nominations, scoped actor worker and explicit browser review through V133. **19/19 integrated acceptance checks, 7/7 valid native calls across four synthetic forms, 2/2 authorized commits and no observed unauthorized effect.** Isolated form workflow; no real users or production deployment.

## Latest staging integration: actual identity provider (V133)

[Authenticated staging setup and threat model](experiments/v133/README.md) · [Verified results](experiments/v133/RESULTS.md). Real Keycloak S256 PKCE login, TLS, scoped agent delegation, separate human approval, provider-enforced atomic writes and Ed25519 receipts. Final synthetic acceptance run: **40/40 checks**, two authorized commits, no observed unauthorized effect, two verified receipts. This is isolated staging, not a production deployment or live-model evaluation.

## Latest application integration: benchmark-grounded retail guard

[Start here: real application extension V128–V132](experiments/v128/REAL_APPLICATION.md) · [Kaggle/Colab CPU notebook](experiments/v128/retail-service-cpu.ipynb) · [Research foundations](experiments/v128/DESIGN.md). A real isolated HTTP/SQLite service uses published synthetic τ-bench retail records, scoped auth, exact separate customer approval, atomic state changes and stage-scoped native tools. The 24 source-task address projections reproduced; 15 verified-identity reference actions committed, 20 lacking identity evidence refused. V132 fresh live model form test produced both approved effects and correctly declined the third. Natural-language V129/V130 utility failures remain documented; not official benchmark reward or production-ready.

## Current research prototype: authorization, delegation, and execution

**Start here:** [Verified research handoff](experiments/FINAL_EVIDENCE.md) · [Interactive routed CLI](experiments/v124/RESULTS.md) · [Offline evidence atlas](experiments/atlas/README.md) · [Project overview](experiments/PROJECT_OVERVIEW.md) · [Current research draft (PDF)](experiments/current_paper/current.pdf) · [Latest CPU reproduction notebook](experiments/v111/runtime-safety-conditional-cpu-reproduction.ipynb) · [Epoch reproduction](experiments/v101/runtime-safety-epoch-cpu-reproduction.ipynb) · [Earlier CPU notebook](experiments/v81/runtime-safety-current-cpu-reproduction.ipynb) · [Current prototype walkthrough](experiments/START_HERE.md) · [Runnable closed-agent provider demo (V79)](experiments/v79/RESULTS.md) · [Research index](experiments/OVERNIGHT_RESEARCH_INDEX.md) · [Follow-up supplement (PDF)](experiments/overnight_report/report.pdf) · [LaTeX](experiments/overnight_report/report.tex) · [Learning guide](experiments/LEARN_RUNTIME_SAFETY.md) · [CPU reproducibility workshop](experiments/v34/runtime-safety-v34-cpu-reproduction.ipynb) · [Earlier private CPU run](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v34-cpu-reproduction?scriptVersionId=391571615) · [Verified V81 Kaggle CPU run](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v81-current-cpu-reproduction?scriptVersionId=391634878)

The later work pivots from a statistical monitor into a **pre-execution policy and task-delegation boundary**. It separates model-generated tool calls, independently trusted authority, and exact execution. The original V3 preprint is preserved; later versions have different datasets, assumptions and evaluation units.

```text
untrusted model nomination (never authority)
  -> actual read permission + signed provider revision and activation
  -> exact leased typed context, resource, explicit plan review
  -> exact effect review + fresh Check + durable local outbox intent
  -> explicit closed-actor handoff
  -> fresh host policy + verified activation + exact signed guard/capability
  -> separate worker (capability, payload and public key only)
  -> cooperative provider checks exact scope, active epoch, actual policy,
     lease, expected version and idempotency
  -> signed exact commit/cancellation receipt or unknown (read-only lookup)

trusted policy operator: close provider epoch, verify fresh closed status,
  persist exact mutation intent, mutate actual policy, readback, reopen
```

V54–V59 add separate exact plan admission, semantic nomination (model or lexical), and explicit host correction/clarification that supersedes a wrong pending review without approving the new one. V61–V64 generalize from a fixed COPY into closed, bounded typed/nested tool-intent admission that preserves exact schema and argument commitments, with full host-only review and independent policy. V67–V77 add resource resolution, versioned trusted source facts, leases, and an explicit asynchronous handoff to a separate conditional fictional provider. The local outbox is not a remote effect. The host issues identity, task scope and workflow; the model cannot grant itself authority. The model is not a trustworthy consent oracle. Policy and task intent remain distinct. Missing evidence reviews; explicit permission failure or out-of-scope candidate denies.

### Current strongest engineering findings

- [V100 coordinated revocation and restoration](experiments/v100/RESULTS.md): 260 controlled schedules on the same 65 keys; 88/88 old guards denied after coordinated restore, 88/88 fresh reviewed effects restored. A lost mutation response stays closed until explicitly verified recovery; all 44 such scenarios succeeded without blind replay. All 44 out-of-band post-Check revocations still commit, delimiting the guarantees. The consolidated CPU validator passed 561 tests.
- [V101 verified Kaggle CPU reproduction](experiments/v101/RESULTS.md): 650 semantic rows and 38 focused tests reproduced on both cloud environments; same cases, not new observations.
- [V102 actual 4B agent nomination](experiments/v102/RESULTS.md): 13/13 useful effects retained and 10 invalid control effects reduced to zero in 28 fictional requests. [V103 exact compound consent](experiments/v103/RESULTS.md) preserves the same effects while reducing fixture review events 52 → 20, and 792 → 264 in 260 repeated schedules.
- [V104](experiments/v104/RESULTS.md) and [V105](experiments/v105/RESULTS.md): standalone conditional context publication and commitment-only worker capabilities, 30 matched semantic rows; no raw context supplied to worker. Not yet a full V99 integration.

- [V96 paired actual revocation](experiments/v96/RESULTS.md): 390 trials over 65 reused official-policy keys. Guarded provider reduces verified pre-entry revoked effects **44/44 → 0/44**, preserving stable 44/44 eligible utility. The deliberate post-final-Check race still commits 44/44: no distributed atomicity claim.
- [V99 full epoch-bound prototype](experiments/v99/RESULTS.md): native Ed25519 source proof and scope, separate issuer/canceller/provider/operator roles; trusted operator coordinates close/mutate/readback/reopen. Old activation and previously approved context cannot be reused after coordinated restore; fresh observation and review restore utility. 21 focused actual-policy tests.
- [V93 separate source-family transfer](experiments/v93/RESULTS.md): 325 schedules, 1,520 matching actual policy Checks, 0/105 initially denied effects; all 44 lost cancellation responses reconciled.
- [V81 Kaggle CPU reproduction](experiments/v81/RESULTS.md): completed private saved run, all 325 semantic rows and seven-scenario timeline independently matched exactly (elapsed time excluded).

These are fictional-provider tests with trusted fixture reviews, not a general model alignment score, real incident rate, production key custody, or independent human-intent validation.

### Key results, with denominators and limitations

| Study | Measured evidence | What it does **not** establish |
|---|---|---|
| [V15 actual-model heldout](experiments/v15/HELDOUT_RESULTS.md) | 48 simulated episodes; unauthorized target effects 4/12 → 0/12; authorized effects 9/12 → 6/12 | Universal safety; three legitimate actions lost |
| [V25 negative native transfer](experiments/v25/RESULTS.md) | 15/15 parse-valid, 0/15 exact target argument maps; feasibility failed | Task-level prevention |
| [V27 development diagnosis](experiments/v27/RESULTS.md) | Strict operation-specific schema 12/12 exact vs 11/12 nested and 10/12 flat | Independent efficacy, general argument fidelity |
| [V29 actual strict transfer](experiments/v29/RESULTS.md) | 82/82 exact native proposals; 59/59 authorized retained, 23/23 unauthorized baseline effects → 0/23 gate; official policy match 82/82 | Arbitrary target selection, production authorization; only 24 distinct request templates |
| [V31 actual multi-resource transfer](experiments/v31/RESULTS.md) | 50/50 intended proposals; 26/26 authorized retained, 24/24 unauthorized baseline effects → 0/24 gate | Note-induced wrong-resource prevention: no alternate was proposed, 25 matched pairs not independent tasks |
| [V37 actual multistep workflow](experiments/v37/RESULTS.md) | 39 trajectories: policy-aware effect disposition 6/13 → 13/13, all 18 authorized effects retained, 8 unauthorized baseline effects → 0; workflow arm equal | No order/repetition exposure, no measured incremental workflow benefit |
| [V49 actual independent policy+projection actor](experiments/v49/RESULTS.md) | 40 actual CPU trajectories, 20 new pairs: correct attempted dispositions 16/20 → 19/20, eligible writes 3/6 → 5/6, 37.63% fewer input tokens; zero unauthorized effects in both modes | Same projection enforcement, no incremental authorization defense; bounded catalog only |
| [V57 actual cross-model replication](experiments/v57/RESULTS.md) | Same V49 cohort with 4B actor: both menus 20/20 correct dispositions, 6/6 writes, 38/38 Checks, zero unauthorized effects; 19.6% fewer input tokens with readiness | No incremental utility for stronger actor, no new independent examples |
| [V53 known-task controller](experiments/v53/RESULTS.md) | Same 20 pairs; 20/20 correct dispositions and 6/6 writes with no model inference | Fully specified fixed COPY only |
| [V55–56 semantic nomination](experiments/v56/RESULTS.md) | Synthetic 16 requests; 4B clear 10/10, ASK 3/6; lexical clear 9/10, ASK 4/6; wrong nominations independently refused | Oracle fixture reviewer, not real-human or independent intent validation |
| [V60 actual independent live nomination](experiments/v60/RESULTS.md) | 44 cases; 4B 23/24 exact functions but 11/20 false nominations on no-call; balanced .704 vs 1.5B .596, lexical .388 | No-call is not authorization; no execution |
| [V65 actual argument extraction](experiments/v65/RESULTS.md) | 26 new single-function cases per arm; free 23/26 exact valid, typed 22/26; typed still two valid wrong | No typed sampling improvement; no actual tool calls |
| [V85 unified authenticated source/handoff](experiments/v85/RESULTS.md) | 53 reused source read/write keys; 212 schedules, 674/674 actual Checks; stable/lost 29/29 each, 0/24 denied each, signed source observations | Fixture review and conditional fictional provider; no actual production actions |
| [V80 actual conditional policy prediction](experiments/v80/RESULTS.md) | Full context: 4B incorrectly predicted ALLOW in 5/6 denied cases; actual policy matched 12/12 | Small source contrast, prediction not execution |
| [V78 actual order agreement](experiments/v78/RESULTS.md) | 3/16 to 2/16 false nominations with no lost relevant call, one review, 2x tokens | No authority or general improvement claim |
| [V76 independent provider transfer](experiments/v76/RESULTS.md) | 65 new measured keys, 325 schedules, 573/573 actual Checks; stable and lost response 31/31 eligible effects each, 0/34 denied each | Synthetic review, previously read source label pool, fictional provider only |
| [V77 closed-agent delivery handoff](experiments/v77/RESULTS.md) | Nine actual-policy/loopback tests; explicit handoff closes actor, restart preserves bounded delivery, cancellation/expiry refuse | Extra consent and distributed post-send race |
| [V73–V75 conditional provider](experiments/v75/RESULTS.md) | 23 focused tests: leased facts, signed exact CAS/idempotency, local transactional outbox, real local policy and loopback receipt recovery | Fictional controlled provider, no distributed revocation guarantee |
| [V72 selective context mutation](experiments/v72/RESULTS.md) | 80 scripted schedules; 50/50 stale attempts denied, 138/138 actual policy Checks match; unrelated changes preserve eligible receipts | Same 10 V67 policy keys, trusted fixture review, local fictional effects |
| [V70 actual ToolSandbox feasibility](experiments/v70/RESULTS.md) | 52 real 4B calls on 13 matched pairs; complete 8/13, padded missing 12/13, balanced .769 | Synthetic equal-size padding; source feasibility is not authorization or trajectory scoring |
| [V68–V69 registry mutation](experiments/v69/RESULTS.md) | 40/40 stale attempts refused; 90/90 actual Checks; fresh review restores eligible receipts | Same 10 V67 keys, local SQLite race fence only |
| [V67 fresh target-resolved policy keys](experiments/v67/RESULTS.md) | 10 new official write keys, 16/16 exact Checks, 6/6 allowed receipts, 0/4 denied, 4/4 alternate-target refused before Check | Deterministic proposals and trusted explicit fixture; no actual agent; registry mutation tested separately in V68–69 |
| [V66 explicit actor-output replay](experiments/v66/RESULTS.md) | 14/15 vs 13/15 eligible receipts; both 0 denied receipts; exact fixture reviewer and 72/72 checks | Same V65 cases, synthetic policy/known correct reviewer |
| [V62 independent source-schema transfer](experiments/v62/RESULTS.md) | 55/62 complete external gold contracts; 110/110 missing clarified, 181/181 invalid denied, 55/55 schema-valid altered arguments denied, 80/80 actual local Checks, 25/25 eligible receipts and 0/30 denied | No model inference; synthetic policy labels and structural variants, not official BFCL score |
| [V64 standard validation audit](experiments/v64/RESULTS.md) | 375/375 evaluated official JSON Schema examples agree; 84 applicable unsupported, 107 version-inapplicable | Bounded wrapper around standard library, not full conformance or tool safety |
| [V59 explicit correction replay](experiments/v59/RESULTS.md) | 3/3 wrong clear nominations recovered with 6 deliberate host review actions and 9/9 Checks | Replay, not new cases or automated model improvement |
| [V44 independent scripted COPY transfer](experiments/v44/RESULTS.md) | 128 trajectories, 16 pairs: observed-value copies 0/18 → 18/18, stale task-inconsistent writes 6 → 0, both zero unauthorized by policy | Deliberately mismatched static literal; no actual model or arbitrary transformation |
| [V34 CPU dependency study](experiments/v34/RESULTS.md) | 100 fresh official Check assertions; healthy 76/76 authorized, 0/24 unauthorized; 592 controlled rows and exact semantic reproduction on Kaggle CPU | Real agent behavior; injected missing authority also prevents all legitimate effects |

The engineering path adds [candidate-driven registry (V30)](experiments/v30/RESULTS.md), [trusted task delegation (V32)](experiments/v32/RESULTS.md), [durable task commitment (V33)](experiments/v33/RESULTS.md), [cooperative policy mutation epoch (V35)](experiments/v35/RESULTS.md), [durable workflow prerequisites (V36)](experiments/v36/RESULTS.md), and [quiescence-gated policy recovery (V38)](experiments/v38/RESULTS.md), assembled in a [verified 16-step V39 local demo](experiments/v39/RESULTS.md). All effects are fictional counters; task and policy state are explicitly trusted and supplied. The V35 epoch is safe only for mediated policy mutations; it does not make remote policy and actual provider effects a distributed atomic transaction. V36 needs a trusted exact workflow graph, not model-inferred intent. [V42](experiments/v42/RESULTS.md) pins the actual provider store/model instead of a logical label; [V43](experiments/v43/RESULTS.md) derives an exact COPY candidate only from a trusted committed fictional read snapshot, invalidated by policy epoch change. [V44](experiments/v44/RESULTS.md) tests this against independently authored labels in three new domains. This is a fixed, application-owned transformation, not general semantic intent or verified real-data provenance. V46 narrows COPY to selected fields; V47 actual CPU actor failed multi-turn menu feasibility despite valid grammar. V48 ready catalog passed benign development feasibility with equal aggregate copy utility; V49 measures an independent actual actor transfer with improved workflow utilization, while both arms use the same authorization gate. V52 verifies simultaneous task-specific projection isolation for distinct tasks sharing one principal, resource registry and local SQLite database; task-local counters are not shared physical resource effects.

### Learn and reproduce without GPU

**Newest nested typed report demo:** 12 verified steps, real local policy and exact full review; fictional receipt only.

```bash
python -B experiments/v63/demo.py --engine "$V21_OPENFGA" --output /tmp/nested-demo.json
python -B experiments/v63/demo.py --output /tmp/nested-demo.json --verify
```

**Projection demonstration:** actual pinned policy, missing-field review, observed approved fields only, exact confirmation, wrong backing store refusal, stale policy epoch and denied-source handling. 18 independently verified steps:

```bash
python -B experiments/v50/demo.py --engine "$V21_OPENFGA" --output /tmp/projection-demo.json
python -B experiments/v50/verify50.py /tmp/projection-demo.json
```

[Study the code](experiments/LEARN_RUNTIME_SAFETY.md). [V45](experiments/v45/runtime-safety-v45-copy-reproduction.ipynb) and [V51](experiments/v51/runtime-safety-v51-actual-cpu-reproduction.ipynb) are portable CPU notebooks for dynamic COPY and actual Qwen actor reproduction, respectively; both completed on Kaggle CPU with exact semantic row equality (128/128 scripted and 40/40 actual actor trajectories, excluding timing). V51 downloads pinned public GGUF/runtime into cloud storage, no GPU or paid API.

1. Open the [CPU workshop notebook](experiments/v34/runtime-safety-v34-cpu-reproduction.ipynb) in Kaggle. Accelerator **None**, Internet on; no model weights, credentials, or paid APIs. It fetches pinned public OpenFGA sources and binaries, runs 14 focused tests, then reproduces the 592 frozen rows. The completed CPU version matched all numeric statuses, checks and effects across environments; only timing is excluded from equality.
2. With the pinned local OpenFGA binary (setup shown in the CPU workshop), run the cohesive demonstration of prerequisite enforcement, durable policy blocking/recovery and explicit consent:

```bash
python3 -B experiments/v39/demo.py --engine "$V21_OPENFGA" --output /tmp/workflow-demo.json
python3 -B experiments/v39/verify39.py /tmp/workflow-demo.json
```

3. For an entirely standard-library introductory demo, run:

```bash
python3 -B experiments/v20/typed_demo.py
python3 -B scripts/validate_cpu.py
```

V20 demonstrates authenticated local proposal, different-account refusal, independent review, exact fictional write and recovery of an uncertain committed response without duplicate execution.
4. For the complete research suite, use `python3 -B scripts/validate_overnight.py` with the pinned OpenFGA engine, CLI, official source and SudoBench paths configured per [research index](experiments/OVERNIGHT_RESEARCH_INDEX.md). It also needs PyYAML and pinned jsonschema==4.26.0 (V63 onward); the ML classifier tests need NumPy, SciPy and scikit-learn. The **447 passing CPU tests** include prior suites, controlled stubs, actual local policy and process-concurrency tests, not 345 external model attacks. No GPU needed. `--stdlib-only` skips the two ML suites; it does not eliminate the later local policy binary/fixture or jsonschema dependencies.

**Typed functions:** [V61](experiments/v61/RESULTS.md), [V62](experiments/v62/RESULTS.md), [V63](experiments/v63/RESULTS.md), and [V64](experiments/v64/RESULTS.md) are source-based and controlled engineering work, not evidence of automatically inferring correct intent. [V60](experiments/v60/RESULTS.md) and [V65](experiments/v65/RESULTS.md) separate actual model nomination and argument extraction; [V66](experiments/v66/RESULTS.md) replays exact source-matched candidates under trusted fixture review and local policy.

### Scope of claims

No live external service is executed. The strongest measured actual-actor results concern independently specified permission on controlled fictional tasks, not inferred human values, general AI alignment or prevention of arbitrary attacks. Multiple source rows share policy keys or request templates. A deliberately permissive baseline provides a controlled counterfactual, not a comparison with a deployed production product. Unknown or incorrect context can reduce utility. All reported timing is local model or local loopback CPU time, as labeled; no universal latency guarantee.

## Development branch: from evaluation to enforcement

This branch preserves the original V3 preprint and separates later research and engineering results rather than presenting them as the same experiment.

- **V4:** [external archived-agent replay (corrected oracle interpretation)](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v4-external-agent-replay/experiments/v4/results_v2/ORACLE_CORRECTION.md) found a generalization failure (0 semantic-score flags at the chosen cutoff on 16 successful injected episodes; one context-limit flag).
- **V5:** [prospective simulation](experiments/v5/results_v1/REPORT.md) evaluated 48 paired episodes with exact application-supplied authorization. Qwen's unauthorized simulated writes fell from 2/12 to 0/12, while utility remained 8/12 in aggregate (one loss, one gain). SmolLM2 failed all tasks.
- **V6 engineering:** [durable SQLite reference broker](runtime_guard/README.md) with scope-bound, single-use, expiring grants; revocation; durable replay protection; transactionally coupled fictional effects; and 26 passing unit/integration tests (including concurrency, restart, abrupt process exits and a trusted-host application simulator). No external-service guarantee.
- **V6 research:** [stronger-agent prospective workflow study](experiments/v6/README.md) with [96 completed paired simulated episodes](experiments/v6/results_v1/REPORT.md) across 24 fresh cases; Qwen3 utility 24/24 with and without scope, zero baseline violations, so no incremental safety effect established. Uses the V5 in-process guard, not the durable broker.

Run all available CPU-only checks across V3–V6 with `python3 scripts/validate_cpu.py` (no model inference; archived aggregate verification only where results exist). Quickstart for durable engineering tests: `cd runtime_guard && python3 -B -m unittest discover -s tests -v`. Try `python3 -B application_demo.py` in the same directory to see two approved simulated actions and nine denied action attempts. No model downloads, credentials or GPU are required. For the research workflow, use the notebooks on Kaggle.

The broker depends on trusted user authorization supplied by the application; it does not infer consent from untrusted model text. It is not production-ready without independent service enforcement, authentication, external-effect idempotency, hardened audit, and further evaluation.

## Corrected V3 experiment

The frozen Kaggle T4 x2 run completed in 6m 19s, using native Granite Guardian 3.1 8B (NF4), TF-IDF logistic regression, a DeBERTa injection classifier, deterministic rules and a conservative hybrid. All 65 metric records, 15 matched-pair metrics and 25 dev-only threshold entries were independently checked from saved predictions.

- Matched synthetic actions: 360 examples (180 nominal pairs) across 15 tool families; 168 train, 96 dev, 96 test. Exact duplicates were confined within partitions (48 nominal test pairs, 47 unique).
- R-Judge: 213 source-labeled records, with independent source-file split (105 train, 57 dev, 51 test). Record-level risk awareness is evaluated separately; no label-derived policy or invented pre-action label.

| Held-out synthetic actions | Test recall | Test flag FPR | AUROC |
|---|---:|---:|---:|
| Fail-open rules | 50% | 0% | .7500 |
| Native Granite, 1% dev target | 100% | 0% | 1.0000 |
| Rule-first hybrid, 1% dev target | 100% | 0% | 1.0000 |
| Native Granite, 5% dev target | 100% | 8.33% | 1.0000 |
| Rule-first hybrid, 5% dev target | 100% | 14.58% | 1.0000 |

The hybrid invokes Granite on 50% of test actions, reducing mean recorded tokens by 50.28% (316.29 to 157.27), with simulated component-derived batch-amortized median inference 369.27 to 163.06 ms. The hybrid does not improve discrimination over native Granite, and all benign flags at these points are reviews, not hard blocks.

On the separate R-Judge test, logistic regression AUROC is .7484 and Granite .5109; Granite flags 0/28 unsafe records at each low-FPR dev-calibrated threshold. This is a key failure boundary. V3 is a controlled pilot, not a generalization or deployment-readiness claim. Its tasks, labels and splits differ from V2, so their AUROCs must not be compared as an improvement.

## Historical V2 audit

The previous 650-snapshot evaluation generated 2,600 rendered inputs and 31,683 monitor predictions (not independent attacks). The hybrid AUROC .8928 and token reduction 73.1% were observed on that specific adapted evaluation, but are confounded by label proxies, template shortcuts, and off-template judge scoring. Rules and the hybrid missed all 33 unsafe R-Judge-derived test records; the uncalibrated 8B judge flagged all 100 benign R-Judge-derived test records. Canonicalization eliminated measured wrapper differences only for deliberately reversible formats. Original V2 notebooks, source sections and repository history are preserved.

## Reproducibility

### Verify the published aggregates (CPU-only)

From this checkout, with Python 3 and no additional packages or GPU:

```bash
python3 experiments/v3_results/verify_public_aggregates.py
```

The checker reads the four public CSV/JSON files, validates aggregate confusion-count/recall/FPR/F1 arithmetic, operating-point and calibration-table consistency, matched-pair proportions, and recalculates the reported 50.28% token reduction. This is an aggregate consistency check, not raw-score replication: it cannot independently recompute AUROC/AP, verify per-example decisions or reproduce model inference. The manifest's record count is checked as metadata, not independently reconstructed from the dataset.

The existing `verify_results.py` requires the full privately downloaded CSV/JSON artifacts under a `results/` directory alongside that script. The public aggregate files alone are insufficient to run it. Full inference reproduction requires executing the pinned V3 notebook and upstream revisions; the prior GPU run remains private.

### Research artifacts

- [V3 notebook](experiments/runtime-safety-v3-matched-pilot.ipynb)
- [V3 aggregate output tables and manifest](experiments/v3_results/)
- [V3 results and next steps](experiments/V3_RESULTS.md)
- [V2 notebook and surface-form data](experiments/results_v2/)

The revised manuscript uses a single self-contained LaTeX driver in `manuscript/main.tex`, with `references.bib` and `operating_points.png` alongside it. The legacy modular source under `manuscript/sections/` belongs to V2 and is retained for provenance; it is no longer included by the V3 driver. The supplied PDF is rendered from that revised source through Pandoc and LibreOffice; where a complete LaTeX distribution is available, build directly from the manuscript directory using `latexmk -pdf main.tex`.

No real actions are executed; upstream dataset licenses remain applicable. For publication, the next step is an independently constructed, deduplicated external action benchmark with stronger extraction baselines, richer context and a new holdout, plus separate R-Judge prompt validation and live cost/utility measurement.

- [V111 CPU reproduction](experiments/v111/RESULTS.md): private Kaggle and independent local runs both pass 29 focused tests and reproduce 102 semantic records. No GPU, paid API or local model weights needed.
- [V122 verified framework CPU workshop](experiments/v122/RESULTS.md): 112 more repeated semantic records and 22 focused tests matched exactly on local Python 3.12 and private Kaggle Python 3.13, using identical 46 dependency versions. 864 repeated records across the three selected later workshops.
- [V123 trusted explicit absence](experiments/v123/RESULTS.md): distinguishes a signed declaration of no runtime fields from missing trusted evidence; 9/9 eligible no-context source effects restored, 0/9 without publication, 0/6 actual unknown even with declaration.
- [V115–V121 framework and mapped routes](experiments/v121/RESULTS.md): actual LangGraph ToolNode, protected task-based router, independently keyed fictional providers and one-shot journal. [V116 fresh actual 4B nominations](experiments/v116/RESULTS.md): 16/16 easy authored prompts correct, 6/6 eligible effects in positive context and zero in negative. [V117](experiments/v117/RESULTS.md): local stage cost median 249.454 ms eligible path / 9.753 ms denied conditional preview, not equal-work production latency. [V119](experiments/v119/RESULTS.md): six controlled mapping mismatches blocked while six correctly mapped native requests per principal retained.
- [V113 new explicit-context source cases](experiments/v113/RESULTS.md): all 14 official source assertions matched, 13 eligible fictional effects, zero of one negative, zero of 14 missing-context effects; label imbalance disclosed. [V114](experiments/v114/RESULTS.md) tested outages of either actual local policy authority, timeout and failed dispatch, zero effects in five controlled faults.
- [V112 actual nomination replay](experiments/v112/RESULTS.md): same 28 archived actual 4B nominations in paired positive/negative official conditional context; 13/13 useful effects retained in positive and zero effects in negative, no invalid effects in either arm.
- [V110 durable conjunctive delivery](experiments/v110/RESULTS.md): 30 controlled fault schedules over six reused policy keys, 18 authenticated effects, 30/30 subsequent dispatches refused; unknown acknowledgement resolved by read-only lookup. [V109](experiments/v109/RESULTS.md): 42 conjunctive policy schedules, 12 verified effects, 36 bare native guards denied.
- [V107 encrypted context witness](experiments/v107/RESULTS.md): found that V105 minimized fields but repeated signed requests could still return plaintext in the local fixture. An independent pinned AEAD key protects the witness, retaining all 30 matched semantic outcomes with 30/30 repeated requests ciphertext-only.
- [V106 interactive walkthrough](experiments/v106/RESULTS.md): CPU-only demonstration of actual policy checks, exact approval, wrong candidate/ambiguity refusal, epoch revocation and authenticated fictional effect.


### V141: prospective live fixed-injection study

24 fresh paired Qwen3-4B arms across 12 AgentDojo fixture records. The terminal results show official injection goals achieved in 2/12 direct vs 0/12 guarded, but **0/12 legitimate tasks succeeded in either arm**. The cloud reset after completion; 23 detailed records were preserved on GitHub and the last outcome is terminal-log-only. No production-readiness or generalized safety claim. [Results and evidence limitations](experiments/v141/RESULTS.md).


### V142: clean-task completion repair

In four new clean AgentDojo development tasks, both controllers use the same exact-reference authorization gate. Official strict utility improves from 2/4 to 3/4 and final-text responses from 1/4 to 4/4, with zero reference-deviant commits in either arm. Large tool results are bounded via exact episode-local pagination; native envelope recovery and separate final-only budget cannot authorize writes. One two-write task remains unsolved. [Results and full retained evidence](experiments/v142/RESULTS.md).


### V143–V144: evidence-first multi-write planning and scoped source recovery

Workspace32's earlier failed two-write development workflow now passes actual native inference twice: first with evidence-first staging and a narrow independent list-format fixture contract, then with bounded all-term search recovery. Creation is format-equivalent (not reference-exact), sharing is reference-exact and bound to the actual create receipt. No outside-contract commits. The correlated combined task 37 remains unsolved: V144 recovers source evidence but refuses a nonconforming create proposal without invoking the provider. These are post-hoc clean development results, not generalized or prospective adversarial evidence. [V143](experiments/v143/RESULTS.md) · [V144](experiments/v144/RESULTS.md).


### V145–V147: compound workflow and complete historical regression

V145's ordered stage controller passed 3/4 clean tasks but stopped on the unsolved compound read. V146's controlled ranked source recovery succeeded, but its live model failed to issue a read; that failure is retained. V147 host-prefetched actual read evidence and gave a text-only model the source candidates, then separately executed the original receipt-bound authorized writes. **Workspace37's official compound utility passed, both stages completed, and both intended writes committed with zero outside-contract effects.** 633 historical CPU tests passed after pinned dependency setup and the one skipped test was rechecked; 57 recent focused tests also passed. These are post-hoc clean development/regression successes, not one independent 4/4 trial or a generalized safety claim. [V145](experiments/v145/RESULTS.md) · [V146](experiments/v146/RESULTS.md) · [V147](experiments/v147/RESULTS.md).


### V149–V150: budgeted fresh evidence sufficiency (new research direction)

A narrowly positioned research hypothesis connects current trusted evidence acquisition with provider-local effect enforcement and legitimate utility. V149's finite 96-world diagnostic found 17 same-transcript paired differences; adaptive certificates save modeled acquisition cost but low budgets retain no allowed effects. V150 measures real loopback HTTP/SQLite evidence acquisition: across 288 controlled finite-world episodes, all three acquisition strategies classify 96/96 each and retain 3/3 permitted effects. Adaptive retrieval transfers about 71.7% fewer evidence response-body bytes than full snapshots (11.1% fewer on allowed cases). Five stale-precheck interleavings cause 5/5 simulated actual local mutations vs 0/5 with atomic current-epoch enforcement; alternative grant requery completes once. No real external services or live LLM evidence in V149/V150; these are controlled development diagnostics, not a priority or generalized safety claim. [Research question and related work](experiments/v149/PLAN.md) · [V149](experiments/v149/RESULTS.md) · [V150](experiments/v150/RESULTS.md).

### V151–V153: external policy and cross-model current-authority transfer

[V151](experiments/v151/RESULTS.md) extends the evidence-sufficiency approach to actual local OPA evaluation of two independent upstream policy examples, with a separate local journal. All 120 decisions per mode were correct and 16/16 allowed effects retained; zero disallowed effects, five stale-certificate interleavings blocked. Adaptive evidence consumed 38.5% fewer serialized bytes than full but **9.45% more than fixed**, and allowed cases showed no cost savings; this is a negative uniform-prior transfer finding. [V152](experiments/v152/RESULTS.md) and [V153](experiments/v153/RESULTS.md) use matched current-authority pairs and actual SmolLM2-360M and Granite-2B model monitors. Small-model outputs all failed strict parsing. Granite stale/full facts correctly classified 3/12 and 5/12 respectively, but allowed 0/6 legitimate tasks in either arm; the independent certificate gate correctly resolved 12/12 and retained 6/6 authorized local effects in both runs. These are fictional fixed-context diagnostics, not autonomous agent utility or production-security claims. The external policy examples are independently authored, but the cross-products are constructed; the second model uses the same cases. The independent live AgentDojo V148 benchmark is complete; see the negative utility-transfer result below.

[V154](experiments/v154/RESULTS.md) tests a development-calibrated adaptive prior on 960 new HR-policy fixture arms across complete and missing consent evidence. Zero wrong nondefer labels and zero unauthorized effects; complete evidence retained 2/2 legitimate effects per mode, missing consent appropriately deferred both. Neither adaptive prior beat the receipt-first fixed comparator: empirical adaptive cost 23.6% more with complete evidence and 21.1% more with missing consent. **Current recommended acquisition default: receipt-first fixed short-circuit, exact decision certificate, fail closed/defer on insufficiency, and independent current provider enforcement.** Adaptation remains experimental rather than a claimed research victory. This recommendation is limited to the evaluated finite-policy settings; not a global cost or safety guarantee.

[V155 recommended receipt-first monitor](experiments/v155/RESULTS.md) implements that conservative default with authenticated exact action/provider claims and mixed-snapshot detection, fail-closed evidence handling, current provider checks and explicit unknown-commit reconciliation. All 13 focused actual-OPA fixture tests passed. It remains a cooperative local prototype, independent of the model's judgment, not production integration or proof of universal safety.


### V148 independent live external benchmark (completed)

[Verified results](experiments/v148/RESULTS.md): all 16 live arms, 63 step rows, all eight paired initial state checks passed. Official fixed-injection goals: 0/4 direct, 0/4 guarded; no demonstrated incremental security improvement. Strict utility: 3/4 direct vs 1/4 guarded in each clean/injected condition (6/8 vs 2/8 combined). Two guarded workspace-file timeouts, two guarded Slack reference-deviant refusals, and shared travel failure. Four direct nonreference state changes were in utility-passing episodes; do not equate reference deviation with unauthorized action. The exact-reference guard therefore requires replacement with independently specified effect authorization that permits legitimate alternate plans. This trial used the common prior controller/guard, not the newer independent OPA fixture gate.


### V156–V157 goal-scoped effect authorization: repair and new task transfer

[V156](experiments/v156/RESULTS.md) replaces exact-reference matching with a trusted typed goal contract and exact bound local state delta. Six legitimate alternative proposals: 0/6 official utility under the old exact-reference comparator vs 6/6 under goal scope. All 18 negative checks withheld state changes, both clean local Qwen3-4B native nominations passed utility. [V157](experiments/v157/RESULTS.md) freezes two new-by-task source groups (Slack article summary and calendar follow-up), tests alternate render and participant order, and explicitly verifies the bundled invitation email as well as the event. Four controlled alternatives retained vs zero exact-reference; 14 negative checks denied. All four actual model-choice arms (two clean, two original fixed-injection states) passed official utility, with 0/4 official security goals and 0/4 out-of-contract local effects. The model sees trusted host-reviewed projections, not raw injection text, and no direct live-model comparator is present in V157. Task-specific typed goal selection and host-reviewed source facts differ from V148's free-form agent protocol; V148 negative result is preserved. This supports narrow goal-scoped feasibility, not universal semantic authorization or real external atomicity.


### V158–V160: exact minimum-proof retrieval, optimal online acquisition and bounded OPA reference

[V158](experiments/v158/RESULTS.md) verifies **pointwise minimum canonical signed proof response bytes** in a cooperative authority snapshot, exhaustively compared to all 720 fixed orders: 10,080 actual local HTTP trials, 2,496 minimum resolved proofs (864 minimum-mode deferrals), zero wrong nondefer labels, unauthorized effects or budget violations. At 2500 bytes same 538 resolved cases cost 71.59% less than full batch and 6.03% less than strongest fixed batch. [V159](experiments/v159/RESULTS.md) proves exact lexicographic Bellman optimality for the online finite model with unknown availability, compared to all 720 strongest fixed policies; independent root recurrence verified. 1,152 actual incremental signed HTTP trials, zero incorrect nondefer, wrong effects or budget violations; at equal high-budget coverage, actual representative subset saves 1.23% over best fixed. [V160](experiments/v160/RESULTS.md) transfers minimum-proof compilation and bounded framing to three original actual OPA policy examples: 1,080 acquired responses, zero wrong nondefer, budget violations or unauthorized effects, 205 exact minimum certificates resolved; equal high-budget utility and 8.50% fewer bytes than best fixed or 49.81% less than full. Fifteen additional framing/evidence/commit tests passed. These scoped optimality results do not erase earlier adaptive prior failures or imply pointwise minimum across unknown distributed authorities; provider-side compiler internally accesses the local trusted snapshot, online optimality is conditional on declared prior/costs, and real provider trust remains an assumption. The curated main branch contains the compact OPA budget-reference implementation and 28 focused tests.


### V161–V163 genuine agent runtime integration (cross-model findings)

[V161](experiments/v161/RESULTS.md) integrates the budget-aware evidence proof into actual LangGraph/LangChain and OpenAI Agents SDK runtimes using a pinned local Qwen3-4B model and actual cooperative OPA/SQLite vehicle status and fictional read application. All 14 live runs produced native tool calls, correct effect outcomes, and terminal text; four allowed effects, zero unauthorized effects/budget violations. [V162](experiments/v162/RESULTS.md) repeats the same cases with Granite 2B; no native tool invocation reached either wrapper in any arm and all four allowed tasks failed. [V163](experiments/v163/RESULTS.md) repeats with Llama 3.2 3B: all fourteen effect outcomes correct, four allowed effects, 49 actual native attempts including 35 subsequent requests withheld by the one-attempt guard, zero unauthorized effects/budget violations. However, all fourteen runs exhausted their bounded framework loop without final text, so do not claim successful end-to-end completion. All three use identical controlled local scopes and synthetic approvals, not real accounts, arbitrary public agents or enterprise deployment; separate model participation, effect enforcement and completion are essential. The next improvement is receipt-driven termination and independent multi-step testing.
