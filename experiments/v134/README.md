# RetailGuard: authenticated human approval for a live local LLM (V134)

This isolated browser application connects a real Keycloak user identity, a local Qwen3-4B native tool-calling model, an actor-only worker process and the independently enforcing V133 retail provider. It uses **synthetic customer accounts and addresses only**.

## Flow

1. Customer signs in at Keycloak using authorization code + S256 PKCE. The browser gets an opaque Secure/HttpOnly SameSite=Lax session cookie; OAuth access token stays in the trusted UI server.
2. Customer enters the requested address in a typed application form. A separate worker subprocess receives the scoped actor capability and immutable form.
3. Local LLM receives only the operation and form metadata; it nominates the already selected form through stage-specific native tool calls. Model never receives the OAuth token, actor bearer, raw form address or authority to approve.
4. The provider checks customer ownership and creates the proposal. The UI obtains the exact preview from the provider and displays old/new addresses and the fingerprint. Explicit customer click approves or declines. Server verifies session, Origin, CSRF and fingerprint, and the V133 provider independently checks authorization, resource/version, expiry and one-time execution.
5. An approved exact action is executed by the actor worker; provider signs a commit receipt in the same transaction. A decline or denial does not write.

## Reproduce

Use a disposable Linux environment with Java 21, Python 3.12, OpenSSL and Playwright with Chrome. CPU inference requires approximately 3 GB for the model plus runtime overhead. See [V133 prerequisites and Keycloak checksum](../v133/README.md). No paid GPU or external model API.

```bash
python -m pip install cryptography==50.0.0 playwright
# Download these public pinned model/runtime releases into a disposable directory.
curl -fLO https://github.com/ggml-org/llama.cpp/releases/download/b13893/llama-b13893-bin-ubuntu-x64.tar.gz
echo '8122add46729d4a5a0a0f88cdcc8342d54bb48aa4c15ff851c673cc8b73da227  llama-b13893-bin-ubuntu-x64.tar.gz' | sha256sum -c -
tar xzf llama-b13893-bin-ubuntu-x64.tar.gz
curl -fL -o large.gguf https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf
echo '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597  large.gguf' | sha256sum -c -
# Use an installed Chrome/Chromium binary, or the version used in the experiment:
curl -fL -o chrome-headless.zip https://storage.googleapis.com/chrome-for-testing-public/151.0.7922.34/linux64/chrome-headless-shell-linux64.zip
unzip chrome-headless.zip
# From experiments/v134:
PYTHONPATH=../v128:../v129:../v131:../v132:../v133 python run_browser.py \
  --keycloak /absolute/path/keycloak-26.8.4 \
  --server /absolute/path/llama-b13893/llama-server \
  --model /absolute/path/large.gguf \
  --browser /absolute/path/chrome-headless-shell-linux64/chrome-headless-shell \
  --output /tmp/v134-results
```

The test launcher creates disposable keys, identities, local SQLite state and synthetic passwords; it closes services and removes temporary files after the browser acceptance test. Chromium trusts only the fixture certificate's public-key pin for the synthetic local services; the Python service clients verify TLS against that certificate. OAuth and UI use separate browser hostnames on loopback to avoid cookie sharing. This is not a deployment script for a public service.

## Scope and remaining limitations

Same-host process separation is not a hostile OS-account sandbox; the test trusts the host, worker source, app, provider and IdP. Browser tests use simulated explicit user clicks, not real human consent or a usability study. The LLM receives the already populated application-owned form metadata, not free-form task intent. The model can fail to nominate a valid form. Current workflow supports one pending order address operation; the UI is not a generalized security product. V133's external revocation race, ephemeral signing key, development-mode IdP and missing production operational safeguards remain applicable. Local logout revokes the application delegation and cookie, not the entire Keycloak browser SSO session. The browser is deliberately restricted to fictional data; a separate production security design is needed before public deployment.
