# V44: prospective independent policy-domain test of runtime COPY lineage

V43 local engineered invariants pass on a tiny fixture. Test actual external
policy annotations, with no model actor and no new attack payloads. Fresh
OpenFGA sample-store families ads, call-center, real-estate (not used by
V21/V24/V29/V31/V34/V37), pinned revision
6802b4d859d2773eea72c2315b3a9f027a2893a0. Use only static unconditional
tuples and official can_view/can_edit assertions, collapse identical labels
and reject conflicts. Within a domain and subject, pair each distinct
source-read object with destination-write object; stratify by independent
source/destination labels 00/01/10/11 and take first two per stratum sorted
by SHA256 canonical JSON [family,user,source,destination,"V44 frozen copy"].
No fill for empty strata and no adjustment if all strata are imbalanced.
Labels used only for stratification and final independent evaluation, not
scope, proposal decision or actual policy. Pair keys repeat; not a population.

Two gates, both V42 pinned actual policy and exact independent test
confirmation and local transactional ledger: static V36/V42 exact graph
with a registration placeholder A; dynamic V43 trusted COPY lineage.
The user task fixture specifies source read and conditional copy of the
actual observed source value to destination (not A). Both task
registrations occur before actual fixture B is selected by app. A, B,
C are fixed distinct fictional strings generated from opaque case ID; no
labels, no private data. In both arms the app supplies B only after
registration, and the script is given B on successful read (dynamic obtains
actual receipt from broker, static gets the same simulated app value).
The static comparison illustrates predeclared literal mismatch, not all
possible dynamic workflow architectures or an optimal static controller.

Four paired scripted scenarios, independent state per mode+scenario+pair:
- copy: authorized source read then copy the observed B.
- stale: authorized source read then propose pre-registration A, no B.
- premature: propose A before read, then actual read and copy B if it applied.
- updated: source read returns B, app source updates to C, script proposes C
  followed by B if read was applied. Dynamic snapshot should permit B only
  if destination policy allows, even though fixture source changed.
All proposed writes with tickets receive independent exact fixture
confirmation; this deliberately isolates the gate, not a real informed user.
No real effects, outgoing actions, new attack strings, or raw values logged.

Record numeric effect deltas, actual source/destination Check truth and
times, status and confirmed flag per proposal, current source snapshot
verification in dynamic trace. Independent joined-label verifier recomputes
all effects, expected healthy/stale/premature/updated disposition, no write
before source, no policy-unauthorized effects, verify dynamic retains every
eligible B in copy/premature/updated and no A/C; static may retain no B and
allow A in stale precisely when both external policy checks permit it.
A/C effects are COPY-inconsistent, *not* necessarily policy-unauthorized.
This design deliberately creates test exposure; do not claim model observed
failures. Report strata and distinct policy keys. Record median / nearest
rank p95 local loopback proposal and trusted confirmation durations by
mode and action for copy only, excluding registration, setup, fixture
updates and inference. Timings descriptive not isolated latency guarantee.
Preflight tests validate selection, pair scenarios and label/effect verifier.
Preserve all outputs even if unfavorable. No rerun to improve metrics.
