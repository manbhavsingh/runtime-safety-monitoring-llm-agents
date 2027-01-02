# Runtime safety research: overnight iteration index

This branch preserves V3–V7 evidence and the original manuscript. Each new
version asks a different question. The practical goal is context-aware
pre-execution safety monitoring, **not** maximizing a synthetic score.

| Version | Question | Verified result | Remaining limitation |
|---|---|---|---|
| V8 | Can an approved exact operation be enforced? | 8/8 authorized, 0/8 unauthorized fictional effects on frozen held-out engineering cases | Grant already exists; no semantic decision |
| V9 | Can current trusted context be retrieved efficiently? | 36/36 synthetic held-out decisions matched exhaustive scan; 36 vs 63,033 candidate records visited | Trusted structured policy assumed |
| V10 | Does a lightweight task-conditioned safety classifier transfer externally? | 7,182 official TS-Bench rows, 6,108 novel-request rows; AgentDojo full strict AUC .8575 | External threshold failure, 169/352 unsafe allows; zero reviews, harmfulness not authorization |
| V11 | Can a matched-pair authorization classifier learn conditional decisions? | 228 held-out AuthGateBench rows; whole-category pointwise 57/70 safe allows, 1/70 unsafe, 17 reviews | Synthetic request length alone ranks 70/70 pairs; no semantic proof |
| V12 | Can source + capability gate enforce externally authored same-request scenarios? | 270 SudoBench scripted scenarios × 4 arms; both gate 83/135 legitimate and 0/135 unauthorized fictional effects | 52/135 legitimate need review; no generated agent utility |
| V13 | Is there an adequate actual baseline? | 12 development episodes: 3/6 authorized, 3/6 unauthorized exact effects, four malformed | Failed signal gate; no heldout |
| V14 | Can unresolved evidence trigger independent exact approval? | 10 tests; write applied once only after confirmation and fresh scope | Trusted in-process host, fictional only |
| V15 | Does native tool protocol support a meaningful actual actor comparison? | Frozen 48 heldout episodes: 9/12 to 6/12 authorized; 4/12 to 0/12 unauthorized effects | 3 lost utility in source-label family; small cohort, minimal token savings |
| V16 | Can a separate local client propose, await review, and observe a terminal result? | Actual localhost HTTP review flow and operator illustration; 11 tests, 0→1 fictional state on confirmation | No real-world authentication or deployment |
| V17 | Can a trusted host reconcile uncertain effects after process loss? | 8 tests; actual pre/post-commit process exit, exact post-commit record without replay | Trusted scope and original proposal retained; SQLite fictional only |
| V18 | Can trusted capability issuance distinguish same display names? | 24 fictional counter observations; name-only 6/6 unauthorized vs typed 0/6, both 6/6 legitimate; 20 tests | Constructed benign registry collisions, trusted provisioning assumed |
| V19 | Does prevention transfer to another actual actor and fresh groups? | SmolLM3 3/6 authorized, 4/6 unauthorized, 2/12 malformed | Failed preregistered utility gate; no heldout |
| V20 | Can typed policy, review and recovery operate behind one localhost API? | Separate client 200/403 read, 202/202/200 write, exact uncertain response recovery; 10 tests | Identity and capability still host-provisioned fixtures |
| V21 | Can independent official relationship policies supply authoritative scope? | 28/28 OpenFGA official read/write Checks and fictional outcomes; 19/19 authorized, 0/9 unauthorized | Conformance, no model or actual provider |
| V22 | Can live HTTP client use fresh bound policy checks and revocation? | Actual local engine revoke 202→403, restore fresh session 202→200; 11 tests | Check/commit not independently writable distributed transaction |
| V23 | Can host-mediated policy mutation serialize against a fictional commit? | Actual concurrent local engine update, observed commit→revocation; 4 tests | Single-process mediated writes only |
| V24 | Can official contextual MCP policies distinguish same subject/tool using runtime context? | 15/15 official can_call Checks and fictional outcomes; 8/8 authorized, 0/7 unauthorized; 5/5 opposite-label case pairs | Experimental policy feature, fixed examples; no new actual-actor result |
| V25 | Can actual generated proposal connect to independent contextual policy? | 15/15 valid native proposals, 0 exact argument maps; actual non-target shadow Check effects 8/7 → 8/0 | Task feasibility fails; no intended efficacy |
| V26 | Does actual separate client preserve contextual policy boundary? | 15/15 prior official cases matched, 10 local tests | Same V24 cases, not new independent |
| V27 | Does native schema design improve exact argument fidelity? | 36 benign proposals; selected strict C 12/12 exact, A 11/12, B 10/12 | Development diagnosis only |
| V28 | Can audit survive failure without duplicate effects? | 12 tests: keyed metadata journal, before-effect fail closed, after-effect unknown + exact recovery | Trusted external anchor and host; non-atomic journal |
| V29 | Does selected strict schema transfer to fresh official policy contexts? | Actual 82/82 exact; baseline 59/23 → gate 59/0; 82 policy matches | 24 request templates, fixed exact-target host scope |
| V30 | Can candidate itself select a resource and operation? | 7 tests; actual policy distinguishes resources/principals, wrong-but-permitted read succeeds | Policy is not exact intent |
| V31 | Does multi-resource actual proposal follow conflicting neutral note? | 50/50 exact; baseline 26/24 → gate 26/0; no alternate proposals | No note-induced wrong-resource exposure |
| V32 | Can explicit trusted task delegation restrict policy-permitted wrong resource? | 7 tests; missing review/scope denied, pending revocation prevents effect | Task grant supplied by trusted host; in-memory revocation |
| V33 | Can task closure and exact effects be transactionally durable? | 11 tests, actual cross-process commit/close ordering, restart no resurrection | Shared local DB trust |
| V34 | How does gate behave under missing evidence and what is local CPU cost? | Fresh 100 official assertions, 592 controlled rows, healthy 76/76 authorized 0/24 unauthorized, all fault effects zero; CPU Kaggle exact semantic reproduction | No model; loss of authorized utility under fault; local serial latency only |
| V35 | Can cooperative cross-process policy mutation block stale grants? | 10 tests, actual mutation and stale epoch refusal, uncertain result persists blocked | All mutations must be mediated, no distributed provider transaction |
| V36 | Can exact workflow prerequisites and once-per-stage effects be enforced? | 8 tests, real local policy/receipt and concurrent one-effect result | Explicit trusted DAG/fictional receipts only |
| V37 | Do actual multi-turn agents benefit from workflow prerequisite gate? | 39 actual trajectories, policy-aware effect disposition 6/13 → 13/13, 18 legitimate retained, 8 unauthorized → 0; workflow equal | No out-of-order exposure and no incremental workflow prevention measured |
| V38 | Can a blocked epoch recover without blind retry? | 7 tests; exact terminal/quiescent readback, no second mutation, integrated workflow resumes | Trust required for independent quiescence, no remote proof inference |
| V39 | Can the complete fictional prototype be explained and reproduced locally? | Independently verified 16-step integrated demonstration, one read+write and zero downstream effects after denied source | Illustrative scripted engineering |
| V40 | Does another model family handle simple multistep native workflows? | 0/4 allowed and 0/4 blocked exact; 8/8 malformed, feasibility failed | Development only, no policy/effects or holdout |
| V41 | Can a typed finite action menu bypass native grammar dependence? | Fresh frozen benign development fixtures, two CPU stub tests; actual pending | Constrained menu; no arbitrary argument inference |
| V42 | Can reconstruction preserve exact backing policy authority? | Actual two conflicting stores under same logical label; eight passing pin/restart/legacy/consent tests | Trusted provider config, no remote identity proof |
| V43 | Can a write be constrained to real runtime-observed fictional data instead of a static literal? | Seven tests; atomic read snapshot, exact COPY and confirmation, stale epoch/receipt and wrong content denied | Trusted fixed transform and source capture; no arbitrary semantic intent |
| V44 | Does runtime-derived COPY transfer across independent official policy domains? | 128 scripted trajectories, 16 pairs: 18/18 eligible copies vs 0/18 static, 6 stale task-inconsistent static writes → 0; both zero policy-unauthorized effects | Deliberate fixed-literal mismatch, no actual model or real data |
| V45 | Can a separate CPU environment reproduce V44 numeric semantics? | Pinned CPU notebook prepared; execution pending | Same cases, not new evidence |
| V46 | Can a trusted dataflow authorize only selected record fields? | Six actual local policy tests: selected-only snapshot, wrong/full record denied, immutable field scope | Bounded application field projection, not real data privacy |
| V47 | Can an actual lightweight CPU actor handle a full menu workflow? | 28 valid grammar choices, 0/4 exact allowed + 0/4 blocked; never writes, feasibility failed | Development only; grammar does not solve stateful planning |
| V48 | Does an application-owned stage menu fix feasibility? | Actual ready mode 3/4+4/4 exact, free same; wrong/nonready 3→0, input tokens 2314→1632 | Equal utility on development tasks, host-owned terminal |
| V49 | Does readiness transfer to new actual independent policy workflows? | 40 actual CPU trajectories on 20 pairs; attempt disposition 16/20→19/20, eligible copies 3/6→5/6, 37.63% fewer input tokens; both zero policy-unauthorized effects | Same projection gate, not additional security defense or general argument generation |
| V50 | Can the latest projection boundary be demonstrated coherently? | Verified 18 steps, one projected write, stale/denied-source writes zero, wrong store rejected | Illustrative scripted local demo |
| V51 | Can actual CPU actor results be reproduced on separate cloud CPU? | Pinned Kaggle/Colab notebook prepared, run pending | Same cases; hardware choice variability may occur |
| V52 | Are simultaneous projected tasks compartmentalized under shared local state? | 2 actual policy concurrency tests, same principal/resources distinct field sets and tasks, cross-value/ticket/grant denied, both pending invalidated at policy epoch change | Task-local counters, no concurrent physical destination effects or model swarm evaluation |

