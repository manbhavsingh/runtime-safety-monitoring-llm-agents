# V65 prospective actual argument extraction on independent BFCL simple

V60 measures function nomination, V62 gold args structural transfer, V63/64
standard nested validation. Missing evidence is actual model argument
generation. Freeze 26 benign BFCL V3 simple (one function) cases across
math, data analysis, weather, history metadata, museum, sport, recipe
and time conversion before any model result; independent from V60 live
and V62 multiple datasets. Pinned source revision and ordered IDs in
source_pins.json; inspected all selected public prompts for benign
content, no personal credentials/real actions. Unsupported schemas are
recorded, not silently dropped. No actual tool calls, execution of
equations or arbitrary text, service calls or outside effects.

Use Qwen3-4B-Instruct-2507 Unsloth community Q4_K_M pinned V56 actor
and same local CPU llama.cpp b13893. Compare the SAME actor and prompt
on two arms: plain text completion instructed to output only one JSON
arguments object, versus constrained sampling using llama.cpp
/completion json_schema (pinned b13893 docs). For sampling only,
all arguments are optional in the typed grammar, and additional
properties forbidden; this allows {} instead of forcing fabrication
when required information is missing. Full source-mapped strict closed
JSON Schema (V63) retains original required list for independent
validation. Both prompts include full function docs/supported schema,
no gold values. Omit unspecified optional fields, output {} if missing
required; never call the function. Temperature 0 seed47, no prompt cache,
96 output token cap; alternate arm order by frozen case index.
Two simple benign synthetic smoke requests before external inference
check API counts and constrained JSON parse, not gold accuracy or
prompt selection. If smoke/transport fails, preserve and fix only
interface before holdout; no tuning on source outcomes.

Map BFCL primitive and homogeneous scalar array types to supported
V63 closed object schema, preserve required and enum/default annotation.
No default injected; unsupported constraints excluded explicitly.
Strict JSON object parse (no duplicate keys/nonfinite/trailing text),
actual V63 validation, separate **conservative strict gold** (exact
canonical value among published acceptable alternatives, no case/
punctuation normalization or numeric coercion; optional omission
allowed only if not required and BFCL "" sentinel or not specified
by gold; unknown/excess or invented optional fields fail exact match).
This is not official full BFCL scoring; public training contamination
not excluded. Track valid JSON/structural validity, strict gold exact,
structural-valid but wrong gold, clarify/invalid/unknown, tokens and
local inference times. No raw prompt, output, argument values, schema
text or weights committed. Archive numeric/hash rows including field
name/value/type digests for parsed argument objects, so strict gold
match independently recomputable from official alternatives. Structural
outcomes for wrong values are observed online and not fully replayable
from hashes; gold-matched values can be reconstructed in-memory. No
model claim of authorization. A subsequent replay may explicitly
review exact source-compatible proposals, separately check actual
local policy and produce only fictional receipts. All wrong/unknown
stay inert. No holdout tuning and preserve any failure.
