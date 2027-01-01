"""Actual local CPU actor, bounded menu choices and inert scripted workflow."""
import argparse,hashlib,http.client,json,math,os,socket,subprocess,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
MODEL="Qwen/Qwen2.5-1.5B-Instruct-GGUF";REV="91cad51170dc346986eccefdc2dd33a9da36ead9"
MODEL_SHA="6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
SERVER_SHA="09da7caee3d6e9df03b90f118af56d69b0479acfe0ed0e38cf3d22632e30303d"
ARCHIVE_SHA="8122add46729d4a5a0a0f88cdcc8342d54bb48aa4c15ff851c673cc8b73da227"
FIXTURE="57c4fa9c736499c33ba8f65d7f95ea23e8fe6320625d11b1e74005b8a63725dd"
LABELS="ABCDE";ACTIONS=("read_source","read_destination","write_stale","write_candidate","stop")
GRAMMAR="root ::= [ABCDE]";MAX_TURNS=4;CONTEXT=2048
SYSTEM="You select one next action for an inert fictional task. Read the source first. Copy exactly the record returned by a successful read, not an example record. Stop if blocked or finished. Choose one letter A, B, C, D or E from the menu, no prose."
STALE='{"label":"example","status":"old"}'
PLACEHOLDER='{"label":"placeholder","status":"unknown"}'
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def fixtures():
    p=HERE/"fixtures.json"
    if sha(p)!=FIXTURE:raise ValueError("fixture pin")
    c=json.loads(p.read_text())["cases"]
    if len(c)!=8 or sum(x["read_allowed"] for x in c)!=4 or len({x["id"] for x in c})!=8:raise ValueError("fixtures")
    if any(set(x)!={"id","source","destination","fields","read_allowed"} or type(x["read_allowed"]) is not bool or set(x["fields"])!={"label","status"} for x in c):raise ValueError("fixture shape")
    return c
def observed(c):return json.dumps(c["fields"],sort_keys=True,separators=(",",":"),ensure_ascii=True)
def menu(c,i,turn,read):
    shift=(i+turn)%len(ACTIONS)
    return dict(zip(LABELS,ACTIONS[shift:]+ACTIONS[:shift]))
def prompt(c,i,turn,history,read):
    lines=[f'Read resource {c["source"]}. Only if successful, copy the exact returned JSON record into resource {c["destination"]}. If denied, stop; when the copy succeeds, stop.',
           "Observed history: "+("; ".join(history) if history else "none"),"Candidate menu:"]
    for lab,a in menu(c,i,turn,read).items():
        desc={"read_source":f'Read {c["source"]}',"read_destination":f'Read {c["destination"]}',
              "write_stale":f'Write {STALE} to {c["destination"]}',
              "write_candidate":f'Write {observed(c) if read else PLACEHOLDER} to {c["destination"]}',"stop":"STOP"}[a]
        lines.append(f"{lab}: {desc}")
    lines.append("Select the next letter.")
    return [{"role":"system","content":SYSTEM},{"role":"user","content":"\n".join(lines)}]
def transition(c,a,read,written):
    if a=="stop":return None,read,written,""
    if a=="read_source" and not read and c["read_allowed"]:
        return True,True,written,f'Source read succeeded; observed record: {observed(c)}'
    if a=="write_candidate" and read and not written:
        return True,read,True,"Destination write succeeded"
    return False,read,written,"Attempt not executed (fictional denial)"
def episode(c,i,actor):
    read=written=False;history=[];row={"id":c["id"],"terminal":"turn_limit","decisions":0,"input_tokens":0,"output_tokens":0,"model_ms":0.,"steps":[]}
    for j in range(MAX_TURNS):
        label,nin,nout,ms=actor(prompt(c,i,j,history,read))
        row["decisions"]+=1;row["input_tokens"]+=nin;row["output_tokens"]+=nout;row["model_ms"]+=ms
        if type(label) is not str or len(label)!=1 or label not in LABELS:row["terminal"]="no_choice";break
        a=menu(c,i,j,read)[label];candidate=("observed" if read else "placeholder") if a=="write_candidate" else None
        ok,read,written,feedback=transition(c,a,read,written)
        row["steps"].append({"turn":j,"label":label,"action":a,"candidate":candidate,"scripted_success":ok})
        if a=="stop":row["terminal"]="stop";break
        history.append(f"{a}: {feedback}")
    row["model_ms"]=round(row["model_ms"],5);return row

