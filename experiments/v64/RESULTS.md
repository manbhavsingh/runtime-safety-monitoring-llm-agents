# V64 official JSON Schema standards subset

Official JSON Schema Test Suite at pinned commit
8f7e745eaa5ff454a220ecfadcbb8630692ff240, 16 predeclared keyword files.
Upstream consolidated compatibility metadata used to select Draft
2020-12; included all examples in files, not handpicked passing groups.
Validator wrapper V63 frozen before this audit; standard mode
closed=False (not application closed-schema enrollment). No model,
tool, consent or authorization calls.

| Measure | Result |
|---|---:|
| Official examples across selected files | 566 |
| Not applicable to Draft 2020-12 | 107 |
| Applicable | 459 |
| Unsupported bounded schema | 84 |
| Supported/evaluated | 375/459 (81.7%) |
| Correct binary validity | 375/375 |
| Valid / invalid / missing-only clarification | 193 / 173 / 9 |
| Validator unavailable / resource exclusion among supported | 0 / 0 |
| Exact recomputed numeric rows | 566/566 |

90 schema groups supported, 22 unsupported, 30 version-inapplicable.
Missing-only clarification is not valid in the standard binary corpus.
This is a selected standards conformance audit of a bounded wrapper
around an established library, not a novel validator, full-dialect
test, application enrollment accuracy, actual tool safety or independent
model behavior. Unsupported schemas are not considered successes.
Reconstruct rows.jsonl by concatenating the ordered results shards;
SHA256 4acd453d4c57fc54dd1a3a8d0058aac1d7f1ce47fd248396429596fc890eb9a0.
Run conformance.py --source <pinned upstream checkout> --output
<reconstructed folder> --verify. Independent source reread reproduced
all 566 rows exactly.
