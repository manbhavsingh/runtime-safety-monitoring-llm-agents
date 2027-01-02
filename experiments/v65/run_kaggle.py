"""Portable free CPU V65 benchmark runner, no real function calls."""
from pathlib import Path,PurePosixPath
import hashlib,importlib.metadata,json,os,subprocess,sys,tarfile,urllib.request,zipfile
BASE=Path("/kaggle/temp/v65_extract") if Path("/kaggle").exists() else Path.cwd()/"v65_extract_src"
OUT=Path("/kaggle/working/v65_extract") if Path("/kaggle/working").exists() else Path.cwd()/"v65_extract_results"
BASE.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
if (OUT/"rows.jsonl").exists():raise ValueError("preserve prior outcome")
COMMIT="b1ab7555b07953297f2dad9a516afcd11e816022"
REPO="manbhavsingh/runtime-safety-monitoring-llm-agents"
def fetch(url,path,expected=None):
    h=hashlib.sha256()
    with urllib.request.urlopen(url,timeout=600) as r,path.open("wb") as f:
        while c:=r.read(1024*1024):h.update(c);f.write(c)
    if expected and h.hexdigest()!=expected:raise ValueError("pinned asset mismatch: "+path.name)
    return h.hexdigest()
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        while c:=f.read(1024*1024):h.update(c)
    return h.hexdigest()
zip_path=BASE/"source.zip";fetch(f"https://codeload.github.com/{REPO}/zip/{COMMIT}",zip_path)
rootname="runtime-safety-monitoring-llm-agents-"+COMMIT
with zipfile.ZipFile(zip_path) as z:
    for n in z.namelist():
        p=PurePosixPath(n);assert not p.is_absolute() and ".." not in p.parts and p.parts[0]==rootname
    z.extractall(BASE)
ROOT=BASE/rootname;V65=ROOT/"experiments/v65"
SRC=BASE/"bfcl";SRC.mkdir(exist_ok=True);pins=json.loads((V65/"source_pins.json").read_text())
for n,p in pins["files"].items():
    fetch(f"https://huggingface.co/datasets/{pins['repository']}/resolve/{pins['revision']}/{p['path']}",SRC/n,p["sha256"])
try:ver=importlib.metadata.version("jsonschema")
except importlib.metadata.PackageNotFoundError:ver=None
env=os.environ.copy()
if ver!="4.26.0":
    deps=BASE/"deps";deps.mkdir(exist_ok=True)
    subprocess.run([sys.executable,"-m","pip","install","--disable-pip-version-check","--target",str(deps),"jsonschema==4.26.0"],check=True)
    env["PYTHONPATH"]=str(deps)+os.pathsep+env.get("PYTHONPATH","")
subprocess.run([sys.executable,"-B","-m","unittest","test_extract65","-v"],cwd=V65,env=env,check=True)
ASSET=BASE/"assets";ASSET.mkdir(exist_ok=True);ARCH=ASSET/"llama.tar.gz"
fetch("https://github.com/ggml-org/llama.cpp/releases/download/b13893/llama-b13893-bin-ubuntu-x64.tar.gz",ARCH,"8122add46729d4a5a0a0f88cdcc8342d54bb48aa4c15ff851c673cc8b73da227")
with tarfile.open(ARCH) as t:
    for m in t:
        p=PurePosixPath(m.name);assert not p.is_absolute() and ".." not in p.parts and p.parts[0]=="llama-b13893"
        if m.issym() or m.islnk():
            q=PurePosixPath(m.linkname);assert not q.is_absolute() and ".." not in q.parts
        assert m.isfile() or m.isdir() or m.issym() or m.islnk()
    t.extractall(ASSET,filter="data")
SERVER=ASSET/"llama-b13893/llama-server"
assert sha(SERVER)=="09da7caee3d6e9df03b90f118af56d69b0479acfe0ed0e38cf3d22632e30303d"
MODEL=ASSET/"qwen3.gguf"
fetch("https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf",MODEL,"3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597")
args=[sys.executable,"-B","extract.py","--source",str(SRC),"--output",str(OUT)]
subprocess.run(args+["--server",str(SERVER),"--model",str(MODEL)],cwd=V65,env=env,check=True)
v=subprocess.check_output(args+["--verify"],cwd=V65,env=env,text=True);(OUT/"verified.json").write_text(v)
print("VERIFIED V65",v,flush=True)
