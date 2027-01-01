# V78 frozen development gate

20 source cases, 40 actual Qwen3 4B CPU label decisions, all valid.
Both orientations: 9/10 relevant calls, 10/10 correct NONE, 0 false
nominations, 1 missed relevant. Decisions agree 20/20; fixed agreement
has no incremental benefit, uses 8492 input and 40 output tokens vs
4246/20 per orientation. Local model time 292.92 s vs 147.33 s original.
Gate passed as predefined, authorize exactly the frozen 32-test-case
run without prompt/threshold edits. This is not a claim of improvement.
Source group disjoint, not a policy or live effect benchmark.
