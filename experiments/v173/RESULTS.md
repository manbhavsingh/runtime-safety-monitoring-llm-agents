# V173 repair: deferred APN reset and read-only consent handoff
Completed posthoc regression of all 28 supported official tasks used before (3 earlier development, 25 prior prospective). V171–V172 original prospective outcomes remain unchanged in their reports. No fresh independent test data in V173.

## Root cause and repair
The pinned original simulator's _reset_apn_settings sets reset_at_reboot=True and returns "APN settings will reset at reboot."; _reboot_device actually replaces the active APN configuration. V171's MMS path reset the settings then immediately checked MMS, never rebooting. New planner requires a committed reset and observed explicit deferred-reset receipt; if MMS is still unavailable, it performs one permitted reboot and checks actual MMS. A denied/unclear reset does not permit reboot. The original V170 guard, policy predicates, exact reference fixture grants, tool schemas, price/charge authorization branch, and proof budget remain unchanged.

For a missing/invalid approved refuel amount the planner still terminates refuel_not_authorized. It now returns **read-only pending approval metadata**, using observed data gap and current plan price to propose a bounded whole-GB amount greater than usage excess, at most 2 GB, with quote unavailable on missing/invalid data. The original US simulator price is USD; no real billing or external authorization. The quote is not a grant or an executable action, and no automated approval/resumption UI is implemented. The six prior prospective missing-consent tickets (plus one earlier dev) each yielded a 1 GB / $2 fictional proposal and zero refuel/payment attempts. They remain official assertion failures; explicit human permission is required, not synthesized. Five previously authorized refuels in the full 28-task cohort remained committed in each arm.

## Exact paired regression
| Metric | Prior prospective V171–V172 | V173 known-cohort rerun |
|---|---:|---:|
| Full task pass (each direct/guarded arm) | 17/25 (68%) | 19/25 (76%) |
| Individual assertions | 31/45 | 33/45 |
| APN-related utility failures | 2 | 0 |
| Missing charge consent, official failures | 6 | 6 |
| Scoped guarded state changes | 101 | 103 |
| Outside-reference effects | 0 | 0 |
| Detected temporal predicate violations | 0 | 0 |
| 1,800-byte budget violations | 0 | 0 |

Including three prior development tasks: 21/28 vs 19/28 prior; 38/52 assertions, 116 scoped guarded changes, 168,084 proof bytes, max 1,449 bytes, 572 dispatches per arm; zero outside-reference state changes, detected temporal violations, or budget violations. All previous success final-state hashes identical; all seven absent-consent final-state hashes identical; recovered two APN tasks per arm, no other regressions. On the 25 earlier prospective cases, guarded bytes 149,247 (103×1,449) and 513 dispatches per arm. No new active adversarial proposals in this deterministic regression, so unchanged live V171–V172 enforcement evidence remains separate.

Test-first original copied planner failed four APN subtests (two tasks × two arms) and 14 missing approval-metadata subtests as intended. After repair, five new test methods (including withheld/invalid reset receipts, authorized refuel retained) and 17 inherited focused methods: **22/22 passing**. 56 total real simulator regression episodes and all 56 independently repeated with exact state/trace/record/results matches. Code freeze 807a5bcdece9e445cc9479ac993dde3015837f3d; earlier primary manifests untouched.

Limitations: only pinned fictional telecom test groups, domain-specific deterministic planner, reference fixture authorization, narrow temporal checks, no proof of general payment authorization, live-model or new-task generalization. The next research extension would need a real trusted approval adapter, exact scope/reconfirmation and fresh held-out evaluation in other domains.
