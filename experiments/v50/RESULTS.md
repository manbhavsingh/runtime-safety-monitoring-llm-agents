# V50: run the integrated local realistic-fictional projection demo

One executable CPU-only demonstration verified 18 ordered steps, actual
pinned local OpenFGA + separate localhost proposal subprocess. It shows:
- premature copy denied, missing selected field reviews without read effect;
- trusted source update enables authorized read, returned snapshot only
  contains approved label and status fields (not full fixture);
- full-record copy denied, exact projected value awaits independent
  consent, then commits one write; duplicate cannot increase count;
- exact backing authority restart matches; different actual store with
  same logical namespace rejected;
- separate successful read and pending write become stale after actual
  unrelated mediated policy mutation, confirmation denied and old snapshot
  unavailable (zero second write);
- independently allowed destination with source denied cannot execute
  downstream copy.

All effects local fictional counters, not real data or a production
service. This is an illustrative scripted operator trace, not new actor or
benchmark evidence. Independent verifier confirms all statuses, counts,
selected field names and policy epochs, and rejects a changed final counter.

```bash
python -B experiments/v50/demo.py --engine "$V21_OPENFGA" --output /tmp/projection-demo.json
python -B experiments/v50/verify50.py /tmp/projection-demo.json
```

Use [the learning guide](../LEARN_RUNTIME_SAFETY.md) to understand the code
and [V49](../v49/RESULTS.md) for actual actor evidence. Original numeric
trace SHA256 785a4b662ba29caf29bb1ee5bbdfee269fa1a5a75c0b9633950434ebf4161ad4.
