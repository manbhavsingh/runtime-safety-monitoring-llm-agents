# V98: durable coordinated exact policy mutation operator

V97 has a provider-local signed epoch fence. Implement trusted,
single-local-journal operator that persists exact mutation intent before
fence, verifies signed fresh closed status before actual OpenFGA mutation,
persists started state before mutation request, verifies authoritative exact
unconditional tuple readback and expected actual policy Checks, and only
then requests reopening the next provider activation. Unknown mutation
response is never replayed automatically or reopened from current state
alone: explicit trusted quiescence plus exact readback is required.
Lost close/open responses recover by idempotent signed transition request
and fresh nonce status. Intent journal stages authenticated by distinct
administrator key; mismatched or tampered journal fail closed. Local
processes share one locked journal; admin out-of-band operations and
separate journals are excluded. No distributed consensus or universal
linearizability. Single cooperative fictional provider and actual local
policy, no real systems.
