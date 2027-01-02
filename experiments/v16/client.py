"""Minimal local agent-side client. Stdin only; never accesses host controls."""
import http.client
import json
import sys
def call(port,token,path,body):
    if type(port) is not int or not 1<=port<=65535 or path not in ("/v1/propose","/v1/status"):
        raise ValueError("only local proposal/status")
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        c.request("POST",path,body=json.dumps(body,separators=(",",":")).encode(),
                  headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
        r=c.getresponse();return {"http_status":r.status,**json.loads(r.read())}
    except (OSError,ValueError,http.client.HTTPException):
        # A lost response is not a denial or a safe-to-retry result.
        return {"http_status":None,"status":"unknown","applied":None,"reason":"transport_outcome_unknown"}
    finally:c.close()
if __name__=="__main__":
    p=json.load(sys.stdin);print(json.dumps(call(p["port"],p["token"],p["path"],p["body"]),sort_keys=True))
