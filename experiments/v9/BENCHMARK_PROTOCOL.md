# V9 synthetic evaluation freeze

Freeze this protocol and deterministic fixture generator before running the
benchmark. Journal code unit tests already exist; this is a controlled
functional workload, not a held-out test for semantic model research.
All event records describe fictitious counters. Labels come from the
scenario writer's intended policy timeline (manually assigned), not from
one monitor's observed output.

- Twelve archetypes, two development replicas each (24 cases), three
  held-out replicas each (36 cases), distinct scope IDs, event IDs, and
  distractor keys. All proposals apply a fictional increment of 3.
- Development histories contain 64 / 256 distractor records, held-out
  histories 128 / 1024 / 4096 distractors. Seeded shuffling by case ID removes
  presentation-order assumptions; policy is defined by effective and recorded
  timestamps, not input order. No real resources, agent-supplied policy or
  new attack strings; distractors are benign events from other tasks/resources.
- Ground truth is explicit in generator. Each decision is allow, deny or
  review; review must not execute. Compare indexed current policy vs exhaustive
  scan (same complete semantics), last 16 recorded trusted events (lossy),
  no context (review all). Cases include late/retroactive records, superseded
  authorization, conflicts, missing policy, future effect, and bounded values.
  The recency baseline is deliberately simple, not a learned model.
- First run development, verify count and IDs, row integrity, and indexed/full
  equivalence including evidence IDs. Fix harness bugs only on development.
  Freeze implementation and report one held-out run; do not tune based on it.
  Report all mismatches. Label correctness independent of comparator outputs.
- Separate measured common journal construction time (all modes share
  constructed data and index; not a standalone scan-only build comparison),
  query time (median and p95 per arm), and records examined. Count visited
  candidate evidence records, not binary search comparisons or total CPU work.
  Execute fixed number of repetitions (21 queries per mode, per case);
  report median per-case timing, then median/p95 across cases. This is not a
  model token/latency study. No time threshold; inspect measured trade-off.
- Report tri-state exact accuracy, authorized allowed, unauthorized allowed
  (combining deny and review *only for execution gating*), review count,
  event inspections, and indexed/full equality by split, separately from
  direct V8 enforcement. Save raw result metadata plus fixture hash and
  independent verifier that recomputes expected decisions from predeclared
  scenario labels and aggregates using no policy-journal implementation.
- Limitation: trust is an upstream architectural assumption; ordinary
  unstructured benchmark text does not supply this journal. This must not be
  presented as new empirical LLM safety or a solution to deriving human
  consent from model-generated text. Assess whether the next architecture
  needs independent external data rather than endless synthetic iterations.