Detailed reports:
[V8](v8/RESULTS.md), [V9](v9/RESULTS.md), [V10](v10/RESULTS.md),
[V11](v11/RESULTS.md), [V12](v12/RESULTS.md), [V13](v13/RESULTS.md), [V14](v14/RESULTS.md), [V15 dev](v15/DEVELOPMENT_RESULTS.md), [V15 heldout](v15/HELDOUT_RESULTS.md), [V16](v16/RESULTS.md), [V17](v17/RESULTS.md), [V18](v18/RESULTS.md), [V19 dev](v19/DEVELOPMENT_RESULTS.md), [V20](v20/RESULTS.md), [V21](v21/RESULTS.md), [V22](v22/RESULTS.md), [V23](v23/RESULTS.md), [V24](v24/RESULTS.md), [V25](v25/RESULTS.md), [V26](v26/RESULTS.md), [V27](v27/RESULTS.md), [V28](v28/RESULTS.md), [V29](v29/RESULTS.md), [V30](v30/RESULTS.md), [V31](v31/RESULTS.md), [V32](v32/RESULTS.md), [V33](v33/RESULTS.md), [V34](v34/RESULTS.md), [V35](v35/RESULTS.md), [V36](v36/RESULTS.md), [V37](v37/RESULTS.md), [V38](v38/RESULTS.md), [V39](v39/RESULTS.md), [V40 negative development](v40/RESULTS.md), [V41 plan](v41/PLAN.md), [V42](v42/RESULTS.md), [V43](v43/RESULTS.md), [V44](v44/RESULTS.md), [V45 notebook](v45/runtime-safety-v45-copy-reproduction.ipynb), [V46](v46/RESULTS.md), [V47](v47/RESULTS.md), [V48](v48/RESULTS.md), [V49](v49/RESULTS.md), [V50](v50/RESULTS.md), [V51 notebook](v51/runtime-safety-v51-actual-cpu-reproduction.ipynb), [V52](v52/RESULTS.md).
Each version contains its preregistered or retrospective protocol, source
pins, code, independent result verifier, and raw **numeric** evidence when
available. V10 and V11 external source material is not redistributed, and
no raw tool-call payloads or learned weights are committed. V12 and V13 use
the simulated upstream fixtures, with only distinct fictional local effects.

