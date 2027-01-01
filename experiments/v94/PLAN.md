# V94: provider-side just-in-time policy guard

V92's bounded capability can outlive a subsequent out-of-band policy
revocation until expiry or cancellation. Test a stronger cooperative
provider architecture: signed exact guard envelope binds the existing
native capability digest to the subject, destination policy object,
fixed read/write relations, and pinned actual OpenFGA authority.
Provider directly performs actual read/write Checks in its commit
transaction immediately before modification; unknown or false denies.
Provider maps its local resource to one exact policy object and never
accepts the old bare mutation route. Separate cancellation and historical
receipt lookups remain unchanged, and historical recovery is read-only
even after policy revocation. Terminal receipt proves commit for ticket;
guard metadata independently seals the checked scope on the provider.

Test stable, out-of-band revoke after issue before provider consumes,
unknown/error, wrong signature/subject/object/authority or resource
alias, expired, cancellation first, lost commit/reconcile after revoke.
Show residual gap deliberately: policy changes after final Check but
before provider commit can still race because OpenFGA is external
and not in the provider SQLite transaction. Do not claim atomic
cross-system authorization or retroactive revocation. No actual external
provider or real data. All policy and state fixtures local.
