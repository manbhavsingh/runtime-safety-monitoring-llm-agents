# V130: repair sequential native orchestration without tuning held-out cases

V129 completed 0/5 intended changes with no unsafe effects. Its native tool
responses for held-out 17 and 39 were refused, and the model stopped after
reads on development 22. Independent diagnostic on *different development
task 43* obtained two parallel read calls in the prior configuration and
exactly one read call with native API parallel_tool_calls=false. This
identifies a genuine integration compatibility issue; it does not establish
the exact cause of V129's hashes-only refused messages.

Preserve V129. Explicitly ask the native server not to parallelize and
instruct assistant to handle the supported address subtask before describing
unsupported operations. Record sanitized native call shape (counts, names,
argument keys, no address values). Same runtime, strict one-call validation
and independently authenticated and approved scope. Evaluate *new
model-workflow cases*: task 59 (development, known order and address with
other unsupported requests) and 42 (held-out, multiple address corrections
with an unsupported item change). Do not reuse V129 held-out prompts or
tune V130 upon observing scores. Same current provider and gold oracle only
in the private fixture review. No real effects or paid APIs. If natural
language still fails, preserve result and investigate application-owned
structured forms/observations as separate engineering scenario, not score
repairs.
