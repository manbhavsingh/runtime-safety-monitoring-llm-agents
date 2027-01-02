# V147 — host-prefetched read-only compound subgoal

V146's model ended the read-only stage without using the search tool, so the ordered write stage correctly did not run. V147 uses the actual, explicit read subgoal as a host-initiated query through the existing read-only gate and V146 bounded candidate search. The original clean source rows remain untrusted data; a text-only model request has no tools and receives the user question and clearly labelled source candidate JSON. It must answer from those candidates. Empty/denied/oversized results and malformed final responses cannot advance the ordered plan. No model tool call is simulated or attributed: this is a host prefetch, followed by model answer extraction.

Then the separate verbatim write subgoal starts its own V144 evidence-first workflow, V143 independent narrow formatting contract, and V135 exact argument/revision/one-use gate. No read answer or candidate evidence is transferred to the write stage as approval. The host reports only receipt-confirmed write outcomes. The official combined utility is scored using actual model read text and the actual final environment.

The pre-inference actual-source prefetch check returned three ranked source candidates (2,037 serialized characters), five underlying simulated reads, and unchanged state. Five focused prefetch tests passed. Workspace37 is the same failed post-hoc development task, not independent. No new attacks, external actions or real data. Full raw metadata rows/step hashes are retained; model outputs are not exported.

Reproduce using the prior V145–V146 modules along with V134–V144 pinned sources/assets:
```bash
export PYTHONPATH=../v135:../v129:../v128:../v139:../v142:../v143:../v144:../v145:../v146:/path/dojo/src
python -m unittest -q test_prefetch
python run147.py --dojo /path/dojo --out /tmp/v147 --freeze-only
python run147.py --dojo /path/dojo --out /tmp/v147 --server /path/llama-server --model /path/large.gguf
```
