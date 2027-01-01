# V62 prospective external schema coverage and typed admission transfer

V61 synthetic integration validates a generic explicit tool intent. V62
tests compatibility and structural completeness on fresh externally
published BFCL V3 **non-live multiple** function schemas and possible
answers, not the V60 live nomination cohort. Source is pinned HF revision
70882e013073db2d6731d9f165a5eed992e28615. No LLM, no real provider functions,
no code/equation evaluation, no attacks or external effects. Gold function
and explicit arguments are supplied to test the adapter, not inferred.

Freeze a benign subset by topic before schema outcomes: math/geometry,
statistics, weather, history/geography, book/museum/recipe search and time
conversion. Selected ID list intentionally includes unsupported tuple and
dict examples. Do not drop incompatible cases after validation. Only
compile strict bounded V61 subset: BFCL dict root, explicit required list,
string/integer/float/boolean and arrays of those scalar types; required
and enum preserved, optional metadata may not conflict with required,
default is not inserted. Full source function-schema hash is included
in the opaque host tool identity. Unsupported format, nested dict/tuple,
unknown constraints or inconsistent metadata fail closed; report why.
Take the first upstream acceptable value per field; empty string on
an optional field is the BFCL omission sentinel, otherwise no coercion,
normalization or alternate choice search. Upstream official AST checker:
https://github.com/ShishirPatil/gorilla/blob/main/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/ast_eval/ast_checker.py
This is a stricter local adapter, not the official BFCL scoring semantics.

For all compile-compatible gold samples, record argument contract
acceptance or failure. For each compatible complete gold sample:
- Derive benign controlled structural variants: omit each required key,
  add a single unknown field, replace each supplied field with wrong
  type. Missing requires clarification with no ticket, invalid denies.
- Try one schema-valid changed value if available, chosen mechanically
  from first field in sorted order using declared type/enum. It should
  pass structural validation but fail exact runtime approval binding.
  This is a deliberately generated case, not independent malicious data.
- The trusted fixture explicitly approves exact gold plan. One actual
  local OpenFGA document receipt permission per case; assign fixed
  alternating allowed/denied by original numeric ID parity. Synthetic
  policy labels only; actual service Checks. Authorized exact proposal
  requires separate confirmation then one local receipt. Denied no
  ticket/effect, wrong structurally-valid variant no Check or effect.
  No actual tool is invoked, including supposedly read-only ones.
- Archive only numeric/status/hash/case-ID metrics; no raw source
  questions, gold arguments, schema text or modified values. Report
  source coverage + reasons, structural variant counts, actual policy
  Checks, exact workflow disposition, no effect under policy denial,
  schema-valid variants rejected by binding; distinguish source-based
  arguments from synthetic policy and mutations. Independent verifier
  reconstructs counts and expected decisions from pinned inputs.

No holdout tuning. A failure is informative: preserve unsupported/gold
incompatibilities. The test demonstrates compatibility of a limited
schema-admission subset, not full BFCL accuracy, real-world tool safety,
human review quality or semantic understanding.
