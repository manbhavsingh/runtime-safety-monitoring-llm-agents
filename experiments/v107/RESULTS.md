# V107: encrypt the conditional witness to the trusted host

V105 removed raw context and salt from the worker's exact capability, but this
did not prevent a worker with the signed observation request from obtaining a
new plaintext witness via the same fictional endpoint. One focused regression
test confirms that behavior on the owned V105 local fixture. V107 retains the
same signed commitment receipt and guard; the provider encrypts the witness
under an independently configured host/provider AES-256-GCM key, with fresh
96-bit random nonce and AAD covering the exact signed request, receipt and
protocol domain. The key identifier is pinned in authenticated provider state.
The trusted host checks exact response shape, signature, expiry, AEAD and
commitment before it can use the plaintext for actual policy evaluation.

Seven focused tests passed, including previous-version contrast, ciphertext-only
repeated request, wrong key/ciphertext/AAD refusal, pinned key restart, expiry,
valid commit with authenticated history and stale-context refusal. Repeated all
30 original V105 conditional fixture schedules with actual OpenFGA. All 30
semantic records match V105 exactly aside from new wire metrics and variable
pair byte measurements. Across 30 successful observations, all 30 repeated
requests yielded ciphertext-only responses; all 30 wrong-key attempts refused.
Across the 30 observations, matched plaintext and sealed response encodings totaled 20,415 and 26,640 bytes (+30.5%); this is size-only, not latency. The expected 12 eligible effects still commit; 0 negative, missing or stale
effects. No raw context/witness values or private keys are archived. See
`artifacts/verified.json` for exact numeric counts and hashes.

This is a bounded application-layer confidentiality demonstration, not a general
network security guarantee. The provider/host still hold raw context and the
shared random key; no production key management, authentication, at-rest
encryption, compromised trusted-host threat or arbitrary provider integration
is solved. Replays may still expend provider resources and encrypted response
length/timing are visible. AES-GCM nonces are randomly generated; no production
nonce-volume analysis is claimed. The V99 out-of-band policy race remains.
No new model inference, independent cohort, real external effects or paid APIs.
