# V118: explicit native-subject to conditional-source mapping

V108 pins one native resource and one independent conditional source scope but
assumes the configured source scope represents the authorized native subject.
For the original single-subject fictional fixture this is explicit setup.
Before using the architecture for multiple subjects, the mapping must
be enforced rather than inferred from the independent policy result.

Extend the single-resource provider with a sealed mapping covering exact
native store/model/namespace, native subject, object, provider resource and
conditional scope digest. Native guard already signs subject/object/authority;
conjunctive guard signs its base plus conditional scope digest. Require the
configured mapping at both trusted-host preview/persistence and provider
guard verification, even if native and conditional Checks otherwise true.
No actor argument can select or supply the mapping. No cross-tenant real
resource. Tests: Alice/Bob both actually native-authorized; old V108 controlled
fixture with Bob native and Alice-designated conditional scope commits if
mapping is assumed; V118 rejects Bob through host review and provider even
when a structurally signed fixture wrapper is deliberately constructed;
Alice retains one exact verified effect, Bob can retain utility only when
independently configured Bob mapping; wrong mapping cannot restart.
This is still one mapped native principal/resource per provider; no threat
claim against an issuer/admin compromise, arbitrary external context semantics
or production multi-tenancy.