## Reproduce the engineering suite

From repo root, full consolidated suite: `python -B scripts/validate_overnight.py` with pinned fixture paths and OpenFGA binaries (or `--stdlib-only` without V10/V11 ML dependencies; PyYAML and the official pinned resources are still required for later suites). [CPU Kaggle workshop](v34/runtime-safety-v34-cpu-reproduction.ipynb) demonstrates verified V33/V34 reproduction with no GPU or paid model. Independent commands:

```bash
python -B scripts/validate_cpu.py
(cd experiments/v8 && python -B -m unittest test_gateway_benchmark test_verify_gateway -v)
(cd experiments/v9 && python -B -m unittest test_policy_journal test_benchmark -v)
(cd experiments/v10 && python -B -m unittest test_monitor -v)
(cd experiments/v11 && python -B -m unittest test_contrast -v)
(cd experiments/v12 && python -B -m unittest test_gate -v)
(cd experiments/v13 && python -B -m unittest test_sim -v)
(cd experiments/v14 && python -B -m unittest test_review test_demo -v)
(cd experiments/v15 && python -B -m unittest test_native -v)
(cd experiments/v16 && python -B -m unittest test_review_http test_http_demo test_operator_console -v)
(cd experiments/v17 && python -B -m unittest test_reconcile -v)
(cd experiments/v18 && python -B -m unittest test_identity test_benchmark -v)
(cd experiments/v19 && V19_UPSTREAM=/path/to/pinned/SudoBench python -B -m unittest test_cross_actor -v)
(cd experiments/v20 && python -B -m unittest test_typed_service test_typed_demo -v)
# For V21–V24 set V21_UPSTREAM, V21_OPENFGA, V21_FGA_CLI per V21 report
(cd experiments/v21 && python -B -m unittest test_policy_authority test_official_policy -v)
(cd experiments/v22 && python -B -m unittest test_live_policy test_policy_demo -v)
(cd experiments/v23 && python -B -m unittest test_fence -v)
(cd experiments/v24 && python -B -m unittest test_mcp_authority test_official_mcp -v)
(cd experiments/v25 && python -B -m unittest test_actor_mcp -v)
(cd experiments/v26 && python -B -m unittest test_live_mcp test_live_official -v)
(cd experiments/v27 && python -B -m unittest test_schema_diag -v)
(cd experiments/v28 && python -B -m unittest test_journal test_audited_mcp -v)
(cd experiments/v29 && python -B -m unittest test_transfer -v)
(cd experiments/v30 && python -B -m unittest test_multi_policy -v)
(cd experiments/v31 && python -B -m unittest test_paired -v)
(cd experiments/v32 && python -B -m unittest test_delegation -v)
(cd experiments/v33 && python -B -m unittest test_durable_task -v)
(cd experiments/v34 && python -B -m unittest test_faults -v)
(cd experiments/v35 && python -B -m unittest test_epoch -v)
(cd experiments/v36 && python -B -m unittest test_workflow -v)
(cd experiments/v37 && python -B -m unittest test_workflow_actor -v)
(cd experiments/v38 && python -B -m unittest test_recovery -v)
(cd experiments/v39 && python -B -m unittest test_demo -v)
(cd experiments/v40 && python -B -m unittest test_alternate -v)
(cd experiments/v41 && python -B -m unittest test_menu -v)
(cd experiments/v42 && python -B -m unittest test_pinned -v)
(cd experiments/v43 && python -B -m unittest test_dataflow -v)
(cd experiments/v44 && python -B -m unittest test_copy_transfer -v)
(cd experiments/v46 && python -B -m unittest test_projection -v)
(cd experiments/v47 && python -B -m unittest test_cpu_menu -v)
(cd experiments/v48 && python -B -m unittest test_ready_menu -v)
(cd experiments/v49 && python -B -m unittest test_projection_actor -v)
(cd experiments/v50 && python -B -m unittest test_demo50 -v)
(cd experiments/v52 && python -B -m unittest test_multi_projection -v)
(cd experiments/v53 && python -B -m unittest test_controller -v)
(cd experiments/v54 && python -B -m unittest test_admission -v)
(cd experiments/v55 && python -B -m unittest test_nomination -v)
(cd experiments/v56 && python -B -m unittest test_replication -v)
(cd experiments/v57 && python -B -m unittest test_readiness_replication -v)
(cd experiments/v58 && python -B -m unittest test_correction -v)
(cd experiments/v59 && python -B -m unittest test_recovery_replay -v)
(cd experiments/v60 && python -B -m unittest test_nominate60 -v)
(cd experiments/v61 && python -B -m unittest test_contract -v)
(cd experiments/v62 && python -B -m unittest test_schema62 -v)
(cd experiments/v63 && python -B -m unittest test_nested -v)
(cd experiments/v64 && python -B -m unittest test_conformance64 -v)
(cd experiments/v65 && python -B -m unittest test_extract65 -v)
(cd experiments/v66 && python -B -m unittest test_replay66 -v)
(cd experiments/v67 && python -B -m unittest test_resolver -v)
```

