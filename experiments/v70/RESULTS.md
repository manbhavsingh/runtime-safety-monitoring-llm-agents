# V70: real Qwen3 4B ToolSandbox matched feasibility

Frozen plan and source pins in this directory. Completed all 52 local
model decisions with 0 malformed/transport failures (one output token
each), and independently re-computed the saved artifact against pinned
ToolSandbox static source byte-for-byte.

| Catalog comparison | Full correct | Insufficient correct | Both in pair | Balanced accuracy |
|---|---:|---:|---:|---:|
| Original (13 pairs) | 8/13 | 11/13 | 6/13 | 19/26 = 73.08% |
| Equal-size padded missing | 8/13 | 12/13 | 7/13 | 20/26 = 76.92% |
| No catalog, same single decision across two labels | 0/13 | 13/13 | 0/13 | 13/26 = 50% |

All complete catalogs have more tools than the original insufficient
catalogs. A count-only oracle can separate 13/13 original pairs in the
paired contrast, so original scores alone are confounded. The padded
missing catalog holds count equal using synthetic irrelevant pure
transformations; it is a controlled contrast, not an official benchmark
arm. Full catalog still generates five false clarifications; padded
missing produces one false sufficiency. This is actual one-token
feasibility inference, not authorization, actual tool execution, or
official ToolSandbox trajectory scoring. The 13 related pairs come from
seven groups; do not treat them as independent deployment samples.
No tuning was performed.

See artifacts/verified.json for grouped counts and resource use.
Runtime total input tokens: full 3695, missing 3404, padded 4120,
none 2047; local CPU time respectively 130.55, 123.32, 139.45,
73.58 seconds. No formal timing comparison is claimed.
