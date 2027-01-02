# V82: exact compound consent, controlled comparison

One integrated test runs nine fictional scenarios using actual local
OpenFGA, a separate actor subprocess and a conditional provider:
same known authorized task under separate and opt-in compound consent,
plus wrong args, denied policy, no compound consent, stale context,
tampered compound seal, local rollback and actual permission revoked
after initial proposal. Exact semantic verifier passes.

Separate: 3 explicit fixture review actions, 3 actual policy checks,
one provider mutation. Compound: 1 explicit opt-in fixture review
action, same 3 actual checks, one provider mutation. All seven other
compound scenarios preserve provider version 1. The compound preview
explicitly authorizes exactly one local intent and permanent actor
closure with bounded exact delivery; normal plan approval or wrong
fingerprint cannot activate it. The protected runner uses the same fresh
policy and effect confirmation machinery, then handoff, not an actor
self-approval. Local rollback leaves no dispatch. Separate consent
remains the default alternative.

This is only a fully specified controlled task. It does not measure
real-human review quality or generalized productivity. Never use a
compound approval to silently authorize a future unknown action.
No real services, distributed post-send atomic revocation or broader
authority.
