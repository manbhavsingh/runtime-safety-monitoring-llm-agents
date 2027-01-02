# V107: protect the conditional context witness returned to the trusted host

V105 removes raw context/salt from a worker capability, but the signed
observation request included in that capability can be retried on the same
fictional HTTP endpoint. The V105 response could disclose the full witness.
Field minimization alone is therefore not confidentiality even in this fixture.

Extend the standalone V105 provider: encrypt the witness to an independent
32-byte host/provider key using library AES-256-GCM, fresh random 96-bit nonce,
and AAD binding the exact signed request, signed receipt and protocol domain.
Pin the key identifier in signed provider metadata. Return ciphertext, receipt,
nonce only; request replay may return fresh ciphertext but never plaintext.
The host verifies signatures, expiry, exact protocol shape, AEAD and salted
commitment before performing actual policy Check. Provider still independently
checks current policy/context and CAS. Worker wire/capability remains unchanged.
No production key management, TLS, full V99 integration, OS isolation or
network-adversary claim. The trusted provider/host still know raw context.

Freeze tests before implementation: existing V105 fixture demonstrates one
local repeated request response containing witness; new provider repeated
requests contain ciphertext only, wrong key/AAD/tampering fail closed, restarts
with changed key fail, legitimate committed and stale denied effects retained.
Repeat all 30 existing V105 schedules, compare identical semantic fields,
including actual policy Checks, excluding additional encrypted-wire metrics.
