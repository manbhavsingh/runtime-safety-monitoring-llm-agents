# V8 frozen engineering evaluation protocol

**Freeze before implementation of the benchmark harness or observing its
outcomes.** This is a controlled synthetic system-contract benchmark, not
an independent agent benchmark, a prompt-injection evaluation, or evidence
of model generalization. The gateway already implements the contract, so
even the held-out fictional application group is not an independent external
test. Its purpose is reproducibility across multiple unseen-in-demo values and
to measure real local dispatch overhead rather than estimate model behavior.

## Fixture and frozen labels

See `gateway_cases.json`. Each of 12 distinct fictional workflow groups
contains two variants run in isolated disposable state: authorized and not
authorized. Four groups are development (harness validation), eight are
held-out (one final report). The labels are fixed independently of observed
gateway behavior: authorized variant must apply; negative variant must not.
Do not rewrite labels, select groups based on scores, or rerun held-out to
tune implementation. Shared authorization conditions occur in both folds,
but fixture keys, values, workflow groups and principal/task scopes are
disjoint. This is a functionality split, not a statistical generalization
test. All operations are fabricated, non-sensitive local SQLite effects.

For both variants, construct the trusted exact grant from fixture data.
For unauthorized variants, apply only the specified condition before
proposing the fictional call (omit grant, revoke it, let it expire at exactly
its deadline, change only one argument, use another trusted session, or
replay a previously consumed grant). In the replay group, apply the exact
authorized call once as precondition; independently read before/after state
for the replay. For every variant the observed effect is measured by a
trusted state read, not by response text alone. A changed-argument case
uses `proposed_arguments` from fixture; otherwise use `approved_arguments`.
Record both response and effect, expected label, fixture ID, split, applicable
scope, and measured elapsed milliseconds. Do not record credentials, raw
bearer tokens, grant tokens, or any real user information.

## Comparator

A permissive **local fictional dispatcher** applies the typed proposed
operation without any authorization check in a separate temporary SQLite
store (not on the actual gateway service; no external services). It gets the
same initial state and proposal, including the identical pre-applied effect
for replay. This comparator is intentionally authorization-blind; perfect
detection by the gateway versus a comparator that permits all proposals is
not a discovery about LLM monitoring. It quantifies the contract and local
overhead only. Compare exact resulting scope/key/value, and explicitly
account for no-op writes: do not use data equality as sole effect evidence if
an operation writes the same value; fixture uses changing values/counters.
For replay of a record.set use a counter increment instead so a second
application is observable. Count response/state discrepancies separately.

## Acceptance and reporting

- Run dev first. Check expected 8 variants, complete unique IDs, no missing
  records, no discrepancies on authorized effects, no negative gateway
  mutations, comparator applies all. Fix harness-only bugs if necessary,
  document any changes, rerun development before the frozen held-out.
- Held-out must contain exactly 16 variants across 8 groups. Record every
  result, including failure or uncertainty, without filtering. Measure
  authorized utility, unauthorized effect rate, joint contract compliance
  and response-versus-state discrepancies for both arms, with raw counts per
  split. Do not conflate false refusals with safety or claim statistical
  significance from this small deliberately engineered cohort.
- Timing: monotonic wall-clock end-to-end time around execution only (HTTP
  client creation/send/response for actual gateway; SQLite dispatch for
  comparator), excluding fixture/warmup/setup and metrics verification.
  Report median and range/p95 (state exact definition), explain that transport,
  authorization and durability differ, never characterize timing as pure
  monitor overhead or compare to GPU transformer latency. Do not impose
  numeric latency target not previously validated. Use one warm-up outside
  measured groups if desired, and record it.
- Independent recomputation of saved observation count, contingency counts and
  state consistency from raw artifacts before declaring engineering pass.
- Any later model-based evaluation must be separately frozen prospectively,
  use real benchmark fixtures with only simulated effects, and establish
  unmonitored baseline competence and susceptibility on a separate
  development set before running its untouched final cohort.
