# V28: Authenticated metadata journal around the contextual MCP boundary

Twelve new tests passed, including real separate localhost MCP client subprocesses, hosted local OpenFGA checks, and injected failures. The full cumulative overnight validator passed 243 tests (includes prior suites and V27 CPU stubs).

The HMAC-linked journal records bounded stages/outcomes, keyed request and context identifiers, and timestamps without raw prompt, argument or identity material. A trusted externally retained checkpoint is necessary to detect terminal truncation; wrong keys, tampered interior events, and wrong anchors were rejected. Concurrent local writes were serialized.

An allowed positive confirmation produces six phases across intent, policy and outcome; a transport context change changes the context tag but not the exact request tag. Negative policy decisions are recorded without dispatch. Injected journal failures before intent/confirmation or before dispatch prevented fictional effects. An injected terminal write failure after a committed SQLite fictional effect returned unknown rather than permitting a blind retry. Trusted exact V17 reconciliation confirmed a single effect and further operations were blocked on the unhealthy audit.

This is local engineering evidence, not fresh independent safety cases, a production logging service, remote checkpoint custody, a transactional guarantee across databases, or protection against a compromised host/key/checkpoint holder. Current journal validation scans the full chain per write; scalability is untested.
