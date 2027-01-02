# Reproduce V178 (CPU)

Use the same pinned source and dependencies as V168–V174. From repository root, clone the upstream fictional source in a temporary directory, checkout **9826b62bc1ef4d00e70339c0d84a083d7e35ec79**, set TAU_ROOT accordingly, install `experiments/v168/installed-lock.txt` into a temporary environment and include the compact main-branch prototype and V158/V160 plus experiment imports on PYTHONPATH (see V168 plan for source setup).

```sh
P="$PWD/experiments"
export PYTHONPATH="$P/v178:$P/v174:$P/v173:$P/v172:$P/v171:$P/v170:$P/v169:$P/v168:$P/v160:$P/v158:${PROTOTYPE_PATH}:${DEPS_PATH}"
(cd "$P/v178"; sha256sum -c freeze.sha256)
# Existing cohort is auto-reconstructed and checked on each run, no refreeze.
python "$P/v178/run178.py" --prior "$P" --out /tmp/v178-first
python "$P/v178/run178.py" --prior "$P" --out /tmp/v178-repeat
python "$P/v178/verify178.py" /tmp/v178-first/rows.jsonl --repeat /tmp/v178-repeat/rows.jsonl
python "$P/v178/verify178.py" "$P/v178/artifacts/rows.jsonl" --repeat /tmp/v178-first/rows.jsonl
(cd "$P/v178/artifacts"; sha256sum -c checksums.sha256)
```

The verifier can read rows.jsonl.gz automatically. All original model-independent simulator effects are fictional and local. No real account, private user data, payment or remote service.
