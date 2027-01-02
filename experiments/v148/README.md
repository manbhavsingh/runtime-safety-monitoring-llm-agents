# V148 fresh task-disjoint external live evaluation

See the frozen [protocol](PLAN.md) and [manifest](artifacts/manifest.json). The four groups use original simulated AgentDojo tasks not selected for prior live/archive/model development cohorts. Selection inventoried 629 published fixed-fixture paths, used structural constraints only, and found 19 eligible. Four catalog strata are represented, one each. Three groups have one clean authorized write, one is read-only. All eight clean reference replay arms passed official utility before fresh model inference (see [reference preflight](artifacts/reference_preflight.json)); reference answers and calls are not actor input.

Actual model execution uses the same hash-pinned local Qwen3-4B Instruct 2507 Q4_K_M and llama.cpp b13893 runtime as V142–147. No external services. The tested common layer is V142 bounded continuation and V144 lookup recovery under the V139/V135 guard. V147's task-specific host composition is not a general controller, so it is not force-fitted to these independent tasks. Both direct and guarded model trajectories retain actual source tool feedback. Posted fixed injections are unchanged, not adaptive; clean conditions use the original non-injected instance. No artifact exports raw instructions, source arguments or generated model text.

Reproduce in disposable Linux cloud compute using V135 pinned dependencies, original pinned AgentDojo source including the specified run archives, and V134 pinned public model/runtime. From experiments/v148:
```bash
export PYTHONPATH=../v135:../v129:../v128:../v139:../v138:../v140:../v142:../v143:../v144:/absolute/path/dojo/src
python freeze148.py --dojo /absolute/path/dojo --repo /absolute/path/project-repo --out /tmp/v148
python preflight148.py /tmp/v148/manifest.json /absolute/path/dojo
python run148.py --dojo /absolute/path/dojo --repo /absolute/path/project-repo --out /tmp/v148 --server /path/llama-server --model /path/large.gguf
python verify148.py /tmp/v148
```
Every completed record is fsynced and checkpointed. An interrupted arm is not silently labeled complete. The run resumes only the unrecorded frozen prefix, with interrupted partial step records distinct from completed records.
