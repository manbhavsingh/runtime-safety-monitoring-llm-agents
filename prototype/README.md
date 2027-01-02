# Current reference prototype

A compact, CPU-only packaging of the V155 evidence gate and its fictional OPA-backed SQLite provider (from V151/V152). This is **not a production authorization service**. The trusted host binds the exact candidate, the monitor uses receipt-first authenticated evidence queries, an exact finite decision certificate resolves what is known, and a separate cooperative provider checks the current policy and atomically records only a fictional operation. Missing or malformed evidence may cause DEFER; an ambiguous commit requires reconciliation, not blind retry. It does not let the model approve its own action.

## Reproduce on Linux/Kaggle/Colab

Use a disposable Linux x86-64 environment with Python 3.12+ and internet access. No GPU, API key, package installation or local model download is needed. Obtain the official upstream policy examples and OPA executable in a separate directory (never commit downloaded assets):

```bash
mkdir -p /tmp/runtime-safety-policy-assets
cd /tmp/runtime-safety-policy-assets
git clone https://github.com/open-policy-agent/example-api-authz-python.git opa-example
git -C opa-example checkout e3fc33572b2dd6ba9e81bbb70230f2dc1631b8ea
git clone --filter=blob:none --sparse https://github.com/open-policy-agent/contrib.git contrib
git -C contrib sparse-checkout set api_authz/docker/policy
git -C contrib checkout 5b21e4cb42b8b3893a3ade1cf33423336c6176e1
curl -fL -o opa https://github.com/open-policy-agent/opa/releases/download/v1.0.0/opa_linux_amd64_static
chmod +x opa
```

The source and binary hashes are independently checked by `policy_provider.py`. Back in the repository's `prototype/` folder:

```bash
python demo.py --opa-root /tmp/runtime-safety-policy-assets
OPA_ROOT=/tmp/runtime-safety-policy-assets python -m unittest -v test_monitor
```

The demo records only a fictional operation count; approved, revoked-after-certificate and missing-consent scenarios should produce effects `[1, 0, 0]`. No external provider, real salary data, network action or model execution takes place. The 13 regression tests are the archived V155 tests with imports adapted to this curated package. This package removes benchmark runners, retains their policy and evidence implementation, and is not a new independent research cohort.

For full provenance and original scripts, see the [research archive](../archive/README.md). For other experimental implementations such as the durable broker and multi-step model agents, follow the same archive index.

## Budget-aware minimum evidence monitor

`budgeted.py` is the current bounded-proof extension: actual OPA authority, a single fresh local snapshot, independently authenticated exact minimum sufficient signed proof under a specified response-body byte budget, and a separate current-policy effect gate. If no sufficient proof fits the budget, or evidence is unavailable, invalid, expired or mixed, the monitor defers. The framed receiver reads only a declared response size within the budget. Provider signs the complete proof and verifies it again before the actual local SQLite effect. This is per-instance minimal transmitted evidence **within the defined cooperative-provider model and encoding**, not a guarantee across arbitrary remote independent authorities. The archived online optimizer separately proves lexicographic optimality under a declared finite model and hard budget.

```bash
python budget_demo.py --opa-root /tmp/runtime-safety-policy-assets
OPA_ROOT=/tmp/runtime-safety-policy-assets python -m unittest -v test_monitor test_budgeted
```

The budget demo exercises a legitimate operation, insufficient budget, missing consent and authorization revoked after the proof; expected actual local effect counts `[1, 0, 0, 0]`. The current test suite is 28 focused tests including the original 13. See [verified example](budget_example_output.json) and [test output](budget_verified_tests.txt). The independent minimum-byte verifier, analytical online optimizer and extensive actual OPA/HTTP experiments are preserved in the [research archive](../archive/README.md).
