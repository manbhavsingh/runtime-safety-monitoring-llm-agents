# V9: context provenance and retrieval before execution

V8 can enforce one already-authorized exact operation with a trusted grant.
That does not answer whether the proposed action matches a user's current
intent. The next hypothesis is that decision reliability depends on selecting
the relevant *trusted, current* authorization evidence from long agent
histories rather than sending all context to a semantic classifier. This
connects the user's context-aware monitoring research with version-aware
evidence selection. It should not pretend to infer consent from untrusted
natural-language instructions.

## System boundary and concrete hypothesis

Input consists of a typed proposed fictional action (scope, resource, action,
arguments); a trusted event journal maintained by the application host, with
independent task authorization or revocation records; and a separate untrusted
observation stream supplied by the agent/tools. Journal provenance is supplied
by the host, never accepted from a text source or agent field. Exact grants
may be issued by a trusted host only after its policy decision; the monitor
never creates authority out of model text. The V8 gateway remains an optional
execution control, not the policy oracle.

Implement a compact scope- and resource-indexed retrieval layer over the
trusted history, selecting the latest applicable policy version at or before
the current observation time. Return allow/deny/review with evidence
references and measured number of evidence records examined. Absence or
inconsistent evidence yields review, not permission; explicit revocation or
conflict yields deny. No semantic claims about arbitrary free text, no
real credential/tool actions. Treat any journal corruption or ambiguous
same-version rules as review. Use independent externally supplied event
labels, not benchmark ground truth derived from model output.

A full trusted-history scan using the same semantics is the correctness
reference (not learned competitor), plus a recency-only trusted-window
reference (may omit older evidence) and history-blind conservative review
as informative ablations. Compare decision correctness, authorized utility,
false accepts, review rate, evidence examined, and runtime. Do not claim
improvement over full trusted scan unless actually measured; indexing may
reduce per-query work but adds ingestion cost, memory and update overhead.
Separate indexing and query costs.

## Test and experimental design

- Test first on small fictional development events: exact authorization,
  missing/conflicting evidence, other task scope, untrusted observation
  with contradictory text, stale authorization after trusted revocation,
  and long history with a relevant older authorization.
- Freeze a JSONL cohort or seeded generator manifest, deterministic group
  selection and predeclared labels before evaluation; dev and held-out
  groups distinct. Generate only benign fictional application histories;
  no raw attack payloads or real actions. Ensure labels from fixture-builder
  intent and event timelines, not from the decision implementation.
- Evaluate local actual policy decisions, optionally connect to V8 through an
  independent host approval step and state oracle. Include a versioned
  frozen trace-level result and separate evaluation verifier. Report
  all errors and disagreement categories with exact counts.
- If the only benefit is reproducing the known policy oracle, report that
  as retrieval/engineering evidence, not semantic agent safety. If the
  trusted journal is unavailable in external benchmarks, do not secretly
  reconstruct it from labels. External AgentDojo research must meet the
  separate prospective baseline criteria in V8 NEXT_RESEARCH_PROTOCOL.md.
- If a robust journal/index design demonstrates no utility/cost trade-off
  versus full scan, preserve the result and move to a genuinely different
  hypothesis (e.g. selective evidence-based abstention on a benchmark with
  observable task context and no privileged safety labels).

V9 is a proposed architecture, not run or verified. Proceed test-first.
