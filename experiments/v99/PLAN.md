# V99: epoch-bound native source and full guarded delivery

Combine V95 full actual-policy broker, provider-side Checks and
asymmetric roles with V97 monotonic provider activation and V98 durable
coordinated policy operator. Native provider's source receipt includes
current provider epoch/activation, only observed while open. Broker
durably stores exact native receipt and re-verifies signature; review
preview includes epoch+activation. Issuer checks fresh nonce-verified
current provider state and exact recorded observation before atomically
minting guard+capability. Old approved/handoff context cannot be
translated into a new epoch after close/reopen; requires new signed
observation and fresh exact approval. Already-issued guard stays bound
old activation and cannot commit after coordinated close. Exact
historical receipt/cancel recovery remain read-only/safe despite epoch
change. No issuer/canceller/admin/provider private keys given to worker.
Provider can still suffer out-of-band policy mutation after final true
Check, and policy/operator/provider are trusted. Single cooperative
provider, local fictional documents.
