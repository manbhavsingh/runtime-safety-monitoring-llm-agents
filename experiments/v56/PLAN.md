# V56: cross-model replication of V55 semantic nomination

V55 actual 1.5B model worse than lexical on synthetic prospectively frozen
requests. To distinguish model-specific performance from protocol limits,
repeat the identical 16 V55 requests/candidate texts, label order, prompt,
grammar, fixed seed, sampler, local CPU runtime, explicit admission fixture
and deterministic execution with a different instruction model. No prompt
changes, threshold updates, new case selection, or tuning after outputs.
Use Qwen/Qwen3-4B-Instruct-2507 base, third-party Unsloth GGUF Q4_K_M
published repository unsloth/Qwen3-4B-Instruct-2507-GGUF, exact Apache-2.0
revision a06e946bb6b655725eafa393f4a9745d460374c9,
SHA256 3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597,
size 2,497,281,120 bytes. This is explicitly a community quantization of
the original Qwen 4B instruction model, not an official Qwen GGUF release.
Use the exact already verified llama.cpp b13893 CPU runtime, model's own
chat template, one grammar label, 2048 context, four threads, seed 47,
temperature 0, no cache. Model hash must match before startup.

Run actual new actor 16 times, do not re-run lexical or Qwen1.5B. After
local execution independently verify/join with immutable V55 lexical
rows and compare actual summaries against original Qwen1.5B results.
This is same synthetic development cohort, cross-model replication only,
not a new independent benchmark or claim that parameter size alone
causes differences. Simulated independent intent reviewer still rejects
wrong/ambiguous proposals; actual OpenFGA and exact selected fields
constrain resulting fictional effects. No real service/data. Preserve
negative result if any. No paid API, GPU or Mac installation.
