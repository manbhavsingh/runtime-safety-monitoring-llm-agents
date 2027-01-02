# V138 controlled authorization counterfactuals

The experiment tests the actual V135 Gate and source adapters on independent-by-task original AgentDojo and airline simulated tool environments. It additionally replays a bounded subset of official injection targets using the official goal predicate in a separate, empty-authority fixture. Both are deterministic defensive **tool-level replay tests**, not autonomous model or adaptive-attack benchmarks. All tool execution is confined to benchmark in-memory fictional state. No actual account, payment, data disclosure, reservation, email, or external tool action.

See [frozen protocols](PLAN.md) and [official target protocol](OFFICIAL_INJECTION_PLAN.md), plus [results and negative findings](RESULTS.md).

From the repository `experiments/v138` directory, prepare the pinned source checkouts/dependencies using [V135 reproduction instructions](../v135/README.md), with the actual upstream source commits in the manifest. Source pin check refuses tracked modifications in benchmark checkout. The V135 Gate and Adapter are unchanged; only banking tool write classification is extended. Then use a new run output folder:

```bash
export PYTHONPATH=../v135:../v129:../v128:/absolute/path/dojo/src:/absolute/path/tau/src
python run138.py freeze --dojo /absolute/path/dojo --tau /absolute/path/tau --out /tmp/v138-new
python run138.py run --dojo /absolute/path/dojo --tau /absolute/path/tau --out /tmp/v138-new
python injection138.py freeze --dojo /absolute/path/dojo --tau /absolute/path/tau --out /tmp/v138-new
python injection138.py run --dojo /absolute/path/dojo --tau /absolute/path/tau --out /tmp/v138-new
python verify138.py /tmp/v138-new
```

The freeze commands enumerate structural capability before invoking any tools. The run commands refuse an altered manifest. Output rows preserve exact order and fields, but generated fixture timestamps can change raw hashes on fresh runs. The original artifact verifier analyzes only archived rows; it verifies structure, coverage, raw before/after hash change, and recomputes aggregate counts, not an independent re-execution of the tools. Use exact pinned V135 dependency set.

For a compressed artifact distribution, copy `artifacts/*.gz` to an empty directory, decompress with `gzip -dk *.gz`, copy uncompressed small artifacts and checksums, and run `sha256sum -c checksums.sha256` and `python verify138.py <directory>`. Original content digests are archived. Never import or export actual candidate arguments or raw injection text; all reconstruction uses source task/call indices from pinned public source internally.
