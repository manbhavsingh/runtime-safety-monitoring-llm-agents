# V118: explicit subject-to-conditional-source mapping

V108 enforced one fixed provider resource and conditional scope but assumed
the source scope corresponded to that single native principal. Before
expanding to multiple principals, V118 pins native authority, native
subject/object, provider resource and independent conditional-scope digest
in authenticated provider metadata. The trusted host checks the mapping
before preview/persistence; provider validates the exact mapping from the
signed base guard and pinned conditional scope independently.

Five focused actual local tests passed. Both fictional native Alice and Bob
have actual read and write permissions; the independent official conditional
scope evaluates true. In the controlled expansion of V108 to Bob with an
Alice-designated scope, a structural wrapper produces one effect because
the semantic mapping is not enforced. V118 refuses the mismapped Bob
before host conditional review/persistence and also at provider even when
a structurally signed fixture wrapper is presented. Correct Alice and
independently configured Bob mappings retain one verified fictional effect.
Wrong mapping cannot reopen provider. A test-only variable shadowing bug
in the initial legacy comparison was corrected, and all five tests reran.

This is a narrow, preconfigured native identity-to-source mapping, not
automatic identity resolution or arbitrary multi-tenant authorization.
The source policy remains a fictional additional predicate, not a real
identity permission. Trusted roles, full rollback and unmediated policy
mutations remain outside guarantees.
