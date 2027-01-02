# Retail guard — research-grounded application extension, V128–V132

## Start here
- [CPU cloud notebook](retail-service-cpu.ipynb): run the app tests and actual
  official source reference-address projection on Kaggle or Colab CPU. It
  pins code/data; tested from a fresh local cloud directory with identical output.
- [V128 service and results](RESULTS.md): two safe, bounded address-update operations,
  authenticated fixture customer, separate user/agent bearer credentials,
  exact with-state-revision preview, approve/decline/revoke, atomic provider
  state update and audit. No real orders or accounts.
- [V132 live native form integration](../v132/RESULTS.md): application-owned,
  minimized active form and honest, separate confirmation. Includes
  interactive CLI for actual human review of a synthetic request.
- [Research foundation and source pins](DESIGN.md): τ-bench (ICLR), AgentDojo
  (NeurIPS), τ²-bench and ToolSandbox (NAACL), RAR RFC 9396, and related
  authorization preprints. Concepts motivate implementation choices; no
  claims of novelty before independent literature review.

```text
Authenticated fixture customer -> application-owned immutable task form
    agent receives only stage-scoped native tool and minimal form metadata
       -> inspect current form -> nominate current form (no target/PII)
    trusted user control plane -> exact preview -> intentional approval
       -> scoped provider transaction (state/version/consent/expiry/one-use)
       -> durable state + audit
    declines, invalid/no approval, changed scope and replay -> no new effect
```

## Evidence and boundaries
The public benchmark source contains 24 address-changing reference tasks
(35 supported address steps). 15 with uniquely resolving identity lookups
and independently simulated consent committed, 20 lacking reference identity
were refused; all 24 minimized DB projections matched. This is not official
benchmark reward; 27 unrelated write operations remain unsupported. V127
native call smoke test used fictional generic document resources. V129 and
V130 natural-language retail workflows **failed to complete all nine
reference address steps**, though no unintended effect occurred. Native
parallel-call preference is not a guarantee; one output remained overlong.
V131 opaque-reference forms completed one of three. V132 current-form
mode completed two of two approved forms and one of one decline, with
actual live native model calls and explicit fixture control review. This
last result uses a trusted structured task supplied in advance; it does
not fix the original open-ended planning failures or imply all agents safe.

## What is needed for a real deployment
1. Integrate an application's actual sign-in/tenant identity and session
   authorization (e.g. OIDC), TLS, credentials and secret rotation, separate
   OS/service privilege, resource limits and authenticated audit retention.
2. Define actual service-specific policy with provider-owned conditional
   effects/versioning and reconciliation contracts. A gateway cannot guarantee
   atomic authorization against unmediated external changes.
3. A usable human approval UX, task-scoped least authority beyond address
   operations and cancellation/recovery workflows. Test with genuinely
   authenticated reviewers in a sandbox.
4. Run complete public benchmark episodes under prospective frozen protocols,
   several model families, authorized completion, wrongful refusal,
   correctness of provenance, latency, token and review costs separately.
5. Validate on owned staging service with isolated synthetic records and
   explicit permissions; do not touch a real customer's account, live
   order, financial or destructive operation.

The current application is a **working isolated research service**, not a
production-certified or general-purpose safety solution.