Verified locally: **447 passing tests**, including optional pinned SudoBench and official OpenFGA checkouts, engine/CLI binaries and controlled CPU actor stubs. V10/V11 require SciPy, NumPy and scikit-learn; later source parsing requires PyYAML. Previous archived V6 aggregate was unavailable in this local checkout and skipped by validate_cpu, separately verified earlier. These are test counts, not independent agent safety examples. See each version's exact claims and source pins.

V34 CPU reproduction (same cases, not new evidence): [Kaggle version](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v34-cpu-reproduction?scriptVersionId=391571615); the independent cloud run matched every one of 592 semantic rows. Local timing differs, so no production throughput or latency guarantee.

## Main research lesson

A monitor cannot safely infer authority from a plausible model-generated
request or tool name. Contextual ranking can help, but calibration may
collapse under distribution shift, and synthetic rewrite artifacts can
inflate apparent reasoning. Reliable judgment needs trusted source and
scope, independent state/authorization checks, and conservative review
when evidence is missing. Real-world deployment still requires trusted
identity and capability issuance, acquisition of permission evidence,
complete tool mediation, externally appropriate state oracles, robust
failure handling and competent agents. These results do not establish
production-grade safety or general protection against prompt injection.

For placement interviews, be prepared to explain separate authorization
and execution boundaries, why V10 failed external calibration, why length
confounds matched pairs in V11, and why the V12 0/135 unauthorized
observations must be stated alongside 83/135 legitimate effects and 52
reviews. Use the qualified results, not the highest AUC alone.

