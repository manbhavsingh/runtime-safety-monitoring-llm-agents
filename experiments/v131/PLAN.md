# V131: application-owned structured task forms (a different interface)

Natural-language multi-turn agent behavior is separate from enforcement.
Provide an alternative application integration that does not ask a model
to invent or repeat a sensitive full address. The authenticated user enters
an exact target/address as an application-side form; the model sees a
scoped read tool and one opaque form-reference nomination tool only.
The application advertises only the currently admissible tool (inspect until read, then nominate); the model still chooses whether to call it. Host verifies read-before-nomination, exact form ID and one nomination per
single form. It maps the trusted application-owned form to the real V128
HTTP proposal; the separate user review confirms the exact preview and the
provider enforces its own scoped, one-use transaction. Actor cannot alter
the form fields or issue consent. Real interactive console requires a human
to confirm the exact fingerprint; automated fixture approval is explicitly
separate and only for benchmark-derived synthetic forms.

This is NOT a repair or rerun of the natural-language benchmark score and
not generalization to held-out task intent. Use one exact source address
action each from tasks 34 (development), 43 (development), and 42 (test),
selected as existing reference form material before inference. Since exact
desired action is supplied to the trusted form, report model-driven workflow
completion, not model planning accuracy or official benchmark reward.
For each form run fresh actual Qwen3-4B native sequential calls: inspect form,
nominate exact opaque form ID, separate fixture confirmation, verify durable
actual address state and all unrelated records. Three fresh form interactions
and up to four model turns each. Tokens, timing and native refusal recorded
without exporting addresses or credentials. Do not tune or redo on failure.

Additional deterministic tests before implementation: no read/mismatched ID,
read then exactly one nomination, second submission blocked, explicit
interactive decline and authorization separate. All local, no live retail
account/action, no production identity claim.
