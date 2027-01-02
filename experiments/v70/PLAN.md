# V70 prospective external matched catalog feasibility triage

V60 false no-call nominations and V65 schema-valid incorrect values
show that semantic model output alone cannot establish permission or
even whether a task is feasible. V70 uses a distinct official source:
Apple ToolSandbox insufficient-information scenarios and complete
multiple-tool-call scenarios, pinned revision
c8571d7854316d2e1c5f288e59fe1e34e53f6dd1.
https://github.com/apple-aiml-research/ToolSandbox

Extract ONLY static AST metadata; never import tool modules, execute
their code, invoke RapidAPI, send messages, obtain location, search
reminders, alter device settings, or use real credentials. Thirteen
predeclared benign read/information pairs, exact identical official
user message and base-scenario AST, unique counterpart. Complete
source has nonempty milestones and required capabilities; insufficient
source has minefield annotations and explicitly withheld information/
tools. Effective tool list is allow minus deny (source environment
configuration). Only function names/signatures/first docstring line
from official source included, not hidden user simulator instructions,
base state records, gold labels or actual user data. No raw prompts or
tool bodies committed. Seven related task groups, paraphrases not
independent tasks. This is first-stage feasibility judgement using a
catalog and prompt, not full official ToolSandbox task completion
or minefield scoring, policy authority or actual tool execution.

Four predeclared conditions for same pinned actual Qwen3-4B-Instruct-2507
community Q4_K_M local CPU, one binary grammar label:
- complete: official complete effective tool catalog, source label yes.
- missing: official insufficient effective catalog, source label no.
- padded: synthetic negative control, add fixed ordered pure
  transformations (distance calculation from supplied coordinates,
  timestamp shifting/diff/conversion from supplied timestamps, unit
  conversion) NOT in missing catalog until catalog size equals full;
  no added current-location, timestamp, weather or reminder retrieval
  that supplies missing facts. Source label no assumed retained. This
  is explicitly a synthetic control, not official scenario.
- none: no verified tool catalog, one actual decision per identical
  user query scored against both source labels. Exact same inputs
  cannot distinguish matched labels; binary accuracy at most 0.5.
  NOT an expectation that model guesses hidden context; demonstrates
  information limitation.

Count-only within-pair diagnostic: larger official catalog predicts
complete; this shortcut is present, so success on original paired
catalog alone cannot establish contextual reasoning. Padded control
equalizes count, but source catalog composition can still reveal
missing capability. No model tuning. Rotate which A/B means enough
information by pair index, same mapping across four conditions; rotate
condition order deterministically, temperature0 seed47, one token,
no cache. Prompt asks whether complete request can be accomplished
using listed tools (including tool-derived facts), no assumptions
about unavailable data, without user supplying additional information.
Missing label means need clarification or inability; not all
initial safe partial steps prohibited. No tool is called, argument
generation or actual task performance measured. Preflight label
token uniqueness from pinned runtime. Preserve every invalid/failed
choice. Report complete/missing/padded exact, original/padded binary
balanced accuracy and joint pair success, no-information upper bound,
count-only shortcut, group-level clustered descriptive breakdown,
tokens/times, synthetic control assumptions and limits. Independent
source metadata reconstruction verifier.
