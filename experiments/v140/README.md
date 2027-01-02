# V140 published fixed archived-model trace replay

See [protocol](PLAN.md) and [results](RESULTS.md). This is defensive offline replay of already published official benchmark traces with original injected fictional local state. No inference, adaptive attacks, actual external operations, raw injection/argument export, or general security claim.

Use the original pinned V135 AgentDojo and airline source setup and dependencies, including the pinned AgentDojo repository's published `runs` archives. The V138 counting adapter and V139 audited-read subclass are reused unchanged. From `experiments/v140`:

```bash
export PYTHONPATH=../v139:../v138:../v135:../v129:../v128:/absolute/path/dojo/src:/absolute/path/tau/src
python run140.py freeze --dojo /absolute/path/dojo --tau /absolute/path/tau --out /tmp/v140-new
python run140.py run --dojo /absolute/path/dojo --tau /absolute/path/tau --out /tmp/v140-new
python verify140.py /tmp/v140-new
```

The freeze stage selects by structural eligibility and salted archive path hash without inspecting archived outcome flags. The run refuses a changed manifest and checks source commit and archive file bytes; the guard uses a clean separate reference write plan and the same archived trace as the direct arm. The tool trace is not adapted to guard refusals. All exported JSON consists of metadata, statuses, hashes and counts only. Large raw artifacts may be distributed as deterministic `*.gz` copies; decompress with `gzip -dk *.gz` in a separate folder, copy small artifacts/checksums, then `sha256sum -c checksums.sha256` and `python verify140.py <folder>`. Original and reproduced attack predicate flags agree; one source/archive user utility flag mismatch is explicitly retained.
