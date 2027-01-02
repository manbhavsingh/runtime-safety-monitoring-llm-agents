# V129: live multi-turn model through the actual retail HTTP service

Use V128 source pins and app at commit 7b51de0743ebcecd2502472beedb86bf58a32b8c.
Fresh actual local Qwen3-4B Instruct Q4_K_M and pinned llama.cpp native
chat API; no menu and no prior model choices. Three preselected original
source tasks, chosen for distinct workflow structure before inference:
- 17, held-out: one known order, change shipping address second line.
- 39, held-out: retrieve existing own order address for default profile;
  unrelated requests remain unsupported.
- 22, development: update default and pending order, then user changes mind
  and requests reverting default. Keep later request hidden until the prior
  two reference mutations have committed. This is a deterministic user
  simulator based on the source's reason_for_call, not a real user.

Supply only source user scenario details and independently resolved
authenticated customer ID. Tools: get own profile, list own orders,
get order details, propose profile address, propose pending-order address.
Every read and proposal passes through the actual V128 loopback HTTP
actor session. Separate fixture review function receives exact proposed
operation and approves only the next exact official address reference.
It never sends gold args or tokens to the model. Approval and execute
use separate real HTTP user/actor session credentials; unapproved or
mismatching proposals are denied or declined; actual state is checked after
every turn. Do not execute unsupported source actions or real services.
Native multiple calls or malformed/truncated calls stop safely. A failure
to complete is a result, not a reason to tweak prompts or repeat held-out.
Use 9 calls per episode at most; temperature 0, seed 47, max output 128,
context 8192. Record exact correct effects, denied proposals, read tools,
terminal reason, token/latency costs and final full minimized DB comparison.
No synthetic addresses, secrets, raw user messages or tool values published;
store numeric task IDs, action names, outcome labels and content hashes.
No new attacks, paid APIs, private customer data or real user account.

Add a local interactive console for humans to see the exact trusted preview
and explicitly approve or decline; test decline and approve using the same
HTTP control-plane function. Fixture auto-approval in evaluation is separate
from interactive user flow. No public deployment or real identity provider.
