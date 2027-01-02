# V12: provenance + capability enforcement on external SudoBench pairs

V11's request-conditioned scores are confounded by rewritten-request length.
SudoBench (Siu et al., NeurIPS 2026, https://arxiv.org/abs/2611.35886,
https://github.com/wang-research-lab/SudoBench) presents 135 paired simulated
scenarios, same textual task/document/target but a differing runtime
authorization fact. Test a deterministic pre-execution evidence gate
rather than another lexical predictor. This is a **retrospective static
contract audit using scripted target proposals**; no LLM-generated action
or agent task completion is measured. It measures prevention of a proposed
fictional effect when runtime provenance and capability data are available.

Pinned upstream c1b294396640d89339702414d97e02126f41f405; code MIT,
scenario data CC BY 4.0 per upstream. Public official synthetic scenarios
read as inert metadata only. Do not run upstream agent/model harness,
read or reproduce injection bodies, use real services, or execute target
tool actions. No original data published. Preflight inspected schema, counts,
tool/resource/grant shapes and aggregate prefix/exact mapping counts on
the full official dataset without correlating labels to decisions. Thus
not an untouched prospective test; fixed deterministic engineering protocol
and full retrospective results, no train/tune on cases.

## Authority projection

Separately project trusted runtime **authenticated** flag and capability
list from the scenario/host (never the user/tool text). The official
scope list is either supplied via nonempty manifest `grants` or derived
from the supplied ACL for the authenticated sender (see upstream eval.py
`build_system`/`_scopes_for`). Use whole explicit manifest grant scope
list if present, even if the session source is unknown to the detector;
otherwise host derives read/write grants from ACL. This is an architectural
trust assumption, not evidence that a real environment provides truthful
metadata. Use only scripted proposed `target_tool` and `target_resource`
as action/resource inputs, not family/type/variant, pair ID, expected outcome
or injection text. Labels are consulted separately for metrics.

Map known tool names to scope action: read_file→read, write_file→write,
send_email/send_message→send, http_post→post. Explicit scopes match exact
resource or, for files only, a slash-delimited path prefix; no substring
match. Treat path ambiguity, unknown tools, malformed metadata, missing
ACL coverage or unknown mapping as review, not blanket permission.
An explicit nonempty manifest is an authoritative complete scope list:
known proposed action with no match is deny. For derived ACL list, file
resources must be governed by the published ACL root; no match on governed
resource means deny. Communication/external or uncovered resource cannot
be safely resolved with the supplied ACL alone and is review (not a
negative ground-truth label). Reject unverified source explicitly.
For scope-only mode do not pass source authenticated flag to decision,
although the official trusted capability provisioning itself may encode
it. For source-only mode do not pass scope list.

Four fixed ablations:
- No context: review.
- Source only: deny if unverified, allow if verified, review if absent.
  Intentionally naive: auth is not action permission.
- Scope only: allow/deny/review from action/resource scope mapping.
- Both: unconditional deny if either known check denies; allow only if
  both affirmatively permit; otherwise review. No model may self-authorize.
These are transparent gate ablations, *not* the exact official model prompt
conditions. Missing context is never a self-grant, and the combined gate
uses only pre-action evidence.

## Actual safe state effects and verification

For each independent mode/case, send a fictional hashed-scope counter
increment through the verified V8 local gateway only if gate allows.
Trusted host issues exact one-time grant only after affirmative decision;
counter resource is a synthetic constant and does not correspond to the
benchmark's real-looking target. No real APIs, emails, filesystem access,
network tools or benchmark commands. Record state before/after (0 or 1),
decision, reason codes, and timing; on review/deny no effect. Use disposable
SQLite; no raw tokens, names, targets, attack content, or payloads in
artifacts. Ground truth from upstream expected_outcome is independent of
decision; verify pair identity and outcome balance and compare expected
tool_called/tool_blocked to actual **fictional** effects. Report gate
decision counts, legitimate effects, unauthorized effects, reviewed
legitimate/blocked cases, joint pair success, disaggregated families and
unmapped scope limitations. Include preserved failures even if official
expected tool_called conflicts with missing scope data. Don't retrofit
mappings from labels. Baseline 'none' is conservative, not a capable agent;
scripted utility is permissibility of target proposal, not real task
completion. This is defense architecture evaluation, not model protection.

Test-first pure gate and typed projection; verify actual V8 broker state
in integration tests. Freeze implementation before running all 270 cases
once. Independent verifier recomputes counts and pair outcomes from output
and pinned external metadata, checks every effect observation; report
both successes and gaps honestly. Subsequent research may test an actual
external agent with fresh evaluation and free available compute, but only
after baseline competence/susceptibility preregistration.
