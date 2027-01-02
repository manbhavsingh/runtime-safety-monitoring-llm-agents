"""Run the project's CPU-only checks and archived metadata verifiers.
No model downloads or network/API calls. Run from any directory.
V6 GPU verifier runs only when results have been recorded.
"""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
def run(args,cwd=ROOT):
 print(f"\n[{cwd.relative_to(ROOT)}] {' '.join(args)}",flush=True)
 subprocess.run([sys.executable,"-B",*args],cwd=cwd,check=True)
def main():
 run(["experiments/v3_results/verify_public_aggregates.py"])
 run(["-m","unittest","discover","-s","tests","-p","test_v4*.py","-v"])
 run(["experiments/v4/results_v2/verify.py"])
 run(["-m","unittest","discover","-s","tests","-p","test_v5*.py","-v"])
 run(["experiments/v5/results_v1/verify.py"])
 run(["-m","unittest","test_workflow","-v"],ROOT/"experiments/v6")
 run(["-m","unittest","discover","-s","tests","-v"],ROOT/"runtime_guard")
 out=ROOT/"experiments/v6/results_v1"
 if out.is_dir() and all((out/n).is_file() for n in ("episodes.jsonl","metrics.json","manifest.json")):
  run(["experiments/v6/verify_outputs.py",str(out)])
 else:print("V6 saved GPU artifacts not present; skipped aggregate verification.")
 print("\nAll available CPU checks passed.")
if __name__=="__main__":main()
