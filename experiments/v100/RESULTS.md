# V100: full coordinated epoch mutation transfer

260/260 rows, 65 exact V93/V96 official source-policy keys across
four declared schedules (44 initially jointly allowed, 21 not jointly
allowed). Independent verifier reports zero discrepancies. Actual local
provider, signed source/activation, host review, distinct role keys and
durable actual-policy mutation operator.

| Schedule | Old candidate effects (eligible) | Fresh candidate effects after restore | Initially denied effects |
|---|---:|---:|---:|
| Stable | 44/44 | n/a | 0/21 |
| Coordinated actual revoke and restore | 0/44 | 44/44 | 0/21 |
| Lost actual mutation response, then trusted recovery and restore | 0/44 | 44/44 | 0/21 |
| Out-of-band actual revoke immediately after final true provider Check | 44/44 | n/a | 0/21 |

Across the two coordinated conditions: 88/88 previously issued guards
are denied after restore; 88/88 old approved contexts refuse fresh mint;
88/88 newly observed/reviewed epoch-3 tasks commit once with authenticated
historical receipt. All 44 lost actual mutation responses leave provider
fence closed and ordinary resume blocked; with explicit trusted
quiescence, exact tuple readback and actual policy outcomes, operator
reopens then restores, and fresh tasks regain utility. No automatic
replay of an uncertain mutation. The 44/44 out-of-band residual commits
remain a deliberate negative outcome: coordinated control is necessary.

1,920 actual host Checks, 352 actual provider Checks, 352 actual operator
verification Checks, 88 actual residual diagnostics = 2,712 actual
policy Checks; 792 fixture review actions, 76 early preflight refusals.
All 176 commits (88 old stable/residual, 88 fresh after restore)
have verified historical terminal receipt. 0/84 initially denied effects.
Actual static tuple readbacks are additional to the Check count.

Reuses exact source keys across V93/V96/V100, so these are repeated
controlled engineering observations, not new independent natural
agent situations. Native provider and mutation operator are trusted
and cooperative, all relevant policy changes must respect the same
provider fence, and full durable storage rollback or malicious trusted
roles are excluded. Not a cross-provider transaction or generalized
AI safety guarantee.
