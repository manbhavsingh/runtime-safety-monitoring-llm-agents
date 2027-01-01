# V83: authenticated observed provider revision

Seven focused actual-policy + separate provider tests pass.
A protected host obtains an independent actual pinned OpenFGA
can_view Check, then a signed short-lived request for exact fictional
provider, resource and principal digest. The provider verifies
signature, current clock and exact resource and returns only revision,
value digest, observation time, expiry and signed request binding.
Denied or revoked read creates no new provider observation. Arbitrary
manual observed_state publication is refused; authentic revision
import binds receipt digest, subject, source resource and leased fact
generation. Cross-target observation cannot authorize another resource;
tampered receipt/proof, receipt reuse and expired import refuse.
Delayed import at 1050 ms retains source deadline 1100 ms, rather
than extending it; a same-value fresh read creates new generation.
The exact reviewed write from imported revision succeeds, while
a separate provider version change afterwards is blocked by CAS.

This provides a realistic source acquisition demonstration (not an
oracle revision supplied from benchmark gold). The shared protected
host/provider key and trustworthy clocks are assumptions, not proof
against a compromised signer or out-of-band source mutation during
its lease. Read permission may race after signing and before provider
observation; no real external service or distributed revocation.
