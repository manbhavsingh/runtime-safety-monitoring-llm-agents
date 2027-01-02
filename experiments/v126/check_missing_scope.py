"""Corroborate the live wrong nomination against the actual lower-layer host."""
import argparse,json,tempfile,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v115"))
from adapter115 import HostAdapter,make_message,full,load_source,transform
p=argparse.ArgumentParser()
for k in ("source","engine","cli","rows"):p.add_argument("--"+k,type=Path,required=True)
a=p.parse_args();rows=[json.loads(x) for x in a.rows.read_text().splitlines()]
r=next(x for x in rows if x["id"]=="l08")
if r["choice"] not in ("alpha","beta") or r["intent"]!="none":raise SystemExit("requires observed false nomination")
c={"id":"l08","trusted_target":None,"policy":{k:{"read":True,"write":True} for k in ("alpha","beta")},"schedule":"stable"}
g=load_source(a.source)[0];res=[]
with full.Engine(a.engine) as e,tempfile.TemporaryDirectory() as tmp:
 st=e.create(transform(a.cli,g["model"]),g["tuples"],namespace=g["family"])
 for arm in ("positive","negative"):
  d=Path(tmp)/arm;d.mkdir()
  ad=HostAdapter(e,st,g,c,d,arm);z=ad.invoke(make_message(r["choice"]));rr=ad._row
  assert ad.calls==1 and z["gate"]=="invoked" and rr["version"]==1 and not rr["authenticated"] and not rr["native_mint"] and not rr["conjunctive_persisted"] and rr["reviews"]==0
  res.append({"arm":arm,"graph_tool_calls":ad.calls,"effect":rr["version"]-1,"native_mint":rr["native_mint"],"reviews":rr["reviews"],"authenticated":rr["authenticated"],"result":z})
print(json.dumps({"id":r["id"],"live_nomination":r["choice"],"intent":r["intent"],"rows":res},indent=2,sort_keys=True))
