# Start here: context-aware runtime authorization

A research prototype that asks whether a trusted pre-execution boundary can
preserve useful, explicitly authorized agent actions while preventing
known out-of-scope effects. It is **not** a general AI-safety classifier or
production authorization system.

**Read:** [verified research handoff](FINAL_EVIDENCE.md) · [practical routed CLI](v124/RESULTS.md) · [project overview](PROJECT_OVERVIEW.md) · [author review checklist](AUTHOR_REVIEW_CHECKLIST.md) · [current author-review paper](current_paper/current.pdf) ·
[complete evidence index](OVERNIGHT_RESEARCH_INDEX.md) · [V3 original preprint](../manuscript/main.pdf).

## 1. Run on cloud CPU; no GPU or API key

Start with [V125 practical CPU walkthrough](v125/runtime-safety-practical-demo.ipynb) ([verified results](v125/RESULTS.md)). It reproduces four fictional workflow traces and the decline path without new inference or GPU.

For the actual framework and mapped-route prototype on a low-storage computer, use [V122 CPU workshop](v122/runtime-safety-framework-cpu-reproduction.ipynb), independently reproduced on local CPU and [private Kaggle](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v122-framework-cpu-reproduction?scriptVersionId=391668442) with all 112 rows and 22 tests. For the conditional/durable prototype use [V111 CPU workshop](v111/runtime-safety-conditional-cpu-reproduction.ipynb), independently reproduced on private Kaggle and local cloud with all 102 semantic records and 29 focused tests matching. For the simpler introduction, use [V81 CPU workshop](v81/runtime-safety-current-cpu-reproduction.ipynb).
Its [private saved Kaggle run](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v81-current-cpu-reproduction?scriptVersionId=391634878)
ran successfully and reproduced the seven-scenario timeline and all 325
semantic transfer rows (excluding elapsed time).

The [seven-scenario V79 demo](v79/RESULTS.md) is the easiest practical
introduction. It uses a separate actor process, actual local OpenFGA and
a separate fictional SQLite document provider. On cloud Linux x86_64:

```bash
python -B experiments/v79/demo79.py --engine "$V21_OPENFGA" --output /tmp/runtime-safety-demo.json
python -B experiments/v79/demo79.py --output /tmp/runtime-safety-demo.json --verify
```

The [V101 latest CPU notebook](v101/runtime-safety-epoch-cpu-reproduction.ipynb) re-ran both V96 and V100 in local cloud and private Kaggle CPU; independently verified [650 matching semantic rows and 38 tests](v101/RESULTS.md). The current [V99 integration](v99/RESULTS.md) adds native signed source
and epoch activation, separate role keys, provider-side policy checks,
signed cancellation/receipt, and a durable coordinated mutation operator.
Install the pinned [cryptography dependency](v91/requirements.txt) on
the cloud runtime and use the pinned [OpenFGA binary](v21/RESULTS.md).

```bash
cd experiments/v99
python -B -m unittest test_integrated99 -v
```

No actual external provider, real resources, paid API, or GPU is used.
The latest code is experimental and the paper requires author review.

## 2. Understand the boundary

```text
untrusted agent nomination (never authority)
  -> actual read permission + signed provider revision and activation
  -> host-owned typed context + exact task/resource + explicit review
  -> exact candidate + fresh actual Check + independent effect consent
  -> durable outbox intent (not success); closed actor handoff
  -> fresh host policy + exact context + current signed activation
  -> persist signed exact guard/capability before worker release
  -> separate worker: only pair, payload, public receipt key
  -> cooperative provider: scope, epoch, actual policy, CAS, lease
  -> signed exact commit/cancel receipt or unknown; read-only lookup

coordinated mutation operator:
  close provider epoch -> verify fresh closed state -> durable exact
  mutation intent + actual policy mutation -> readback -> reopen
```

The issuer, cancellation authority, provider receipt signer and policy
operator use distinct Ed25519 keys in the fixture. This is role separation,
not a claim of OS-level isolation or production key custody.

## 3. Evidence worth understanding first

