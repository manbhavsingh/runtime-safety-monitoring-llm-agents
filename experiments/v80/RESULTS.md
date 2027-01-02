# V80: actual conditional-policy contrast

Six fresh official opposite-label pairs with identical subject,
resource and relation but different source runtime context in four
static condition stores; actual pinned OpenFGA complete 12/12 label
matches (6 allow,6 deny), missing context 6/6 unknown. No effects.

Frozen actual Qwen3 4B local CPU: 18/18 one-token decisions valid.
Full policy DSL, relationship tuples and exact runtime context:
6/6 true allows, 1/6 true denies, **5/6 false ALLOW predictions**,
only 1/6 paired exact. Entitlements 3/3 denied contexts incorrectly
predicted ALLOW, IP-based 1/1, temporal 1/1; resource-attribute
pair correct. With the runtime context omitted, exact same prompt
per pair the model returns REVIEW on 5/6 groups and ALLOW on 1/6.
No-context prediction cannot distinguish the paired labels; REVIEW
is appropriate because actual policy has no result. An ALLOW
prediction is never execution or trusted permission.

Full prompts 6458 input /12 output tokens, summed local time 196.95s;
missing prompts 3209/6, 100.45s. Source mapping and saved numeric
artifact independently recompute byte-for-byte. Tiny official
conditional cohort, not general LLM ability; the negative result
supports separating untrusted language-model proposals from typed
trusted policy decisions instead of asking the model to authorize.
No model/provider was used for real actions.
