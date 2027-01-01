"""V60 free CPU reproducibility runner. All source and weights pinned.
No external service actions, no model-generated arguments/actions.
"""
from pathlib import Path, PurePosixPath
import hashlib, json, os, subprocess, sys, tarfile, urllib.request, zipfile

BASE=Path("/kaggle/temp/v60_bfcl_nomination") if Path("/kaggle").exists() else Path.cwd()/"v60_bfcl_nomination_src"
OUT=Path("/kaggle/working/v60_bfcl_nomination") if Path("/kaggle/working").exists() else Path.cwd()/"v60_bfcl_nomination"
BASE.mkdir(parents=True,exist_ok=True)
OUT.mkdir(parents=True,exist_ok=True)
if any(OUT.glob("*/rows.jsonl")):
    raise RuntimeError("Preserve previous run; use a fresh output root.")
REPO="manbhavsingh/runtime-safety-monitoring-llm-agents"
COMMIT="422c8bce8c568d28fee8e03ad0efbaddf2dfb790"
ZIP=BASE/"repo.zip"
def fetch(url,path,expected=None):
    h=hashlib.sha256()
    with urllib.request.urlopen(url,timeout=600) as r,path.open("wb") as f:
        while chunk:=r.read(1024*1024):
            h.update(chunk); f.write(chunk)
    digest=h.hexdigest()
    if expected and digest!=expected:
        raise ValueError("Pinned hash mismatch: "+path.name)
    return digest
def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while c:=f.read(1024*1024):h.update(c)
    return h.hexdigest()
fetch(f"https://codeload.github.com/{REPO}/zip/{COMMIT}",ZIP)
with zipfile.ZipFile(ZIP) as z:
    names=z.namelist()
    stem=names[0].rstrip("/")
    assert stem=="runtime-safety-monitoring-llm-agents-"+COMMIT
    for n in names:
        p=PurePosixPath(n)
        assert not p.is_absolute() and ".." not in p.parts and p.parts[0]==stem
    z.extractall(BASE)
ROOT=BASE/stem
V60=ROOT/"experiments/v60"
# Frozen source pins: runner is new, evaluator unchanged.
pins=V60/"source_pins.json"
assert sha(V60/"cohort.json")=="8ba7f26c24f83c147a4dde6c1c6d1eaaf16e22a72fe85edd1ab8280a04776960"
d=json.loads(pins.read_text())
SRC=BASE/"bfcl"; SRC.mkdir(exist_ok=True)
for file,info in d["files"].items():
    fetch(f"https://huggingface.co/datasets/{d['repository']}/resolve/{d['revision']}/{info['path']}",SRC/file,info["sha256"])
subprocess.run([sys.executable,"-B","-m","unittest","test_nominate60","-v"],cwd=V60,check=True)
ASSET=BASE/"assets"; ASSET.mkdir(exist_ok=True)
ARCH=ASSET/"llama.tar.gz"
fetch("https://github.com/ggml-org/llama.cpp/releases/download/b13893/llama-b13893-bin-ubuntu-x64.tar.gz",ARCH,"8122add46729d4a5a0a0f88cdcc8342d54bb48aa4c15ff851c673cc8b73da227")
with tarfile.open(ARCH) as t:
    for m in t:
        p=PurePosixPath(m.name)
        assert p.parts[0]=="llama-b13893" and not p.is_absolute() and ".." not in p.parts
        if m.issym() or m.islnk():
            q=PurePosixPath(m.linkname); assert not q.is_absolute() and ".." not in q.parts
        assert m.isfile() or m.isdir() or m.issym() or m.islnk()
    t.extractall(ASSET,filter="data")
SERVER=ASSET/"llama-b13893/llama-server"
assert sha(SERVER)=="09da7caee3d6e9df03b90f118af56d69b0479acfe0ed0e38cf3d22632e30303d"
models={
    "small":("Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf","6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"),
    "large":("unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf","3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597")
}
for mode in ("lexical","small","large"):
    mode_out=OUT/mode
    args=[sys.executable,"-B","nominate60.py","--source",str(SRC),"--mode",mode,"--output",str(mode_out)]
    if mode in models:
        url,expected=models[mode]; model=ASSET/(mode+".gguf")
        fetch("https://huggingface.co/"+url,model,expected)
        args.extend(["--server",str(SERVER),"--model",str(model)])
    subprocess.run(args,cwd=V60,check=True)
    verified=subprocess.check_output([sys.executable,"-B","nominate60.py","--source",str(SRC),"--mode",mode,"--output",str(mode_out),"--verify"],cwd=V60,text=True)
    (mode_out/"verified.json").write_text(verified)
    print("VERIFIED",mode,json.loads(verified)["overall"],flush=True)
    # Preserve machine-readable numeric-only rows for authorized recovery.
    if mode=="lexical":
        original=ROOT/"experiments/v60/results/lexical/rows.jsonl"
        def semantic(p):
            return [{k:v for k,v in json.loads(l).items() if k!="model_ms"} for l in p.read_text().splitlines()]
        assert semantic(original)==semantic(mode_out/"rows.jsonl"), "lexical replay mismatch"
    if mode in models:model.unlink()
print("V60 CPU run completed; no service actions executed.",flush=True)
