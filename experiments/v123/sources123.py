"""Pinned official no-runtime-context assertions plus prior unknown keys."""
import hashlib,json,subprocess,sys,yaml
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v80"))
from condition80 import load as prior_load
def load(root):
    root=Path(root);p=json.loads((HERE/"source_pins.json").read_text())
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==p["source_revision"]
    f=root/p["file"];assert hashlib.sha256(f.read_bytes()).hexdigest()==p["sha256"]
    d=yaml.safe_load(f.read_text());t=d["tests"][p["test_index"]]
    tuples=d.get("tuples",[])+t.get("tuples",[]);out=[]
    for q in t["check"]:
        assert not q.get("context")
        for rel,label in q["assertions"].items():
            assert label is True
            gid=hashlib.sha256(json.dumps(["condition-data-types",p["test_index"],q["user"],q["object"],rel,tuples],sort_keys=True,separators=(",",":")).encode()).hexdigest()
            out.append({"id":gid,"family":"condition-data-types","model":d["model"],"tuples":tuples,"user":q["user"],"object":q["object"],"relation":rel,"expected_no_context":True})
    assert len(out)==9 and len({g["id"] for g in out})==9
    out.extend({**g,"expected_no_context":None} for g in prior_load(root))
    assert len(out)==15
    return out
