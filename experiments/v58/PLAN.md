# V58: independent clarification and correction, not model self-repair

V55 and V56 show that rejecting a wrong model nomination preserves safety
but loses task completion. Even the new 4B actor nominates three plans
on ambiguous requests. Practical user-facing task admission should
permit the trusted reviewer to supply explicit clarification or correct
an erroneous proposed scope without treating either act as implicit
authorization. Add protected AdmissionHost extension (not an actor API):
(1) replace a **pending** exact inspected review with explicit corrected
source/destination/approved field set supplied by the trusted host,
matching old owner, current review fingerprint and unexpired ticket;
invalidate old ticket as superseded, new task ID and new immutable preview,
no execution before a separate affirmative approval of new fingerprint.
(2) allow trusted structured clarification/nomination when no model plan
exists, requiring usual preview and explicit affirmative approval.
Invalid correction or mismatched/expired/cross-owner review cannot
change any active scope. Once admitted, an old plan cannot be silently
edited; explicitly close/revoke and start a new review if required.
No auto-approval, no model inferred human clarification. Existing actual
policy, admission seal, selected-field projection and independent exact
write confirmation unchanged. No new actor-facing replace/clarify HTTP
route. All values/effects fictional, trusted local controls only.

Frozen actual localhost tests: corrected pending plan creates independent
new scope, old ticket status superseded and cannot approve even if old
fingerprint remains valid, corrected preview has changed fields/target,
no prior scope effect, extracted field-only projection and exact consent
after new explicit approval. Invalid/cross-owner/expired replacement
does not activate; approval replay not possible; host clarification creates
review without automatic execution, actual policy deny still blocks.
Separate transport cannot replace/approve review. Test operations bounded
by original session limits. Preserve edit/clarification provenance at host
review layer, not claimed semantic understanding. A later fixture review
replay could quantify recovery versus extra user decisions; correction
requires genuinely supplied exact intent.
