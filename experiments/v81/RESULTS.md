# V81: CPU-only reproducibility workshop

[Open notebook](runtime-safety-current-cpu-reproduction.ipynb) in a
Kaggle/Colab Linux x86_64 CPU runtime with internet enabled for public
pinned downloads. No GPU, actual cloud credentials or paid API.
It checks the exact research/source Git revisions and release binary
hashes, runs V79 demo and V76 325-row transfer and independently
compares archived semantics, excluding only host-dependent elapsed time.

Verified by executing all four notebook code cells end-to-end in a
fresh Dot Linux CPU working directory, using network-fetched pinned
research snapshot 0fbb8db03f502a10fb943da631144492615d89be,
official sample source, and exact downloaded binaries. Seven-scenario
timeline semantically identical; all 325 semantic rows equal;
573 policy checks, 480 fixture reviews; no real external actions.
Local verification only at this point, not a saved Kaggle or Colab run.
User can keep all substantial downloads on the cloud runtime.
