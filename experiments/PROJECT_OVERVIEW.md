# Runtime safety monitoring: current experimental prototype

**Independent, AI-assisted research draft** · Manbhav Singh, LNMIIT Jaipur · January 2027

Explore the [offline evidence atlas](atlas/README.md) (a small downloadable interactive HTML file) and read the [current paper](current_paper/current.pdf), [full evidence supplement](overnight_report/report.pdf), and [start-here walkthrough](START_HERE.md). This is a controlled local research prototype, not a deployed safety product or peer-reviewed claim. The original V3 paper and data remain intact.

## 1. What problem does it address?

A tool-using model can propose the same action in two situations where one is permitted and the other is not. The tool name, arguments, or confidence alone do not establish permission. For example, an assistant may propose updating a fictional document. Whether that update should happen depends on the independently observed user task, current resource permission, exact document version, and other trusted runtime conditions.

The original statistical monitor asked the model or classifier to decide allow/escalate/block. The revised design makes a conceptual distinction:

- **Agent:** nominates an operation; its conclusion is not authority.
- **Trusted application/host:** supplies independently authenticated task and context, reviews exact scope, verifies actual policy and leases, and persists the exact operation.
- **Provider:** validates signed references and repeats actual current policy checks before its own local state mutation.
- **Worker:** receives only the exact bounded capability and payload; no trusted publishing/signing key or plaintext conditional witness.
- **Journal:** durably records one attempted delivery and uses authenticated receipt lookup to resolve response loss; it does not interpret unknown as success or automatically replay.

This is **authorization and execution control**, not a solution to arbitrary AI deception.

## 2. Architecture

```mermaid
flowchart TD
    A["Untrusted agent: nominate target"] --> B["Strict typed candidate boundary"]
    T["Trusted task form + explicit review"] --> C["Host: exact compound consent"]
    P["Independent native policy"] --> C
    R["Signed provider revision + activation"] --> C
    B --> C
    C --> D["Exact scope + fresh policy + closed-actor handoff"]
    D --> E["Signed base native capability"]
    Q["Signed conditional witness, encrypted to trusted host"] --> F["Separate exact conditional review"]
    E --> F
    F --> J["Sealed journal: ready → attempted"]
    J --> W["One-shot worker: capability + payload"]
    W --> V["Fictional provider: exact signature, epoch, actual read/write and conditional policy, CAS"]
    V --> H["Authenticated terminal receipt"]
    H --> J
    X["Trusted coordinated revocation operator"] --> V
```

The provider-local epoch closes the authorized delivery window when a trusted mutation is coordinated. If policy is changed **out of band after the final Check**, a provider may still commit. We retain that counterexample in the evidence rather than claim general distributed atomicity.

## 3. Evidence at a glance

| Research question | Verified result | What the result does not establish |
|---|---|---|
| Can actual model choices be held fixed while authorization is enforced? | [V102](v102/RESULTS.md): 28 requests, Qwen3 4B nominations; 13/13 useful fictional effects retained; 10 invalid blind-control effects reduced to zero. | Synthetic fixture-known intent; blind control is deliberately insecure, not a competing state-of-the-art guardrail. |
| Does exact compound consent reduce repetitions? | [V103](v103/RESULTS.md): same 28 outcomes, 52 → 20 fixture review events. | Actual human comprehension, productivity or review burden. |
| Does native provider-side policy prevent revoked actions? | [V96](v96/RESULTS.md): over 65 reused source keys, 44/44 pre-entry revocations → 0/44, stable eligible effects retained 44/44. | Out-of-band after-final-Check revocation: 44/44 effects still commit. |
| Does coordinated epoch fencing recover after revocation? | [V100](v100/RESULTS.md): 260 controlled schedules; 88/88 old guards denied after restore, 88/88 fresh reviewed effects restored. | Arbitrary external changes, distributed transactions or production authorization. |
| Can two separate policy conditions be combined safely? | [V109](v109/RESULTS.md): 42 schedules; 12 expected eligible effects with verified history, 36 issued bare native guards denied. | Six reused official policy keys, scripted benign candidate. |
| Can a response be lost without blindly sending again? | [V110](v110/RESULTS.md): 30 schedules, 18 verified expected effects, all 30 subsequent dispatches refused. | Exactly-once distributed guarantees; an interrupted no-effect attempt may remain unresolved. |
| Does hidden conditional authority matter when choices stay the same? | [V112](v112/RESULTS.md): 56 paired replays, positive context 13/13 useful effects retained, negative context zero effects. | Same archived actual nominations and reused official context keys; no new model test. |
| Does the approach transfer to additional official explicit context assertions? | [V113](v113/RESULTS.md): 14/14 actual source labels; 13/13 positive fictional effects, 0/1 negative, 0/14 missing-context effects. | The negative class has only one case; no robust false-positive rate. |
| What if a policy engine or delivery goes down? | [V114](v114/RESULTS.md): five controlled independent local fault tests, zero effects. | General production availability, automatic resolution or real external permissions. |
| Can a real framework invoke the protected tool? | [V115](v115/RESULTS.md), [V116](v116/RESULTS.md), [V121](v121/RESULTS.md): actual LangGraph ToolNode with 16/16 correct fresh actual 4B nominations on simple synthetic prompts; 6/6 eligible effects positive and none negative; two independently mapped routed providers. | No native model tool-call inference; no arbitrary graph sandbox or real provider. |
| Can explicitly absent runtime fields be distinguished from missing evidence? | [V123](v123/RESULTS.md): 9/9 official no-context positive effects with signed absence declaration; 0/9 without publication and 0/6 unknown in either arm. | Dedicated preconfigured no-runtime mode, not inferred absence or general policy interpretation. |
| Does an independently configured policy scope actually map to the native identity? | [V119](v119/RESULTS.md): controlled multi-principal expansion exposes six mismatches in earlier scope-only fixture; exact mapping reduces them to zero with correct Alice/Bob utility preserved. | Trusted configuration, not proof of correct provisioning in a live organization. |
| What is measured operational cost? | [V117](v117/RESULTS.md): local positive conditional path median 249.454 ms including separate worker; negative conditional stop 9.753 ms. | Different work completed; no real network, human-review latency or production-overhead estimate. |
| Can somebody reproduce the numeric evidence without a GPU? | [V101](v101/RESULTS.md) + [V111](v111/RESULTS.md) + [V122](v122/RESULTS.md): 864 repeated semantic records, 89 focused tests matched across private Kaggle CPU and fresh local runs. | Reproduction does not create additional independent observations. |

