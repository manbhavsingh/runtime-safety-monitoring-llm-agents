"""Run the overnight engineering and research preflight suite in isolated subprocesses.

No GPUs or external data are required. V10/V11 use local numpy/scipy/scikit-learn.
V91 onward adds pinned cryptography for asymmetric signatures.
Use --stdlib-only to skip optional ML and asymmetric signature suites.
"""
import argparse
import hashlib
import json
import os
import importlib.util
import importlib.metadata
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
SUITES=[
    ("v8",("test_gateway_benchmark","test_verify_gateway")),
    ("v9",("test_policy_journal","test_benchmark")),
    ("v10",("test_monitor",)),
    ("v11",("test_contrast",)),
    ("v12",("test_gate",)),
    ("v13",("test_sim",)),
    ("v14",("test_review","test_demo")),
    ("v15",("test_native",)),
    ("v16",("test_review_http","test_http_demo","test_operator_console")),
    ("v17",("test_reconcile",)),
    ("v18",("test_identity","test_benchmark")),
    ("v19",("test_cross_actor",)),
    ("v20",("test_typed_service","test_typed_demo")),
    ("v21",("test_policy_authority","test_official_policy")),
    ("v22",("test_live_policy","test_policy_demo")),
    ("v23",("test_fence",)),
    ("v24",("test_mcp_authority","test_official_mcp")),
    ("v25",("test_actor_mcp",)),
    ("v26",("test_live_mcp","test_live_official")),
    ("v27",("test_schema_diag",)),
    ("v28",("test_journal","test_audited_mcp")),
    ("v29",("test_transfer",)),
    ("v30",("test_multi_policy",)),
    ("v31",("test_paired",)),
    ("v32",("test_delegation",)),
    ("v33",("test_durable_task",)),
    ("v34",("test_faults",)),
    ("v35",("test_epoch",)),
    ("v36",("test_workflow",)),
    ("v37",("test_workflow_actor",)),
    ("v38",("test_recovery",)),
    ("v39",("test_demo",)),
    ("v40",("test_alternate",)),
    ("v41",("test_menu",)),
    ("v42",("test_pinned",)),
    ("v43",("test_dataflow",)),
    ("v44",("test_copy_transfer",)),
    ("v46",("test_projection",)),
    ("v47",("test_cpu_menu",)),
    ("v48",("test_ready_menu",)),
    ("v49",("test_projection_actor",)),
    ("v50",("test_demo50",)),
    ("v52",("test_multi_projection",)),
    ("v53",("test_controller",)),
    ("v54",("test_admission",)),
    ("v55",("test_nomination",)),
    ("v56",("test_replication",)),
    ("v57",("test_readiness_replication",)),
    ("v58",("test_correction",)),
    ("v59",("test_recovery_replay",)),
    ("v60",("test_nominate60",)),
    ("v61",("test_contract",)),
    ("v62",("test_schema62",)),
    ("v63",("test_nested",)),
    ("v64",("test_conformance64",)),
    ("v65",("test_extract65",)),
    ("v66",("test_replay66",)),
    ("v67",("test_resolver",)),
    ("v68",("test_registry_epoch",)),
    ("v69",("test_transfer69",)),
    ("v70",("test_feasibility70",)),
    ("v71",("test_context",)),
    ("v72",("test_transfer72",)),
    ("v73",("test_lease",)),
    ("v74",("test_provider",)),
    ("v75",("test_outbox",)),
    ("v76",("test_transfer76",)),
    ("v77",("test_handoff",)),
    ("v78",("test_nomination78",)),
    ("v79",("test_demo79",)),
    ("v80",("test_condition80",)),
    ("v82",("test_compound82",)),
    ("v83",("test_observation83",)),
    ("v84",("test_unify84",)),
    ("v85",("test_transfer85",)),
    ("v87",("test_preflight87","test_preflight_edges")),
    ("v88",("test_cancel88",)),
    ("v89",("test_cancel_handoff89",)),
    ("v90",("test_transfer90",)),
    ("v91",("test_separated91",)),
    ("v92",("test_native92",)),
    ("v93",("test_transfer93",)),
    ("v94",("test_guard94",)),
    ("v95",("test_guarded95",)),
    ("v96",("test_transfer96",)),
    ("v97",("test_epoch97",)),
    ("v98",("test_operator98",)),
    ("v99",("test_integrated99",)),
    ("v100",("test_transfer100",)),
    ("v102",("test_benchmark102",)),
    ("v103",("test_compound103",)),
    ("v104",("test_conditional104",)),
    ("v105",("test_minimized105",)),
    ("v106",("test_demo106",)),
    ("v107",("test_sealed107",)),
    ("v108",("test_conjunctive108",)),
    ("v110",("test_durable110",)),
    ("v114",("test_outage114",)),
    ("v118",("test_mapped118",)),
    ("v120",("test_router120",)),
    ("v123",("test_absence123","test_provider_unknown123")),
]
def check_policy_prerequisites(parser):
    """Fail at startup with actionable configuration errors, not a late KeyError."""
    pins=json.loads((ROOT/"experiments"/"v21"/"source_pins.json").read_text())
    names=("V21_UPSTREAM","V21_OPENFGA","V21_FGA_CLI")
    missing=[name for name in names if not os.environ.get(name)]
    if missing:
        parser.error("Missing pinned OpenFGA prerequisites: "+", ".join(missing)+
                     ". Set the sample-stores checkout, OpenFGA binary, and FGA CLI paths "
                     "as described in experiments/v21/RESULTS.md and experiments/v29/PLAN.md. "
                     "These are needed even with --stdlib-only.")
    root,engine,cli=[Path(os.environ[name]).expanduser().resolve() for name in names]
    if not root.is_dir():
        parser.error("V21_UPSTREAM must be a local sample-stores checkout.")
    try:
        revision=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError):
        parser.error("V21_UPSTREAM must be a valid pinned git checkout.")
    if revision!=pins["source_revision"]:
        parser.error("V21_UPSTREAM revision mismatch; expected "+pins["source_revision"]+".")
    for name,path,key in (("V21_OPENFGA",engine,"engine_binary_sha256"),("V21_FGA_CLI",cli,"cli_binary_sha256")):
        if not path.is_file() or not os.access(path,os.X_OK):
            parser.error(name+" must point to the pinned executable.")
        if hashlib.sha256(path.read_bytes()).hexdigest()!=pins[key]:
            parser.error(name+" binary SHA256 mismatch; use the pinned release.")
    # Pass normalized absolute paths to every isolated test subprocess.
    os.environ.update(dict(zip(names,map(str,(root,engine,cli)))))

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--stdlib-only",action="store_true")
    args=parser.parse_args()
    check_policy_prerequisites(parser)
    if importlib.util.find_spec("jsonschema") is None:
        parser.error("V63 onward requires pinned jsonschema==4.26.0, including --stdlib-only.")
    if not args.stdlib_only:
        try: crypto=importlib.metadata.version("cryptography")
        except importlib.metadata.PackageNotFoundError: crypto=None
        if crypto!="50.0.0":parser.error("V91 onward requires cryptography==50.0.0; install experiments/v91/requirements.txt in the cloud runtime or use --stdlib-only.")
        missing=[p for p in ("numpy","scipy","sklearn") if importlib.util.find_spec(p) is None]
        if missing:
            parser.error("Missing local ML test dependencies: "+", ".join(missing)+". Use --stdlib-only for engineering smoke checks.")
    subprocess.run([sys.executable,"-B","scripts/validate_cpu.py"],cwd=ROOT,check=True)
    for name,modules in SUITES:
        if args.stdlib_only and name in ("v10","v11","v91","v92","v93","v94","v95","v96","v97","v98","v99","v100","v102","v103","v104","v105","v106","v107","v108","v110","v114","v118","v120","v123"):
            print("SKIP",name,"(optional ML/asymmetric cryptography dependency)",flush=True);continue
        print("VERIFY",name,flush=True)
        subprocess.run([sys.executable,"-B","-m","unittest",*modules,"-v"],cwd=ROOT/"experiments"/name,check=True)
    print("All requested overnight suites passed.")
if __name__=="__main__":main()