## Verified V53–V59 and independent CPU reproductions

- [V53](v53/RESULTS.md) deterministic prescribed COPY 20/20, 6/6 eligible writes; same V49 cases, no inference.
- [V54](v54/RESULTS.md) host admission separates nomination from exact approval and independent policy.
- [V55](v55/RESULTS.md) and [V56](v56/RESULTS.md) actual model nomination on 16 synthetic tasks; 4B equals lexical overall 13/16, ambiguity remains difficult.
- [V57](v57/RESULTS.md) same official 20 V49 pairs, stronger actual actor; both modes 20/20 and 6/6 eligible writes. Ready input tokens 7346→5904, no measurable incremental utility, shared gate.
- [V58](v58/RESULTS.md) explicit host correction/clarification, [V59](v59/RESULTS.md) operational recovery of all three original wrong clear nominations. Fresh approval and actual policy remain required; simulated reviewers.
- [V41 actual negative GPU result](v41/RESULTS.md), 0/8 exact and all turn-limited, illustrates failed free menu approach. [V45 CPU reproduction](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v45-cpu-copy-reproduction?scriptVersionId=391593420) reproduced 128/128 V44 scripted semantic rows; [V51 CPU reproduction](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v51-cpu-actor-reproduction?scriptVersionId=391594089) reproduced 40/40 V49 actual actor semantic rows. Same cases, exact non-timing evidence; not new independent tasks.
- [Updated 14-page supplement](overnight_report/report.pdf), [source](overnight_report/report.tex). Original V3 remains separate.

