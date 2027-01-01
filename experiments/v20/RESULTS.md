# V20 integrated typed authorization gateway, local demonstration

This combines V8 durable transaction, V14 exact review, V16 bounded proposal/status HTTP, V17 historical recovery and V18 typed capability registry in one runnable fictional local service. No earlier module changed. No real network tools, credentials, provider calls, or external effects.

## Interface

Only localhost `POST /v1/propose` and `POST /v1/status` exist, using the V16 bearer session and bounded strict JSON handler. Agent can propose:

```json
{
  "tool": "typed.write",
  "resource": "draft",
  "arguments": {
    "provider": "archive",
    "account": "account-1",
    "kind": "document",
    "content": "fictional draft"
  },
  "request_id": "example-1"
}
```

`typed.read` omits content. The resource is just a reference; the host resolves it through a trusted registry, checks exact capability, and retains immutable review details. No client-supplied scope, object ID, source or approval is accepted. The client can observe a review ticket and poll status but not approve or inspect trusted authority. Only independently trusted host functions issue/revoke scoped capabilities, inspect exact typed object and frozen candidate, confirm, and reconcile. Gate review due missing scope does not obtain permission merely by confirmation. The exact effect is a local SQLite counter; no real files are read or written by the proposed tools.

## Demonstration and verification

```bash
python -B experiments/v20/typed_demo.py
cd experiments/v20
python -B -m unittest test_typed_service test_typed_demo -v
```

Separate actual client subprocesses hit the loopback HTTP endpoint. The demo produced `demo_output.json`:

- Authorized read 200, same-name different account read 403; wrong-account write 403, no review ticket.
- Authorized write 202 proposal, 202 pending poll, 200 confirmed; fictional effect was 0 before and 1 after explicit trusted fixture confirmation; repeated confirmation leaves 1.
- Deliberately lost response after a different committed fictional write: status applied=null (unknown). Trusted host retained exact ReviewDetails and Scope; V17 read-only lookup found committed, state remained 1 without re-execution, audit unchanged.
- Audit did not contain raw fictional tokens, tickets, scopes, values, or target ID. No real authentication or external action.

Ten new typed integration and demo tests pass, including malformed envelope fields, no HTTP admin/reconcile routes, separate session ticket isolation, revocation, stale mapping, expiry, uncertain outcome and exact recovery. Full regression with optional SudoBench V19 CPU stub verification: **174 passing tests**. No paid APIs or GPU needed for V20.

## Limitations

Local loopback transport is not hardened remote auth/TLS; client and trusted host share an OS trust environment. Authority issuance and provider identity/registry are explicit trusted fixture inputs. It does not claim production identity acquisition, distributed session persistence, real API effects or exactly-once external delivery. Demo confirmation is a scripted independent fixture decision, not a human user study. A host must retain exact typed review details and scope to reconcile; an unavailable historical result does not authorize a retry. V19 alternate model failed development gate, so this engineering success is not evidence of cross-model efficacy.
