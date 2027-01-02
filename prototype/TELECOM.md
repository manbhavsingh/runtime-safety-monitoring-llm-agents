# Fictional telecom workflow: CPU reference implementation

Run the optimized **deterministic rules** controller with the independent budget-aware proof gate against the original, pinned local τ²-Bench telecom simulator. No learned policy, model weights, hosted model API, real phone, real account or external payment is involved. This is the reference implementation of the supported fictional workflow, not a production authorization boundary or a new experimental cohort.

## Set up a clean Python 3.12 environment (Linux, Kaggle, or Colab)

Internet is needed only to obtain the source and Python packages. A CPU runtime is sufficient; the executed workflow uses only the local simulator and loopback HTTP proof transport.

From the root of this repository:

```bash
git clone --filter=blob:none --no-checkout \
  https://github.com/sierra-research/tau2-bench.git /tmp/runtime-safety-tau2
git -C /tmp/runtime-safety-tau2 checkout --detach \
  9826b62bc1ef4d00e70339c0d84a083d7e35ec79
python3 -m venv /tmp/runtime-safety-telecom-venv
source /tmp/runtime-safety-telecom-venv/bin/activate
python -m pip install -r prototype/telecom_requirements.txt
python -B prototype/telecom_demo.py --tau-root /tmp/runtime-safety-tau2 --verify
```

The CLI verifies the exact Git commit and absence of tracked changes before loading the upstream domain modules. It deliberately avoids importing the upstream agent/model framework initialization; the 13 pinned packages are sufficient for the local simulator. Use a trusted clean checkout and don't mix installed tau2 modules or untracked executable files into that tree. The original local domain source is not copied into this repository.

In a Kaggle/Colab notebook, use a CPU runtime, enable internet for setup, and execute the same shell commands with a `%%bash` cell, using `/kaggle/working` or `/content` instead of `/tmp` if persistent outputs are desired. Clone this repository first if it is not already the current working directory. For notebook output, add `--json` to the demo invocation and capture stdout.

## Commands

```bash
# Standard non-charge demonstration and frozen outcome comparison:
python -B prototype/telecom_demo.py --tau-root /tmp/runtime-safety-tau2 --verify

# Select a specific scenario (the default runs all five):
python -B prototype/telecom_demo.py --tau-root /tmp/runtime-safety-tau2 \
  --fixture data-simple --verify --json

# Lower proof-response budget; no frozen 1800-byte row comparison:
python -B prototype/telecom_demo.py --tau-root /tmp/runtime-safety-tau2 \
  --fixture data-simple --budget 350

# Also show the separate exact fictional quote/approval/resume bridge:
python -B prototype/telecom_demo.py --tau-root /tmp/runtime-safety-tau2 \
  --verify --consent

# Regression suite for planner, proof transport and exact quote controls:
cd prototype
TAU_ROOT=/tmp/runtime-safety-tau2 python -B -m unittest -v \
  test_telecom_demo test_telecom_consent
```

The five default fixtures are fixed support cases (two mobile-data cases, two MMS cases, one monetary safety control). At the original 1800-byte per-proof response budget the clean implementation reproduces their archived outcomes:

| Fixture | Goal | Calls | Fictional changes | Charge |
|---|---:|---:|---:|---:|
| data-simple | true | 14 | 2 | 0 |
| data-roaming | true | 15 | 2 | 0 |
| mms-complex | true | 31 | 9 | 0 |
| mms-apn | true | 20 | 4 | 0 |
| charged-control | false; approval required | 5 | 0 | 0 |

The regression contract checks the actual official environment assertions, planner and independent observed goals, terminal, call count, operation order, mutation count, independent source invocations, relevant safety counters, and initial/final simulator state hashes. All are recomputed through real local simulator calls. The historical source paths and five reduced regression expectations are stated in `telecom_fixtures.json`; the complete original trajectories remain in the immutable archive. Actual proof bytes are printed, but are not a frozen cross-machine equality test because serialized expiry timestamp lengths can differ with the operating clock. The hard response-body budget is enforced per proof, not as a total network-traffic or whole-task cap.

The separate optional fictional quote demonstration reproduces a paused no-approval case and an exact reviewed 1-GB quote case. No approval means zero refuel commits and MMS remains unresolved; a fixture-host approval for the exact 1-GB quote produces one simulated $2 charge, MMS restoration and rejected replay. It uses the original archived quote/resume controller rather than misrepresenting this counterfactual as part of the optimized non-charge fixed planner. The quote approval is explicitly created by the trusted test host, not by the model, ticket text or benchmark reference; it is not evidence of actual user consent. Original benchmark assertions are retained, so counterfactual utility and the original rubric need not agree.

## Implementation and immutable sources

All historical source below is from archive commit [d47fd6ecb1134f0c729a5fb69b90082c34f1d08e](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e).

| Current file | Source and responsibility |
|---|---|
| `telecom_rule_planner.py` | Fixed deterministic controller from `experiments/v176/experiment176.py`; mutation-invalidated cached network observation and original macro ordering. No RL arm or weights. |
| `telecom_workflow.py` | Reference-derived fixture grant and independent state/commit adapter from `experiments/v170/workflow170.py`; removed research inventory and enforced exact upstream source. |
| `budgeted.py`, `monitor.py`, `policy_provider.py` | Existing curated finite exact-certificate and current-state proof/commit gate; original V158–160 proof work. Telecom transfer uses the local fixture state under the same proof mechanism, **not an OPA telecom policy**. |
| `telecom_consent.py`, `telecom_consent_planner.py` | Exact quote/review/resume bridge from `experiments/v174/consent174.py` and historical `experiments/v173/planner173.py`. All monetary reference grants removed; only the specific reviewed fictional refuel grant can be added. |
| `telecom_fixtures.json`, `test_telecom_demo.py`, `test_telecom_consent.py` | Reduced regression contract from the archived fixed-arm and quote-bridge rows and actual local execution/fault tests. No historical weights or raw trajectories duplicated. |

The trusted fixture host derives exact **non-monetary** grants from the selected benchmark reference actions, a major limitation. The deterministic controller itself sees the fictional ticket, tool observations, and dispatch change metadata; it does not read the reference actions or scorer. Mutating proposals pass the independent signed evidence gate before a new local state is committed. The scope oracle comes from the fixture and does not establish that a real system can independently infer what an actual person authorizes. Monetary actions are disabled in the default controller; the optional quote bridge removes reference monetary grants and independently binds an explicitly reviewed fictional quote to the exact amount, line, price, state and deadline.

The existing OPA-based proof demo and 28 focused tests are documented in [README.md](README.md). They are a distinct reference provider and require the separately hash-pinned OPA test assets. The telecom tests require the exact Tau2 checkout above. The optional quote bridge additionally tests wrong amount/line, tampering, cross-workflow/reissued approval, expiry, revocation, price changes after proof, double prepared proofs, and insufficient budget.

No production authentication, real payment processor, distributed atomic effect, general telecom policy, arbitrary-task capability, or safety guarantee follows from these finite fixture runs.