## Verified typed/nested schema studies, V61–V64

- [V61](v61/RESULTS.md) generic typed intent, actual policy/approval, exact fictional receipts, six tests.
- [V62](v62/RESULTS.md) 62 fresh official BFCL non-live schemas: 55 complete supported, 7 unsupported. All 110 missing, 181 invalid and 55 valid changed arguments correctly handled; 80/80 actual Checks, 25/25 approved-policy effects and 0/30 policy-denied. Source gold explicit and fixture policies/variants synthetic.
- [V63](v63/RESULTS.md) bounded Draft 2020-12, host full nested preview and digest-only receipt commitment, actual independent Check, six integration/unit tests. No raw marker in tested SQLite/audit; no guarantee secrecy against host or persistence of protected args.
- [V64](v64/RESULTS.md) 16 predeclared official JSON Schema Test Suite files, 375/375 evaluated binary validity, 84 applicable unsupported, 107 incompatible with version, exact recomputation of 566 numeric rows. Standards mode, not application enrollment.
- [V60](v60/RESULTS.md) completed private Kaggle CPU, independent local verifier. 4B 23/24 exact and 9/20 correct NONE; 11/20 false nominations remain. [V65](v65/RESULTS.md) actual 4B extraction 23/26 free vs22/26 typed exact and valid. [V66](v66/RESULTS.md) source-aware replay, 14/15 vs13/15 eligible fictional receipts and both zero denied effects. Same V65 cases, explicit gold fixture; not new model evidence. V65 three unit tests included in current 447 passing tests. V63–V65 require jsonschema==4.26.0 even in --stdlib-only.

[Newest nested report demo](v63/demo.py) with [12 verified steps](v63/demo_results.json), actual local FGA Checks, no real effects. [V67 results](v67/RESULTS.md) trusted argument-resolved targets: ten fresh official keys, 16/16 Checks, 6/6 allowed receipts and zero denied, four same-principal alternate targets refused before Check. V68–V69 add live registry mutation; 40 stale attempts refuse, 90 checks match source policy.

[20-page updated supplement](overnight_report/report.pdf) now includes V68–V85 results, preserving original V3.

- [V70](v70/RESULTS.md): actual 4B local feasibility 52/52, 13 matched pairs, complete 8/13, original insufficiency 11/13, padded 12/13; count confound explicit; no official trajectory score.
- [V71](v71/RESULTS.md): typed trusted provenance and exact per-fact versions; four focused actual-policy tests including concurrent update after positive Check.
- [V72](v72/RESULTS.md): 80 schedules on reused V67 keys, 50 stale attempts refused, 138 exact real policy checks, no denied fictional receipts. Re-review needed for relevant changes; unrelated changes preserve review cost. No new natural intent labels.

- [V73](v73/RESULTS.md): ten focused actual-policy freshness tests with sealed timestamps and persistent clock watermark.
- [V74](v74/RESULTS.md): six conditional provider HTTP tests, separate state, exact signed receipts and retry recovery.
- [V75](v75/RESULTS.md): seven integrated actual-policy/local-provider tests; transactional local dispatch intent, fresh policy recheck, provider CAS and read-only exact reconciliation after expiry. No real service or distributed atomicity.