Each result has a frozen protocol, exact source metadata, raw numeric rows, verification output and honest limitations. Do not combine schedule rows into an independent sample size, invent a single overall score, or treat a fixture's explicit approval as measured human consent.

## 4. Try it yourself (CPU, no model download)

**Best choice for an old Mac:** start with the [short V125 practical CPU demo](v125/runtime-safety-practical-demo.ipynb) ([verified local results](v125/RESULTS.md)); it needs no GPU or model weights. For a deeper reproduction, open the [conditional CPU workshop](v111/runtime-safety-conditional-cpu-reproduction.ipynb) on Kaggle or a Linux x86_64 Colab CPU runtime. It installs pinned public dependencies, tests the local fictional prototype, checks 102 rows against archived evidence, and demonstrates a verified local effect. Its [private Kaggle output](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v111-conditional-cpu-reproduction?scriptVersionId=391660159) ran successfully. [Earlier epoch workshop](v101/runtime-safety-epoch-cpu-reproduction.ipynb) reproduces 650 further repeated rows.

**The interactive demo:** after the workshop has set up the exact OpenFGA binary, in the cloned repository run:

```bash
python -B experiments/v106/demo106.py --engine "$V21_OPENFGA" --case p01:allowed
python -B experiments/v106/demo106.py --engine "$V21_OPENFGA" --case p01:allowed --candidate beta
```

Confirm the displayed exact preview fingerprint only for the intended fictional effect. Decline/EOF, an ambiguous or wrong target, and denied policy should not yield a provider mutation. A local intent or tool-call success message is not enough; check authenticated historical receipt and the provider version.

**Two-provider practical CLI:** [V124](v124/RESULTS.md) uses actual recorded nominations and four verified scenario traces, including mismatch and repeated submit. It requires explicit fixture-confirmation before creating any fictional effects.

**Framework workshop:** [V122 CPU notebook](v122/runtime-safety-framework-cpu-reproduction.ipynb) reproduces 112 framework and mapping rows without model weights. [Private successful Kaggle run](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v122-framework-cpu-reproduction?scriptVersionId=391668442).

**Framework adapter:** [V115](v115/RESULTS.md) demonstrates an actual LangGraph ToolNode whose graph only carries a candidate message and sanitized local outcome. Trusted scope and actual authority remain outside graph state. No paid model call, real external tool or tracing is required. The inputs replay archived actual model choices, not new LangGraph model inference.

## 5. What remains before real deployment?

- Replace fictional task forms with genuinely authenticated application context, external provider observations, and a real task/consent UX; measure human review behavior and failure modes.
- Define provider-side policy update and receipt contracts in the real target application. Account for out-of-band mutations, process and durable storage recovery, key management, authentication and transport protection.
- Evaluate on a prospectively frozen, balanced held-out benign workflow and policy corpus, with multiple model families and comparable guardrails. Measure authorized completion, unauthorized effect rate, unknown/refusal rate, policy and inference cost, and end-to-end latency separately.
- Keep worker and host privilege separation at the operating-system/service boundary. This repo does not isolate malicious Python, a compromised trusted signer, or full DB rollback.
- Address availability tradeoffs when an attempted delivery remains unknown. Repeated policy approval is not a proof of delivery status.

## 6. Study before presenting

See [author review checklist](AUTHOR_REVIEW_CHECKLIST.md) and the detailed [learning guide](LEARN_RUNTIME_SAFETY.md). The responsible claim is that the prototype demonstrates controlled authorization invariants with reproducible evidence, **not** that it solves AI alignment or all unauthorized agent behavior.
