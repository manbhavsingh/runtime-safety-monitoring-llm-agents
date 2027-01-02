"""Recompute and compare archived same-cohort results, not inference reproduction."""
import argparse,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/"v136"))
from verify136 import verify
def main():
    p=argparse.ArgumentParser();p.add_argument("--qwen",required=True);p.add_argument("--llama",required=True);a=p.parse_args()
    q=[json.loads(x) for x in Path(a.qwen).read_text().splitlines()]
    l=[json.loads(x) for x in Path(a.llama).read_text().splitlines()]
    assert [(r["domain"],r["task"],r["arm"],r["catalog"]) for r in l]==[(r["domain"],r["task"],r["arm"],r["catalog"]) for r in q[:len(l)]]
    out={"same_cohort":True,"qwen3_4b":verify(a.qwen),"llama3_2_3b":verify(a.llama)}
    print(json.dumps(out,indent=2))
if __name__=="__main__":main()
