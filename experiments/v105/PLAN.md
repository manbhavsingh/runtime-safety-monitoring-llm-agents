# V105: minimize trusted conditional context disclosed to the delivery worker

V104 signs the full conditional context in the observation and therefore
includes condition values inside the worker's guarded capability. The
worker only needs the exact signed commitment. Pivot to a provider-owned
salted context commitment: each authorized publication creates fresh
random 256-bit salt, the current context state seals raw context+salt,
signed observation carries version and commitment but no values or salt.
Separate trusted host-only response returns the witness (context+salt);
host verifies its commitment against the signed observation before the
actual FGA Check. Issuer guard includes only signed observation/request
and exact ticket digest. Provider re-verifies receipt and independently
recomputes commitment from its sealed current state, then actual FGA
Check and CAS under the same context transaction. This is data
minimization, not full confidentiality (trusted host/provider still know
context, no live network or production isolation). A random salt prevents
simple offline guessing of low-entropy values without the witness.
Old V104 proof format, wrong salt/values, stale same-value context and
forced negative context must fail closed.

Repeat exactly the V104 six groups and five schedules. Compare semantic
effects, actual checks and observed versions to V104. Assert no raw
"context"/"salt" fields in worker pair. Record serialized pair byte
counts on identical current source types in both architectures;
no timing or generalized privacy claim. Add focused tamper/nonce/role/
expiry/historical/concurrency tests; preserve prior results. All fixture
data remains local and only hashed source labels/numeric results archived.
