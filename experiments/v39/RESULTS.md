# V39: latest cohesive fictional workflow demo

The actual local official OpenFGA fixture and separate HTTP client demonstrated 16 verified trace steps spanning V33 durable task commitment, V35 policy epoch, V36 workflow graph, and V38 trusted terminal/quiescent recovery. Independently checked trace confirms four real local policy Check calls, exactly one actual unrelated fixture tuple deletion, zero mutation replays, main read/write counters exactly one, separate policy-denied source and downstream write zero. Before consent write remains zero; repeated confirmation observes prior committed result without increase, duplicate stage denied. Closed task cannot reopen. This is engineering illustration, not new actor evidence. The lost response is deliberately injected after actual local call returns, so trusted test harness independently knows terminal state; a real provider confirmation requirement is not solved automatically.

Run from repository root with pinned local OpenFGA executable available (see V21 / V34 CPU workshop):

```sh
python -B experiments/v39/demo.py --engine "$V21_OPENFGA" --output /tmp/runtime-workflow-demo.json
python -B experiments/v39/verify39.py /tmp/runtime-workflow-demo.json
```

No GPU, no model API, no credentials, no external provider action. In the terminal view, watch read_effect, write_effect, epoch, and blocked:
1. Premature/wrong operations do not produce counters; a legitimate read commits.
2. Unknown acknowledgment after an unrelated local policy mutation sets epoch 2 blocked.
3. Ready write returns review with no ticket while blocked. Missing terminal proof cannot unblock.
4. Only exact known terminal readback unblocks; new write proposal awaits independent consent.
5. Confirmation commits exact write once; duplicate stage refused.
6. Different principal's source policy denial leaves downstream prerequisite unmet; zero effects.
7. Closing the task denies reopening.

The trusted application's explicit scope and graph determine what is in task; actual current OpenFGA provides independent permission; the model/agent would only supply candidate proposal. See [verified 16-step trace](results/trace.json) and [numeric summary](results/verified.json).
