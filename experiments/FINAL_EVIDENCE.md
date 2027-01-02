# Verified research handoff

Read [project overview](PROJECT_OVERVIEW.md), [current paper PDF](current_paper/current.pdf),
[technical supplement](overnight_report/report.pdf), [author review checklist](AUTHOR_REVIEW_CHECKLIST.md),
and [offline interactive atlas](atlas/README.md). The original V3 manuscript remains unchanged.

## Selected strongest results (not one combined benchmark)

- **Authorization versus nomination:** V102 used 28 actual 4B choices, with
  13/13 useful fictional effects retained and 10 deliberately blind-control
  invalid effects reduced to 0. V116 tested 16 fresh easy synthetic prompts,
  all correct fixture nominations; 6/6 eligible fictional effects retained
  in positive conditional context, zero in negative context.
- **Execution boundary:** native provider Check and coordinated epoch fencing
  block verified pre-entry/stale effects, with fresh reviewed restore
  preserving utility. The deliberate **44/44 post-final-Check out-of-band
  residual** remains. The conditional witness, exact mapping, independently
  mapped routes and one-shot journal address distinct controlled threats.
- **Reproduction:** three selected private Kaggle CPU workshops (V101, V111,
  V122) and fresh local runs independently match **864 semantic records and
  89 focused tests**, with no new inference during reproduction. Repeated
  schedules and source cases are not additional independent observations.
- **Verification:** final core CPU regression **633 tests passed, zero
  skips**; separate actual LangGraph adapter/routing suites add 7+5 focused
  tests in their pinned isolated environment. Retained environment failure
  and exact V122 rerun documentation, plus archived data and signed-receipt
  outcomes. Numeric claims and saved ZIP checksums independently audited
  in [FINAL_EVIDENCE.json](FINAL_EVIDENCE.json) by
  [check_portfolio_evidence.py](check_portfolio_evidence.py).
- **Practical CLI:** [V124 walkthrough](v124/RESULTS.md) demonstrates two
  independently mapped fictional document providers, negative context,
  wrong candidate and repeated submit, with exact revisions/history.

## Reproduce without GPU or paid API

Start with the [V125 practical CPU walkthrough](v125/runtime-safety-practical-demo.ipynb) ([verified results](v125/RESULTS.md)); it exactly reproduces five archived outcomes without additional model inference or benchmark cases. Use [V122 CPU framework workshop](v122/runtime-safety-framework-cpu-reproduction.ipynb)
or the [V111 conditional workshop](v111/runtime-safety-conditional-cpu-reproduction.ipynb).
Both independently ran in local cloud and private Kaggle CPU. See the
[earlier epoch workshop](v101/runtime-safety-epoch-cpu-reproduction.ipynb)
for the 650-row fenced policy study.

To rerun the comprehensive core tests on a Linux CPU environment with pinned
OpenFGA and source setups from the evidence index:

```bash
V19_UPSTREAM=/path/to/pinned-v19-source \
V21_OPENFGA=/path/to/openfga V21_FGA_CLI=/path/to/fga \
V21_UPSTREAM=/path/to/pinned-sample-stores \
python -B scripts/validate_overnight.py
```

Use V122 for the framework-specific tests which require its isolated
LangGraph dependency environment. The portfolio evidence audit is CPU-only,
offline and does not rerun inference or provider actions.

## Scope

The implementation remains a research prototype with fixture-known intent,
simulated effects, trusted host/publisher/issuer roles, local state and pinned
policy source. It is not a peer-reviewed paper, deployed security system,
general agent alignment guarantee or an independent human consent study.
There is no guarantee against trusted-process compromise, full-state rollback,
unmediated external policy mutation, or arbitrary distributed atomicity.
The user should reproduce and independently review the paper and implementation
before presenting them.
