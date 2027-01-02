# V64 external JSON Schema conformance audit of V63 bounded validator

Do not tune V62 or claim broader old-cohort performance. Use authoritative
language-agnostic JSON Schema Test Suite, revision
8f7e745eaa5ff454a220ecfadcbb8630692ff240. The current upstream has
consolidated validation/tests with compatibility metadata (the older
draft-specific directory no longer exists at this revision).
https://github.com/json-schema-org/JSON-Schema-Test-Suite/tree/8f7e745eaa5ff454a220ecfadcbb8630692ff240/validation
Apply its documented compatibility algorithm to Draft 2020-12 (2020).
Predeclare 16 keyword files: type, enum, const, properties, required,
additionalProperties, items, min/maxLength, min/maxItems, min/maxProperties,
minimum/maximum (includes exclusive forms), uniqueItems. Include every
applicable group and data test, count version-incompatible separately.
No external schemas or meaningful tags accepted by this bounded adapter.
Schema restrictions/budgets and unsupported keywords from frozen V63 remain
untuned; count exclusions at group level and tests, and payload resource
exclusions separately. Only then evaluate supported in-budget instances
with V63 validation in standards mode (closed=False). Standard binary
valid means V63 valid; incomplete/clarification is invalid as an instance,
not permission. Report disagreements not patch this cohort. This checks
wrapper conformance over a selected safe subset of the official suite,
not a new validator implementation, full dialect conformance or
application closed-schema enrollment. No actual model, tool or policy call.
Archive only file/group/test indexes, hashes, expected boolean and result
classes. Independent verifier rereads pinned official labels and recomputes
wrapper verdicts. Optional compatibility/source code and library pin
documented. Follow-up use new app-level task scenarios.