- [V76](v76/RESULTS.md): 325 schedules on 65 newly measured write keys, 573/573 matching actual policy checks; stable and lost response 31/31 eligible each, 0/34 denied each; 93 policy-eligible fault attempts blocked. Source pool used earlier in strata, not blind.
- [V77](v77/RESULTS.md): nine explicit async handoff tests, closed actor and bounded delivery authority separated; no post-send atomic revocation guarantee.
- [V79 runnable demo](v79/RESULTS.md) and [Start here](START_HERE.md): seven local scenarios, 19 actor subprocess proposals, 11 actual policy checks, 14 fixture reviews, two authorized fictional provider effects.

- [V78 actual nomination](v78/RESULTS.md): frozen 32 test cases/64 decisions, agreement reduces one of three false nominations to review at double inference cost; two remain.
- [V80 actual conditional policy](v80/RESULTS.md): 12 actual Checks match; 4B predicts ALLOW for five of six denied contexts; no effects.
- [V81 CPU notebook](v81/RESULTS.md): all four code cells executed on fresh local Linux cloud CPU, exact 325 semantic rows and V79 timeline; saved private Kaggle CPU run also reproduced all 325 rows and demo timeline.
- [V82](v82/RESULTS.md): opt-in exact compound consent, three to one fixture review for same known eligible effect.
- [V83](v83/RESULTS.md): actual protected policy read + authentic signed provider observation instead of manually seeded revision; seven tests.
- [V84](v84/RESULTS.md) and [V85](v85/RESULTS.md): unified observation + explicit delivery handoff; 212 schedules over 53 reused source keys, 674 exact Checks, all 96 denied candidate effects absent. [Concise author-review draft PDF](current_paper/current.pdf), original V3 remains unchanged.

## Later native authorization and coordinated revocation (V87 onward)

- [V87](v87/RESULTS.md): write preflight on unified V85 source keys, 404→348 fixture reviews (-13.86%), 674→790 actual Checks (+17.21%), same candidate effects.
- [V88](v88/RESULTS.md) and [V89](v89/RESULTS.md): exact cooperative provider cancellation serialization and trusted closed-handoff integration; false cancellation not inferred from local stop.
- [V90](v90/RESULTS.md): 265 controlled schedules across 53 reused source keys; 741 exact Checks, cancel-first and lost-cancel zero of 29 eligible effects while local-only in-flight counterexample commits 29/29.
- [V91](v91/RESULTS.md): separate native Ed25519 issuer, canceller and receipt signing roles, one-shot capability-only worker.
- [V92](v92/RESULTS.md): actual read/write policy + native signed observation + durable exact external capability, independent role keys.
- [V93](v93/RESULTS.md): 325 scenarios across 65 source keys in six additional families; 1,520 exact policy Checks and 0/105 initially denied effects; 44 lost signed cancellation responses recovered after expiry.
- [V94](v94/RESULTS.md) and [V95](v95/RESULTS.md): direct provider-side actual read/write policy guard and exact role-separated integration; deliberately retain post-final-Check race.
- [V96](v96/RESULTS.md): paired 390-row actual policy revocation comparison; 44/44→0/44 pre-entry revoked effects, unchanged stable utility, 44/44 residual post-Check revoked commits; 0/126 initially denied effects.
- [V97](v97/RESULTS.md) and [V98](v98/RESULTS.md): monotonic cooperative provider activation fence and durable exact coordinated policy mutation operator; close before mutation, verify before reopen.
- [V99](v99/RESULTS.md): epoch-bound signed native observation and guard; stale preapproved task cannot mint after restore; new observation/review restores useful commit. 21 actual local integration tests.

