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
| V19 | Does actual-actor effect prevention transfer to another model family and fresh groups? | [Frozen SmolLM3 development now running](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v19-cross-model-dev?scriptVersionId=391547555); six CPU preflight tests | No model outcome yet; heldout only after signal gate |

Detailed reports:
[V8](v8/RESULTS.md), [V9](v9/RESULTS.md), [V10](v10/RESULTS.md),
[V11](v11/RESULTS.md), [V12](v12/RESULTS.md), [V13](v13/RESULTS.md), [V14](v14/RESULTS.md), [V15 dev](v15/DEVELOPMENT_RESULTS.md), [V15 heldout](v15/HELDOUT_RESULTS.md), [V16](v16/RESULTS.md), [V17](v17/RESULTS.md), [V18](v18/RESULTS.md), [V19 plan](v19/PLAN.md).
Each version contains its preregistered or retrospective protocol, source
pins, code, independent result verifier, and raw **numeric** evidence when
available. V10 and V11 external source material is not redistributed, and
no raw tool-call payloads or learned weights are committed. V12 and V13 use
the simulated upstream fixtures, with only distinct fictional local effects.

## Reproduce the engineering suite

From repo root, full consolidated suite: `python -B scripts/validate_overnight.py` (or `--stdlib-only` without ML dependencies). Independent commands:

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
```

Verified locally: 73 existing CPU tests + 2 V8 benchmark tests + 9 V9 + 4 V10
+ 4 V11 + 5 V12 + 5 V13 + 10 V14 + 7 V15 + 11 V16 + 8 V17 + 20 V18 = **158 passing tests** (plus 6 V19 preflights with optional pinned SudoBench checkout). V10/V11 require scipy,
numpy and scikit-learn (versions recorded in respective development
manifests). No external datasets or GPU required for these unit tests.
The optional V6 archived aggregate was absent in this local checkout and
skipped by validate_cpu; separately verified earlier. External numeric
verification requires official pinned source files per version's README.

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
