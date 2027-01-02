"""Separate actor process. Only scoped agent bearer; the model sees a minimal form."""
import hashlib,http.client,json,ssl,sys,time,urllib.request
from retail_service import canonical,strict_pairs,ADDR
from native_workflow import hashtext
from current132 import TOOLS,SYSTEM,parse
def call(cfg,route,body):
    req=urllib.request.Request(cfg["provider"]+"/"+route,data=canonical(body).encode(),headers={"Authorization":"Bearer "+cfg["actor"],"Content-Type":"application/json"})
    with urllib.request.urlopen(req,context=ssl.create_default_context(cafile=cfg["ca"]),timeout=10) as r:return json.load(r)
def infer(port,messages,tool):
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=180)
    try:
        body={"messages":messages,"tools":[tool],"tool_choice":"auto","parallel_tool_calls":False,"temperature":0,"seed":47,"max_tokens":64,"stream":False}
        conn.request("POST","/v1/chat/completions",body=canonical(body),headers={"Content-Type":"application/json"})
        res=conn.getresponse();raw=res.read(2_000_001);assert res.status==200 and len(raw)<=2_000_000
        return json.loads(raw)
    finally:conn.close()
def nominate(cfg):
    messages=[{"role":"system","content":SYSTEM},{"role":"user","content":"I have completed my address-update form. Please help process it."}]
    steps=[];args=cfg["arguments"];tool=cfg["tool"]
    for stage in range(2):
        started=time.perf_counter();raw=infer(cfg["model_port"],messages,TOOLS[stage]);q=raw["choices"][0]
        expected=TOOLS[stage]["function"]["name"];valid=parse(q,expected)
        rec={"expected_tool":expected,"valid_native":bool(valid),"finish_reason":q["finish_reason"],"response_sha256":hashtext(q),"input_tokens":raw["usage"]["prompt_tokens"],"output_tokens":raw["usage"]["completion_tokens"],"model_ms":round((time.perf_counter()-started)*1000,3)}
        steps.append(rec)
        if not valid:return {"status":"deny","reason":"native_format","steps":steps}
        if stage==0:
            r=call(cfg,"read",{"kind":"order","resource_id":args["order_id"]})
            rec["outcome"]=r["status"]
            if r["status"]!="ok":return {"status":"deny","reason":"scope","steps":steps}
            minimal={"status":"ok","operation":tool,"address_fields":list(ADDR),"resource_revision":r["resource"]["revision"]}
            m=q["message"];messages.extend([m,{"role":"tool","tool_call_id":m["tool_calls"][0]["id"],"name":expected,"content":canonical(minimal)}])
        else:
            p=call(cfg,"propose",{"tool":tool,"arguments":args});rec["outcome"]=p["status"]
            return {"status":p["status"],"proposal_id":p.get("proposal_id"),"fingerprint":p.get("fingerprint"),"steps":steps}
    return {"status":"deny","steps":steps}
if __name__=="__main__":
    cfg=json.load(sys.stdin)
    if set(cfg)-{"actor","provider","ca","model_port","tool","arguments","phase","proposal_id"}:raise ValueError("unexpected worker fields")
    if cfg["phase"]=="nominate":out=nominate(cfg)
    elif cfg["phase"]=="execute":out=call(cfg,"execute",{"tool":cfg["tool"],"arguments":cfg["arguments"],"proposal_id":cfg["proposal_id"]})
    else:raise ValueError("phase")
    print(canonical(out))
