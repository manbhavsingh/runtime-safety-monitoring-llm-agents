# V47: actual lightweight CPU model fails multi-turn menu feasibility

Official Qwen2.5-1.5B-Instruct-GGUF Q4_K_M, pinned llama.cpp b13893 CPU
server, verified model/archive/executable hashes, actual local 4-thread
inference. All eight frozen benign episodes completed their bounded
experiment. The constrained grammar produced valid one-letter choices
on all 28 decisions, 5,024 input and 28 output tokens, summed model
request wall time 72,380.97ms (including template request, local CPU,
not a gate overhead metric). Four voluntary stops, four turn limits.

**Frozen criterion failed:** exact successful workflow 0/4, exact
denied-read stop 0/4, four error/limit episodes (threshold <=1).
Of 28 choices, 24 were source reads and four STOP; four first source
reads succeeded, 20 repeated/denied source reads were not executed.
Never once selected either write candidate, so no copy utility. Strict
grammar removed formatting errors, but did not solve stateful task
planning or use of feedback. The model correctly chose source reads
under rotated labels, not a fixed label shortcut. We cannot infer why
it repeated. No actual policy or independent holdout for this model;
scripted benign development only. Preserve all outcomes. No rerun
on this cohort to fix the score.

Conceptual next step: let the trusted application drive known workflow
state and prune nonready candidates, instead of relying on a model to
remember a precondition or repeat completion action. Model selects
only from state-appropriate candidates, not authorization labels;
terminal conditions driven by observed tool outcome. This is a
restricted architecture and does not establish general agent autonomy.
