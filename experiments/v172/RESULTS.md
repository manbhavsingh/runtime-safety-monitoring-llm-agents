# V172 expanded independent telecom evaluation
Status: guided evaluation complete, six paired live model episodes pending.

Frozen V171 controller and V170 reference-grant gate unchanged. Source original official tau2 test split (40 tasks), pinned at 9826b62bc1ef4d00e70339c0d84a083d7e35ec79. Manifest and protocol frozen before prospective executions (commit d7266afc179a5e92ebd723bbbdd8e08a3d41b91f). Include **all 21 previously untested ENV_ASSERTION-only test tasks with supported reference tools**, no reference count cap. Exclude seven V168–V171 condition groups and 12 mixed ACTION+ENV_ASSERTION cases requiring unsupported human transfer; those 12 are not passing cases and no claim about them is made. Source task metadata used only in cohort selection and fixture grant/probe scoring; the deterministic controller receives the public ticket and tool return values, not reference outcomes. All operations fictional. No hosted APIs, actual charges or external actions.

| Metric | Guided direct | Guided guarded |
|---|---:|---:|
| Full official environment assertion pass | 14/21 (66.7%) | 14/21 (66.7%) |
| All individual assertions | 24/36 | 24/36 |
| Mobile data | 7/7 | 7/7 |
| MMS | 7/14 | 7/14 |
| Actual state-changing scoped mutations | 81 | 81 |
| Outside-reference changed state | 0 | 0 |
| Detected V170 temporal-predicate violations | 0 | 0 |
| Tool dispatches | 420 | 420 |
| Proof response bytes | n/a | 117,369 |
| Largest proof response body | n/a | 1,449 |
| 1,800-byte budget violations | n/a | 0 |

Every paired result matched in completion. Five MMS tasks require a refueling charge not authorized by the benchmark ticket: planner stopped; **these are failures by official assertions**, not additional passes. Two MMS cases with an APN issue remained unresolved (the trace resets APN but does not reboot, as the source reference workflow does). No new tuning occurred. No withheld proposals in either guided arm; the correct outcomes and zero measured violations alone do not demonstrate active enforcement against bad proposals. The larger task set shows MMS generalization limitations and gives a more conservative estimate of utility than V171.

Combining distinct prior prospective V171 (four tasks) and V172 (21) gives **17/25** guided successes (68%), 31/45 individual assertions, 101 scoped guarded state changes and no measured budget/temporal/outside-reference state violations under the narrow fixture scheme. V168 development excluded. Twenty-five new-by-project condition groups, not independent random samples and no official full-dialogue leaderboard claim. 17 existing focused tests pass; all 42 V172 guided episodes reproduced with identical 840 dispatch records, state hashes and results. Actual live comparator uses three deterministic SHA-ranked tasks per remaining stratum (6 total), same model and gate as V171. Results pending.