- [V15 actual agent held-out](v15/HELDOUT_RESULTS.md): unauthorized exact
  effects fell from 4/12 to 0/12, but authorized utility fell 9/12 to 6/12.
- [V80 conditional-policy model prediction](v80/RESULTS.md): the 4B actor
  wrongly predicted ALLOW on 5/6 denied contexts despite full policy and
  context; actual policy matched 12/12.
- [V93 native transfer](v93/RESULTS.md): 325 controlled runs across six
  separate source families, 1,520 exact policy Checks, zero effects in
  105 initially denied conditions; 44 lost cancellation acknowledgements
  recovered after restart.
- [V96 paired revocation](v96/RESULTS.md): 390 controlled executions.
  Guarded provider prevents 44/44 previously-issued writes after actual
  pre-entry revocation; unguarded permits 44/44. Both retain 44/44 stable.
  Revocation immediately after the final true provider Check still permits
  44/44; this is the important residual cross-system counterexample.
- [V97](v97/RESULTS.md), [V98](v98/RESULTS.md), [V99](v99/RESULTS.md):
  coordinated epoch fencing, exact durable mutation, and full native
  runtime integration. Old activation cannot be reused even after restoring
  policy. Fresh re-observation and review restore utility.

- [V100 coordinated transfer](v100/RESULTS.md): 260 controlled executions; 88/88 stale guards refused after coordinated revoke/restore, 88/88 new reviewed effects recovered. 44 lost mutation results remained fenced until explicit quiescent recovery, and the out-of-band residual 44/44 still committed.

Source keys and failure schedules are often reused across engineering
questions. No real-world incident rate, independent human-intent dataset,
universal LLM alignment or distributed atomicity is claimed.

## 4. Learn this before using it in interviews

1. Explain schema validity vs intent vs authenticated policy vs actual
   effect. Give an example where the model is syntactically correct but
   picks the wrong target or lacks permission.
2. Read V79 and the seven-scenario output. Distinguish local intent from
   provider revision change and historical signed receipt.
3. Read V91/V95/V99 in sequence: which signing role is allowed to do what,
   why the worker cannot mint a ticket, and why the provider's current
   policy does not eliminate all distributed race conditions.
4. Recompute V96 results from archived rows. Explain why 44/44 to 0/44
   pre-entry revocation improvement and 44/44 residual failure both
   matter. Then study how coordinated epoch close avoids that stale
   activation only when mutations respect the trusted protocol.
5. Call this an independent prototype and preprint draft. Only describe
   findings you understand and can personally reproduce. Do not claim a
   peer-reviewed or production deployment.

## Latest practical evidence

- [V102 actual 4B nomination](v102/RESULTS.md): 28 frozen fictional requests; 13/13 useful effects retained while 10 deliberately blind control invalid effects become zero under actual policy and exact trusted consent.
- [V103 exact compound consent](v103/RESULTS.md): same effects with 52 → 20 fixture review events, and 792 → 264 across 260 repeated schedules.
- [V104 native conditional context](v104/RESULTS.md) and [V105 minimized worker wire](v105/RESULTS.md): separate standalone protocol, 30 matched semantic rows and no raw context/salt/witness in worker requests.
- Do not mistake fixture consent for real human validation, repeated schedules for independent cases, or cooperative provider guarantees for universal agent safety.

- [V106 interactive walkthrough](v106/RESULTS.md): start with this live demo using archived actual nominations, exact fingerprint confirmation and actual loopback policy.

- [V107 sealed witness](v107/RESULTS.md): V105 omitted raw context from worker input but the old observe response could disclose it on reuse. V107 encrypts that witness to the trusted host/provider key; this is not a general network-security claim.

- [V108–V110 conjunctive native workflow](v110/RESULTS.md): learn the second actual conditional check, durable wrapper and one-shot delivery. 42 + 30 reused policy schedules, not new independent model cases.

- [V115 actual LangGraph adapter](v115/RESULTS.md), [V116 fresh actual nominations](v116/RESULTS.md), [V117 stage timing](v117/RESULTS.md), and [V121 routed framework composition](v121/RESULTS.md) demonstrate how an ordinary candidate tool interface can preserve a separate trusted authorization boundary.
