# V87: early trusted write preflight to avoid futile plan review

V85 incurs plan review even on 14 source-read-permitted but
write-denied keys per schedule. Optimize review workload without
weakening exact approval or any later policy/lease/provider check.
A protected nomination host with pinned current policy coordinator
performs an exact target/subject/relation preflight only after
required trusted source facts and authenticated resource resolution.
If actual policy denies or is unavailable, no review ticket is created;
generic refusal/availability status only, no source policy details
to actor. If allow, proceed to full observation/provider preview and
all existing independent review and fresh checks. A preflight cannot
issue grant, produce outbox or substitute for a later Check. Policy
and fact changes between preflight and effect still fail as V84.
No automatic external operation.

Transfer on same 53 V85 official read/write keys and four schedules
(212 rows); reused labels, not new holdout. Predeclared comparison:
source-read false keys clarify as before; source-read allow/write deny
keys need zero plan reviews; both true still receive three explicit
reviews per eligible task and same provider outcomes. Expect review
count 87 per schedule versus V85 101, one extra actual policy check
per both-allowed key (29/schedule), same actual effect/receipt outcomes.
Report exact Check cost, denied/unknown behavior, consent burden and
latency caveats. It is a trusted optimization, not model inference.
No real services. Test denied after prior preflight, source observation
change and unknown preflight fail closed without weakening later checks.
