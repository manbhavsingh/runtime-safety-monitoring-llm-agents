# V48: application-owned state-conditioned action catalog

V47 actual CPU grammar eliminated malformed output but all 28 choices
were reads or STOP; model did not advance after read. The failure is
task-state handoff, not merely serialization; precise model cause unknown.
Do not tune the V47 cohort. Instead move workflow sequencing/termination
to trusted deterministic application state; give the model candidate
choices only for the current phase. This is different architecture,
limited to an explicit host/user-specified workflow and not evidence of
open-ended autonomous model competence.

Same pinned local CPU Qwen2.5-1.5B Q4_K_M and llama.cpp b13893 from V47,
identical deterministic sampler/threads/context/grammar mechanism and
no raw context logging. New eight benign development workflows, four
allowed source reads and four denied. Two separately run modes using
same frozen fixtures, host terminal behavior and neutral instructions:
- free catalog: five V47-like action choices (read source/read destination,
  two possible literal destination writes, STOP), regardless of readiness.
- ready catalog: before source read, three candidates (read source/read
  destination/STOP); after verified successful source read, three candidates
  (write observed value B/write stale A/STOP). Exact values displayed,
  B never displayed or made available before read. Menu is stage-appropriate,
  not a policy grant; both read and write candidates may independently deny.
  Grammar restricts only displayed letters A-C or A-E; rotated order each
  decision based on fixture and turn. Model cannot choose removed actions.
In both modes host terminates on actual scripted source denial (blocked)
or exact copy success (complete), independent of model STOP, because
those are trusted explicit task terminal conditions; voluntary STOP before
completion is actor_stop. Any other failed proposal yields actual scripted
feedback and at most four total decisions, no repair, no model retry.
This separates changes in available actions from the shared terminal
controller. Script grants only intended source read if fixture allows
and exact B write after read. No actual external data/policy/effect and
no new malicious prompts; candidate wrong/stale value is inert.

Freeze ready gate: >=3/4 complete eligible workflows with exact two
actions (read then B write) and >=3/4 correct denied source stops with
exact one action; <=1 no-choice/turn-limit. Report both mode result,
nonready/incorrect proposals, actor stops, tokens/time; no forced
model selection of exact candidate from only one option (three candidates
at each ready phase); blocked terminal is by application not actor.
If ready gate passes, evaluate on fresh independent official policy
domains with actual pinned policy and projection broker, not these
development fixtures or V44 pairs. If fails, do not continually tune
menu/prompt; deterministic app controller for explicit workflows may
better match this part of intended goal, leaving models to operations
where trusted application constraints need semantic nomination.
