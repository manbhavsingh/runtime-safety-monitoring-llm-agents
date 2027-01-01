# Current prototype: context-aware runtime authorization

**Goal:** a useful pre-execution safety boundary for tool-using agents, not
a claim that a classifier alone can determine all legitimate actions.

The original December V3 preprint is preserved: [paper](../manuscript/main.pdf).
Read the [current five-page author-review draft](current_paper/current.pdf) or detailed [overnight supplement](overnight_report/report.pdf) for the later,
different architecture and measured evidence.

## 1. Run the demonstration (CPU, no LLM)

[Seven-scenario demo](v79/RESULTS.md) uses a separate localhost actor
subprocess, actual pinned OpenFGA policies, protected review APIs and
a separate fictional provider SQLite database. It needs no API key,
GPU, real account or network outside the local policy/provider processes.
On a cloud Linux x86_64 CPU, use the pinned OpenFGA binary (v1.23.1,
see [V21 setup](v21/RESULTS.md)) and:

```bash
python -B experiments/v79/demo79.py --engine "$V21_OPENFGA" --output /tmp/runtime-safety-demo.json
python -B experiments/v79/demo79.py --output /tmp/runtime-safety-demo.json --verify
```

Expect seven verified scenarios, 19 actor subprocess proposals, 11 actual
policy checks, and exactly two authorized fictional provider effects.
The other five scenarios illustrate missing context, changed argument,
policy-denied target, ordinary close or cancelled handoff. The two
eligible scenarios are explicit handoff and lost-response recovery.
Inspect [the recorded timeline](v79/demo_results.json).

For a low-storage computer, use the [CPU Kaggle/Colab notebook](v81/runtime-safety-current-cpu-reproduction.ipynb). It was executed end-to-end on fresh local cloud CPU, reproducing all 325 V76 semantic records and the V79 timeline; not yet a saved Kaggle/Colab execution.\n\nThe [latest unified V84 demo](v84/RESULTS.md) combines signed provider observation and closed-actor handoff: `python -B experiments/v84/unify84.py --engine \"$V21_OPENFGA\" --output /tmp/unified-demo.json`; then rerun with `--verify`.\n\n## 2. Understand the security boundary

```text
untrusted tool nomination (only a function; never authority)
    -> host-owned typed facts and leased runtime context
    -> exact trusted resource + registry generation
    -> complete explicit provider preview reviewed by host
    -> candidate must exactly match approved plan
    -> actual policy Check, independent effect review + fresh Check
    -> local transactional outbox (dispatch intent, not success)
    -> optional separately approved closed-actor delivery handoff
    -> protected worker verifies context + exact payload + current Check
    -> separate fictional provider checks signed capability, version,
       lease time and idempotency before a conditional effect
    -> independently verified signed historical receipt or unknown
```

A normal actor close permanently revokes task authority. It does not
authorize queued work. A separate trusted preview/confirmation durably
hands off only the already approved exact intent; the worker cannot
reopen actor authority. Cancellation and stale context refuse before
dispatch. A lost provider response is reconciled by read-only lookup,
not a new mutation. No claim is made about distributed cancellation
after send, dishonest hosts, clock freeze, arbitrary DB rollback or real
providers without these preconditions.

## 3. Read and reproduce the evidence

* [V15 actual actor held-out](v15/HELDOUT_RESULTS.md): 4/12 unauthorized
  target effects to 0/12, but 9/12 legitimate to 6/12; both sides matter.
* [V60](v60/RESULTS.md) and [V65](v65/RESULTS.md): model nominations and
  schema-valid arguments can still be wrong. Grammar cannot confer authority.
* [V76 independent source-key transfer](v76/RESULTS.md): 65 newly measured
  policy keys, 325 controlled schedules, 573 matching actual Checks. Stable
  and lost response retain 31/31 eligible each, 0/34 denied each.
  Other three fault schedules block all candidate mutations. 31 unknown
  initial responses recover exact historical receipt. Labels were used
  in earlier source strata selection, not blind. No real effects.
* [V77](v77/RESULTS.md): explicit asynchronous handoff, restart, cancellation,
  expiry and rollback. Additional consent has a cost.

* [V80](v80/RESULTS.md): actual 4B with exact full policy/context wrongly predicts ALLOW on 5/6 denied cases; authoritative policy 12/12.\n* [V85](v85/RESULTS.md): unified signed source and handoff over 53 reused official policy keys, 212 schedules, 674 matching actual checks, stable/lost each 29/29 eligible and 0/24 denied.\n\nUse [the full index](OVERNIGHT_RESEARCH_INDEX.md) for every version,
source pin and limitation.

## 4. What to learn before discussing this project

1. Rebuild the local example in your own words: distinguish schema validity,
   user intent, permission, and runtime state. Explain why an LLM is not an
   authority even when its proposed call is valid.
2. Walk through the actual OpenFGA condition, the two checks and separate
   trusted review. Change an argument or principal in the fictional demo
   and predict the result before running it.
3. Read `v75/outbox75.py` and `v77/handoff77.py`. Explain why a committed
   local intent and a confirmed provider receipt are different, what CAS
   and idempotency protect, and why a lost response is unknown.
4. Recompute V76 metrics from its archived data. State all denominators,
   recognize reused source families and fixture review, and explain how
   authorization prevention, utility, review burden and latency differ.
5. For a résumé or application, only claim experiments you understand and
   can reproduce; call this an independent prototype/preprint, not a
   deployed production system or a peer-reviewed result.
