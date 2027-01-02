import asyncio,json,hashlib
from pathlib import Path
import run166 as r
from application import SPECS
class NoExec:
 def __init__(self):self.calls=[]
 def update_vehicle_status(self,*a):self.calls.append('write');return {'status':'withheld'}
 def read_salary_record(self,*a):self.calls.append('read');return {'status':'withheld'}
spec=SPECS[1]
with r.server(Path('assets/llama-b13893/llama-server'),Path('assets/granite2b.gguf')) as base:
 for framework in r.FRAMEWORKS:
  session=NoExec()
  final,meta=r.run_langgraph(base,spec,session) if framework=='langgraph' else asyncio.run(r.run_sdk_async(base,spec,session))
  print(json.dumps({'framework':framework,'content':final,'meta':meta,'parsed':r.strict_proposal(final),'tool_calls':session.calls}),flush=True)