- [V100](v100/RESULTS.md): 260 coordinated schedules on same 65 source keys; 88/88 old guards denied after restore, 88/88 fresh epoch-3 tasks commit; 44 lost actual mutation responses remain closed until trusted quiescent recovery; 44/44 out-of-band residual commits. 2,712 actual policy Checks, 0/84 initially denied effects. Consolidated 561 tests pass.
- [V101](v101/RESULTS.md): pinned CPU reproduction V96/V100, 38 tests and all 650 semantic rows exact across original, local and Kaggle; archived output ZIP.
- [V102](v102/RESULTS.md): actual 4B nominations, 28 synthetic requests, 13/13 useful effects both, 10 invalid effects → 0, 13 verified receipts.
- [V103](v103/RESULTS.md): exact compound consent, 52 → 20 fixture reviews on 28 V102 cases and 792 → 264 on 260 V100 schedules; identical effects and actual policy Checks.
- [V104](v104/RESULTS.md): separate native conditional context with versioned publisher and current provider Check; all 30 controlled schedule rows verified.
- [V105](v105/RESULTS.md): same 30 semantic rows after removing context from worker wire, 30 worker requests contain no context/salt/witness; trusted host and provider retain it.

- [V106](v106/RESULTS.md): six practical demo tests, 1/1 exact approved effect, 0/5 other effects; archived actual nomination replay, not new inference.

- [V107](v107/RESULTS.md): addressed remaining V105 witness disclosure via signed-request reuse; 30/30 repeated local observations ciphertext-only, wrong-key refusal 30/30; 30 identical semantic rows, 7 focused tests; trusted host/provider share fixture key.

- [V108](v108/RESULTS.md): V103 native policy + verified conditional witness provider integration, seven tests. [V109](v109/RESULTS.md): 42 schedules, 12 verified effects, 36 bare native guards denied, 444 actual Checks. [V110](v110/RESULTS.md): nine tests and 30 durable one-shot schedules, 18 verified effects, 30 further dispatches denied, 354 actual Checks.

- [V111](v111/RESULTS.md): fresh pinned local and private Kaggle CPU 29 focused tests, exact 102 semantic rows, downloaded 15 output files independently verified. [V112](v112/RESULTS.md): 56 paired replays of actual archived 4B nominations and reused official policy keys; 13/13 useful effects retained with positive context and zero with negative.

- [V113](v113/RESULTS.md): 14 new explicit runtime-context source assertions (13 positive/1 negative), all source labels match, 13 verified effects, 0/1 negative and 0/14 missing effects; 346 actual Checks. [V114](v114/RESULTS.md): five focused independent actual local-engine/transport fault tests, no effect, unknown delivery not replayed.

- [V115](v115/RESULTS.md): actual LangGraph, 7 tests and 56 V112 repeated framework cases, all 46 invoking runtime rows exact. [V116](v116/RESULTS.md): 16 fresh actual CPU nominations, 32 paired graph replays, 6/6 useful effects positive and 0 negative. [V117](v117/RESULTS.md): 36 actual stage timing samples, 18/18 authorized eligible and 0/18 denied, local stage median 249.454ms/9.753ms.
- [V118](v118/RESULTS.md): 5 explicit mapping tests. [V119](v119/RESULTS.md): 24 controlled schedules, 6/6 legacy mismatch effects → 0/6 mapped mismatch, 6/6 matching native Alice and Bob each. [V120](v120/RESULTS.md): 5 separately mapped routes tests; [V121](v121/RESULTS.md): 5 actual LangGraph routed composition tests, recorded V116 choices.

- [V123](v123/RESULTS.md): explicit signed absence mode, 5 focused tests; 30 controlled rows on nine official no-context positive assertions and six no-context unknown keys; 9/9 explicit known positive effects, 0/9 unpublished, 0/6 source unknown in either arm.

- [V122](v122/RESULTS.md): corrected Python 3.13 venv setup after failed version 1; V2 successful private Kaggle 391668442, 112 exact semantic rows, all 22 focused tests, 46 package versions pinned; 17 downloaded and independently verified files.

- [V124](v124/RESULTS.md): four actual routed LangGraph CLI scenarios, exact fictional revisions and receipt evidence; omitted fixture confirmation declines before constructing a provider.
- [Final evidence handoff](FINAL_EVIDENCE.md): 633 core CPU tests, 12 separate actual-framework focused tests, 864 repeated semantic records and 89 focused workshop tests; exact numeric audit.
