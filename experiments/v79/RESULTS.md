# V79: practical closed-agent conditional-provider walkthrough

Run from repository root (Linux CPU, pinned OpenFGA binary):

```bash
python -B experiments/v79/demo79.py --engine "$V21_OPENFGA" --output /tmp/runtime-safety-demo.json
python -B experiments/v79/demo79.py --output /tmp/runtime-safety-demo.json --verify
```

Seven verified fictional scenarios use a separate actor subprocess
and actual local OpenFGA and provider state. The host is a controlled
fixture reviewer, not a human. 19 actor HTTP proposals, 11 actual policy
Checks, 14 fixture review actions. Missing revision requests clarification
before policy; changed argument denies before Check; same tool on
another resource denies by actual policy. Ordinary close kills task
authority, explicit handoff allows a protected worker to reopen
delivery while actor stays closed. Trusted cancellation refuses,
and the dropped response remains unknown until exact read-only receipt
lookup after expiry. Exactly two eligible fictional provider changes
(handoff and lost response), zero policy-denied effects. All seven raw
fixture markers absent in the broker state. Independent timeline
verifier reproduced output from saved JSON.

The demo is CPU-only, uses no real services, model inference, personal
records or credentials. It is a walkthrough rather than statistical
evidence; V76 supplies separate measured policy-source transfer.
