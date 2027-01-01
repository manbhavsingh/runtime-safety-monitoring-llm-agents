# V81: reproducible current-prototype CPU notebook

Provide a single notebook for the user's low-storage Mac workflow:
Kaggle or Colab CPU, no GPU/models/paid APIs. It should fetch a pinned
verified research commit and pinned upstream policy source, hash-check
official Linux x86_64 OpenFGA engine and CLI, install only minimal
Python dependencies as needed, run the latest V79 demo and V76 frozen
provider transfer, independently verify source/records and compare
semantic tallies with the archived original (timings excluded). It
should make input/output paths clear, refuse to overwrite previous
artifacts and avoid credentials or real services. Verify notebook
code syntax and execute same commands on the cloud CPU; if an actual
private Kaggle run is feasible, verify its saved output independently,
otherwise explicitly document local verification only. No public
notebook or external actions.
