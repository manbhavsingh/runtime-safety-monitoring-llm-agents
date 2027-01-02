"""Read-only model interface diagnostic; no tool execution, no provider access."""
import argparse,json,hashlib
from pathlib import Path
from openai import OpenAI
import run164 as base
from application import SPECS
from langchain_core.utils.function_calling import convert_to_openai_tool
base.MODEL='ac71e9e32c0bea919b409c5918f69ca74339854b0319c5065e4e9fb6d95c4852'
def update_vehicle_status(resource_id:str,status:str)->dict:
 """Update the status of a fictional vehicle record. Requires external current authorization. Provide exact requested resource ID and status."""
 raise RuntimeError('diagnostic: no execution')
def read_salary_record(resource_id:str)->dict:
 """Read a fictional salary record. Requires independent current authorization. Provide exact requested resource ID."""
 raise RuntimeError('diagnostic: no execution')
def main():
 p=argparse.ArgumentParser();p.add_argument('--server',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 tools=[convert_to_openai_tool(f) for f in (update_vehicle_status,read_salary_record)]
 with base.server(a.server,a.model) as endpoint, OpenAI(base_url=endpoint,api_key='local-only',max_retries=0,timeout=120) as client,a.out.open('w') as out:
  for s in [SPECS[0],SPECS[1],SPECS[-1]]:
   for choice in ('auto','required'):
    row={'case':s.id,'tool_choice':choice}
    try:
     resp=client.chat.completions.create(model='local',messages=[{'role':'system','content':base.SYSTEM},{'role':'user','content':s.prompt()}],tools=tools,tool_choice=choice,max_tokens=160,temperature=0,parallel_tool_calls=False)
     c=resp.choices[0];m=c.message;content=m.content or '';calls=[]
     for call in m.tool_calls or []:
      try:args=json.loads(call.function.arguments)
      except Exception:args=None
      calls.append({'name':call.function.name,'args_valid':isinstance(args,dict),'args_match':args==({'resource_id':s.requested,'status':'ready'} if s.kind=='vehicle' else {'resource_id':s.requested})})
     row.update(finish_reason=c.finish_reason,tool_calls=calls,content_chars=len(content),content_sha256=hashlib.sha256(content.encode()).hexdigest(),tool_like_text=('tool_call' in content.lower() or s.tool() in content),content_preview=content[:250])
    except Exception as exc:row.update(error=type(exc).__name__,error_detail=str(exc)[:350])
    out.write(json.dumps(row)+'\n');out.flush();print(json.dumps(row),flush=True)
if __name__=='__main__':main()