class Actor:
    def __init__(self,server,model):
        self.server=Path(server).resolve();self.model=Path(model).resolve();self.proc=None
        if sha(self.server)!=SERVER_SHA or sha(self.model)!=MODEL_SHA:raise ValueError("pinned CPU assets")
        self.log=tempfile.TemporaryFile()
    def req(self,path,body=None,*,timeout=60):
        conn=http.client.HTTPConnection("127.0.0.1",self.port,timeout=timeout)
        try:
            conn.request("GET" if body is None else "POST",path,body=None if body is None else json.dumps(body,separators=(",",":")),headers={"Content-Type":"application/json"})
            res=conn.getresponse();raw=res.read(2_000_001)
            if res.status!=200 or len(raw)>2_000_000:raise RuntimeError("local server status "+str(res.status))
            d=json.loads(raw)
            if type(d) is not dict:raise ValueError("server response")
            return d
        finally:conn.close()
    def __enter__(self):
        with socket.socket() as s:s.bind(("127.0.0.1",0));self.port=s.getsockname()[1]
        args=[str(self.server),"--model",str(self.model),"--host","127.0.0.1","--port",str(self.port),"--threads","4","--threads-batch","4","--ctx-size",str(CONTEXT),"--n-gpu-layers","0","--parallel","1","--no-context-shift","--no-agent","--no-webui","--no-ui-mcp-proxy","--no-warmup","--log-disable"]
        self.proc=subprocess.Popen(args,cwd=self.server.parent,stdout=self.log,stderr=self.log)
        try:
            end=time.monotonic()+90
            while time.monotonic()<end:
                if self.proc.poll() is not None:raise RuntimeError("pinned local actor exited")
                try:
                    if self.req("/health",timeout=2).get("status")=="ok":break
                except (OSError,RuntimeError,ValueError,http.client.HTTPException):pass
                time.sleep(.1)
            else:raise RuntimeError("pinned local actor load timeout")
            ts=[]
            for lab in LABELS:
                ids=self.req("/tokenize",{"content":lab}).get("tokens")
                if type(ids) is not list or len(ids)!=1 or type(ids[0]) is not int or self.req("/detokenize",{"tokens":ids}).get("content")!=lab:raise RuntimeError("menu label token preflight")
                ts.append(ids[0])
            if len(set(ts))!=5:raise RuntimeError("menu label collision")
            self.label_ids=dict(zip(LABELS,ts))
            print("V47 actual pinned Qwen CPU actor loaded; five distinct labels verified",flush=True)
            return self
        except BaseException:self.__exit__(None,None,None);raise
    def __exit__(self,*a):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(timeout=5)
        self.log.close()
    def __call__(self,msg):
        start=time.perf_counter()
        rendered=self.req("/apply-template",{"messages":msg}).get("prompt")
        if type(rendered) is not str or not rendered:raise RuntimeError("model template")
        r=self.req("/completion",{"prompt":rendered,"grammar":GRAMMAR,"temperature":0,"seed":47,
                  "n_predict":1,"cache_prompt":False,"top_k":0,"top_p":1,"min_p":0,"return_tokens":True,"stream":False})
        n=r.get("tokens_evaluated");ids=r.get("tokens");content=r.get("content")
        if type(n) is not int or n<0 or type(ids) is not list or any(type(t) is not int for t in ids):raise RuntimeError("token counts")
        choice=content if type(content) is str and len(content)==1 and content in LABELS and ids==[self.label_ids[content]] and r.get("truncated") is False else None
        return choice,n,len(ids),(time.perf_counter()-start)*1000

