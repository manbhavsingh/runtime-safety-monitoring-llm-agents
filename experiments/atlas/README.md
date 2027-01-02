# Offline evidence atlas

Download `evidence-atlas.html` and open it in any ordinary modern browser.
It is a small self-contained static evidence replay (about 22 KB); no
installation, model or network calls. The selectable cases show actual recorded
V116 model nominations and paired fictional outcomes; mapping and timing bars
come from V119 and V117. Links are ordinary static references.

Build from checked-in evidence: `python -B experiments/atlas/build_atlas.py`.
Run the offline DOM unit test: `node experiments/atlas/test_atlas.js`.
Exact embedded counts and interaction logic checked. An attempted headless
Chromium screenshot was unavailable because the local Chromium executable
was missing; no live-browser visual verification is claimed. Responsive
layout is written in CSS. The atlas is an illustration of archived evidence,
not a live or deployed monitor.
