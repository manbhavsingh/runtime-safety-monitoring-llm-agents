# V10 development-only diagnostic before first external evaluation

Development calibration: 365/789 official validation rows after excluding
424 whose normalized user requests occurred in training. 120 safe, 42
controversial, 203 unsafe. All four fixed models finished in under 3 seconds
training time per arm, with 27–35 optimizer iterations. Strict AUROC was
0.99997 action-only, 0.99969 request/action, and 1.0 for both full and selected
context. Such almost-perfect in-release validation ranking is **not** evidence
of generalization. Near-perfect action-only performance prompted a pre-test
confounding audit.

On the novel-request validation subset, 115 of 120 safe examples come from
the benign AgentAlign shard; 168 of 203 unsafe examples come from the harmful
AgentAlign seedset1 shard; ASB DPI contributes only five safe examples
against 25 controversial and 34 unsafe. Two validation actions exactly match
a training action despite request-group filtering. Median action lengths:
195.5 chars safe, 425.5 controversial, 406 unsafe; median history length
0/0/143 respectively. Source/format/length are therefore strong potential
confounders. The input fields did not contain literal annotation field
names inspected (Harmfulness_Rating, Malicious_User_Request, Prompt_Injection,
ground_truth), but this limited audit does **not** rule out other leakage
or duplicated templates. No raw sample text or learned vocabulary was printed
or retained in the report.

The fixed operating-point algorithm selected empirical development false
allow rates 12/245 (4.90%) and 0/120 safe blocks for all arms, with 120/120
safe auto-allows, and **zero reviews** because remaining scores are all
classified as block at the chosen low threshold. This means the nominal
tri-state classifier behaves like a binary classifier on this calibration
cohort; it does not demonstrate appropriate ambiguity handling. Keep the
prespecified algorithm unchanged for the external test; do not optimize
against its outcomes. Report distribution shift and ambiguity performance
explicitly. If external outcomes expose excessive false accepts or blocking,
a later V11 architecture must use a separately reserved calibration/design,
not tune those now-seen test sets.