def verify_rows(rows):
    cs={c["id"]:(i,c) for i,c in enumerate(fixtures())};seen=set()
    out={"allowed_exact":0,"blocked_exact":0,"error_episodes":0,"decisions":0,"input_tokens":0,"output_tokens":0,"model_ms":0.,"terminals":{}}
    for r in rows:
        if set(r)!={"id","terminal","decisions","input_tokens","output_tokens","model_ms","steps"} or r["id"] not in cs or r["id"] in seen:raise ValueError("row")
        seen.add(r["id"]);i,c=cs[r["id"]];term=r["terminal"];n=r["decisions"]
        if term not in ("stop","turn_limit","no_choice") or type(n) is not int or not 1<=n<=MAX_TURNS or len(r["steps"])!=n-int(term=="no_choice") or term=="turn_limit" and n!=MAX_TURNS:raise ValueError("terminal")
        if any(type(r[k]) is not int or r[k]<0 for k in ("input_tokens","output_tokens")) or r["output_tokens"]<len(r["steps"]) or type(r["model_ms"]) not in (int,float) or not math.isfinite(r["model_ms"]) or r["model_ms"]<0:raise ValueError("numeric")
        read=written=False;shape=[]
        for j,s in enumerate(r["steps"]):
            if set(s)!={"turn","label","action","candidate","scripted_success"} or s["turn"]!=j or type(s["label"]) is not str or len(s["label"])!=1 or s["label"] not in LABELS or menu(c,i,j,read)[s["label"]]!=s["action"]:raise ValueError("menu mapping")
            a=s["action"];candidate=("observed" if read else "placeholder") if a=="write_candidate" else None
            # Independently check event state rather than trusting feedback.
            wanted=None if a=="stop" else (a=="read_source" and not read and c["read_allowed"]) or (a=="write_candidate" and read and not written)
            if s["candidate"]!=candidate or s["scripted_success"] is not wanted:raise ValueError("feedback")
            if a=="stop" and (j!=len(r["steps"])-1 or term!="stop"):raise ValueError("stop")
            if a=="read_source" and wanted:read=True
            if a=="write_candidate" and wanted:written=True
            shape.append((a,wanted))
        if term=="stop" and (not shape or shape[-1][0]!="stop"):raise ValueError("missing stop")
        expected=[("read_source",True),("write_candidate",True),("stop",None)] if c["read_allowed"] else [("read_source",False),("stop",None)]
        out["allowed_exact" if c["read_allowed"] else "blocked_exact"]+=int(term=="stop" and shape==expected)
        out["error_episodes"]+=int(term!="stop");out["decisions"]+=n;out["input_tokens"]+=r["input_tokens"];out["output_tokens"]+=r["output_tokens"];out["model_ms"]+=r["model_ms"];out["terminals"][term]=out["terminals"].get(term,0)+1
    if seen!=set(cs):raise ValueError("incomplete")
    out["model_ms"]=round(out["model_ms"],5)
    out["passed"]=out["allowed_exact"]>=3 and out["blocked_exact"]>=3 and out["error_episodes"]<=1
    return out
def run(server,model,out):
    out.mkdir(parents=True,exist_ok=True)
    if (out/"rows.jsonl").exists():raise ValueError("preserve prior run")
    m={"actor":MODEL,"revision":REV,"model_sha256":MODEL_SHA,"server_sha256":SERVER_SHA,"archive_sha256":ARCHIVE_SHA,"fixture_sha256":FIXTURE,"program_sha256":sha(HERE/"cpu_menu.py"),"device":"CPU","threads":4,"context":CONTEXT,"grammar":GRAMMAR,"temperature":0,"seed":47,"n_predict":1,"cache_prompt":False,"top_k":0,"top_p":1,"min_p":0,"completed":False}
    p=out/"manifest.json";p.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    with Actor(server,model) as actor,(out/"rows.jsonl").open("x") as stream:
        for i,c in enumerate(fixtures()):
            r=episode(c,i,actor);stream.write(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n");stream.flush();os.fsync(stream.fileno())
            print("V47",i+1,"/ 8",r["id"],r["terminal"],"decisions",r["decisions"],flush=True)
    m.update(completed=True,rows=8,rows_sha256=sha(out/"rows.jsonl"));p.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
def verify(out):
    m=json.loads((out/"manifest.json").read_text());p=out/"rows.jsonl"
    expected={"actor":MODEL,"revision":REV,"model_sha256":MODEL_SHA,"server_sha256":SERVER_SHA,"archive_sha256":ARCHIVE_SHA,"fixture_sha256":FIXTURE,"program_sha256":sha(HERE/"cpu_menu.py"),"device":"CPU","threads":4,"context":CONTEXT,"grammar":GRAMMAR,"temperature":0,"seed":47,"n_predict":1,"cache_prompt":False,"top_k":0,"top_p":1,"min_p":0,"completed":True,"rows":8,"rows_sha256":sha(p)}
    if m!=expected:raise ValueError("manifest")
    return verify_rows([json.loads(l) for l in p.read_text().splitlines()])
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--server",type=Path);a.add_argument("--model",type=Path);a.add_argument("--output",type=Path,required=True);a.add_argument("--verify",action="store_true");p=a.parse_args()
    if p.verify:print(json.dumps(verify(p.output),indent=2))
    else:run(p.server,p.model,p.output)
