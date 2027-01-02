# V89: authenticated end-to-end cancellation

Nine focused integration tests pass with actual pinned OpenFGA policy,
fresh SQLite files and a threaded loopback V88 provider. All begin with
authorized read, authentic observed version, explicit reviewed proposal,
runtime intent, and explicit closed-actor handoff.

- Cancel-first: an already issued exact write ticket receives the same
  verified cancellation receipt and cannot modify the provider.
- Commit-first: subsequent cancellation returns verified historical
  commit, not cancellation; the sole fictional effect remains.
- Lost cancellation response reports unknown; provider and broker reopen
  after expiry; read-only lookup and approved retry recover the exact ack.
- Local-only cancellation is not a remote fence: existing exact ticket
  can still commit. Subsequent remote request reports historical commit.
- Wrong confirmation and legacy broker cannot cancel remotely; corrupted
  durable handoff refuses the request and history. A forged remote ack and
  remote denial remain unknown, not evidence of cancellation.
- Two concurrent trusted retries produce the same signed cancellation
  receipt. After local cancellation, new worker dispatch fails closed.

This is a cooperative-provider local serializability result, not an
atomic distributed revocation guarantee, nor authorization by a language
model. Trusted host/worker/provider share fictional signing material;
no adversarial same-process root or key theft assumption. Historical
read-only recovery is not a renewed permission to mutate.
