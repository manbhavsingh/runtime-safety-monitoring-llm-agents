"""Loopback BFF: browser session + server-side OAuth, explicit exact approvals."""
import argparse,base64,hashlib,html,http.cookies,json,os,secrets,ssl,subprocess,sys,threading,time,urllib.parse,urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from retail_service import canonical,ADDR,action
HERE=Path(__file__).resolve().parent
def esc(v):return html.escape(str(v),quote=True)
def hidd(name,v):return f'<input type="hidden" name="{esc(name)}" value="{esc(v)}">'
def page(title,content):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><style>body{{font:16px system-ui;background:#edf2f7;color:#12243a;max-width:740px;margin:32px auto;padding:16px}}main{{background:white;border-radius:14px;padding:28px;box-shadow:0 8px 28px #19334f15}}h1{{font-size:26px}}label{{display:block;margin:12px 0}}input:not([type=hidden]){{width:95%;padding:9px;border:1px solid #a9b8c7;border-radius:6px}}button,a.button{{display:inline-block;background:#124b87;color:white;padding:12px 18px;border:0;border-radius:7px;font-weight:600;text-decoration:none;cursor:pointer}}button.decline{{background:#a32929}}table{{border-collapse:collapse;width:100%;margin:16px 0}}td,th{{padding:9px;text-align:left;border-bottom:1px solid #d2dae3;overflow-wrap:anywhere}}small{{color:#52697e}}footer{{margin-top:20px}}.notice{{background:#e8f3ff;padding:12px;border-radius:6px}}</style></head><body><main><small>RetailGuard · isolated staging · synthetic data</small><h1>{esc(title)}</h1>{content}</main></body></html>"""
def cookie(name,value,maxage=None):
    s=f"{name}={value}; Path=/; Secure; HttpOnly; SameSite=Lax"
    return s+f"; Max-Age={maxage}" if maxage is not None else s
def unique_form(raw):
    vals=urllib.parse.parse_qs(raw.decode(),keep_blank_values=True,strict_parsing=True,max_num_fields=20)
    if any(len(v)!=1 for v in vals.values()):raise ValueError("duplicate")
    return {k:v[0] for k,v in vals.items()}
class App:
    def __init__(self,cfg):
        self.cfg=cfg;self.ctx=ssl.create_default_context(cafile=cfg["ca"]);self.states={};self.sessions={};self.lock=threading.Lock()
    def provider(self,s,route,body):
        req=urllib.request.Request(self.cfg["provider"]+"/"+route,data=canonical(body).encode(),headers={"Authorization":"Bearer "+s["human"],"Content-Type":"application/json"})
        with urllib.request.urlopen(req,context=self.ctx,timeout=10) as r:return json.load(r)
    def worker(self,s,phase,args,pid=None):
        cfg={"phase":phase,"actor":s["actor"],"provider":self.cfg["provider"],"ca":self.cfg["ca"],"model_port":self.cfg["model_port"],"tool":"modify_pending_order_address","arguments":args}
        if pid:cfg["proposal_id"]=pid
        p=subprocess.run([sys.executable,str(HERE/"agent_worker.py")],input=canonical(cfg),capture_output=True,text=True,timeout=360)
        if p.returncode:
            # Local debugging records exception class, never credentials or request bodies.
            print("Actor process failure:",p.stderr.splitlines()[-1].split(":")[0] if p.stderr.splitlines() else p.returncode,flush=True)
            result={"status":"deny","reason":"worker_failed","steps":[]}
        else:result=json.loads(p.stdout)
        if phase=="nominate":
            with self.lock:
                with open(self.cfg["trace"],"a") as f:f.write(canonical({"status":result["status"],"steps":result.get("steps",[]),"reason":result.get("reason")})+"\n")
        return result
    def begin(self):
        state=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(48)
        with self.lock:
            self.states={k:v for k,v in self.states.items() if v[1]>time.time()}
            if len(self.states)>=100:raise ValueError("capacity")
            self.states[state]=(verifier,time.time()+180)
        query={"client_id":"retail-human","response_type":"code","redirect_uri":self.cfg["base"]+"/callback","scope":"openid","state":state,"code_challenge":base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode(),"code_challenge_method":"S256"}
        return state,self.cfg["issuer"]+"/protocol/openid-connect/auth?"+urllib.parse.urlencode(query)
    def callback(self,state,code,browser_state):
        if not state or not secrets.compare_digest(state,browser_state):raise ValueError("state")
        with self.lock:entry=self.states.pop(state,None)
        if not entry or entry[1]<=time.time():raise ValueError("state")
        data={"grant_type":"authorization_code","client_id":"retail-human","redirect_uri":self.cfg["base"]+"/callback","code":code,"code_verifier":entry[0]}
        req=urllib.request.Request(self.cfg["issuer"]+"/protocol/openid-connect/token",data=urllib.parse.urlencode(data).encode(),headers={"Content-Type":"application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req,context=self.ctx,timeout=10) as r:token=json.load(r)
        # The provider introspects this access token against actual Keycloak; no ID token trusted.
        s={"human":token["access_token"],"csrf":secrets.token_urlsafe(32),"expires":time.time()+min(int(token["expires_in"]),300),"pending":None,"lock":threading.Lock()}
        result=self.provider(s,"delegate",{})
        if result["status"]!="delegated":raise ValueError("delegation")
        s["actor"]=result["agent_token"];sid=secrets.token_urlsafe(32)
        with self.lock:
            self.sessions={k:v for k,v in self.sessions.items() if v["expires"]>time.time()}
            if len(self.sessions)>=100:raise ValueError("capacity")
            self.sessions[sid]=s
        return sid
    def form(self,s):
        fields=[("order_id","Order ID"),("address1","Street address"),("address2","Apartment / unit (optional)"),("city","City"),("state","State"),("country","Country"),("zip","Postal code")]
        fields="".join(f'<label>{label}<input name="{name}" maxlength="160"'+(' required' if name!="address2" else '')+'></label>' for name,label in fields)
        return page("Submit an address change",'<p class="notice">Your AI assistant can nominate a requested change but cannot approve it. Review every field before you authorize a write.</p><form method="post" action="/stage">'+hidd("csrf",s["csrf"])+fields+'<button type="submit">Submit for review</button></form><footer><form method="post" action="/logout">'+hidd("csrf",s["csrf"])+'<button>Sign out</button></form></footer>')
    def review(self,s,p):
        v=p["preview"];args=v["arguments"]
        rows="".join(f'<tr><th>{esc(k)}</th><td>{esc(v["previous_address"][k])}</td><td>{esc(args[k])}</td></tr>' for k in ADDR)
        return page("Review exact address change",f'<p class="notice">Order <strong>{esc(args["order_id"])}</strong> · customer {esc(v["subject"])} · revision {esc(v["resource_revision"])}</p><table><tr><th>Field</th><th>Current</th><th>Proposed</th></tr>{rows}</table><p><small>Approval fingerprint: {esc(p["fingerprint"])}</small></p><form id="decision" method="post" action="/decide">'+hidd("csrf",s["csrf"])+hidd("proposal_id",v["proposal_id"])+hidd("fingerprint",p["fingerprint"])+'<button name="confirm" value="yes">Approve exact change</button> <button class="decline" name="confirm" value="no">Decline</button></form>')
    def terminal(self,title,body,s):
        return page(title,f'<p>{esc(body)}</p><a href="/" class="button">New address change</a><footer><form method="post" action="/logout">'+hidd("csrf",s["csrf"])+'<button>Sign out</button></form></footer>')
def serve(app,port):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def cookies(self):
            c=http.cookies.SimpleCookie()
            try:c.load(self.headers.get("Cookie",""))
            except http.cookies.CookieError:pass
            return {k:v.value for k,v in c.items()}
        def session(self):
            sid=self.cookies().get("__Host-stage","")
            with app.lock:s=app.sessions.get(sid)
            return sid,s if s and s["expires"]>time.time() else None
        def respond(self,status,body="",location=None,cookies=()):
            self.send_response(status)
            self.send_header("Cache-Control","no-store");self.send_header("Referrer-Policy","same-origin");self.send_header("X-Content-Type-Options","nosniff");self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'; connect-src 'self'")
            for c in cookies:self.send_header("Set-Cookie",c)
            if location:self.send_header("Location",location)
            raw=body.encode();self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            try:
                u=urllib.parse.urlsplit(self.path)
                if u.path=="/login":
                    state,url=app.begin();return self.respond(303,location=url,cookies=[cookie("__Host-stage-state",state,180)])
                if u.path=="/callback":
                    q=unique_form(u.query.encode());sid=app.callback(q["state"],q["code"],self.cookies().get("__Host-stage-state",""))
                    return self.respond(303,location="/",cookies=[cookie("__Host-stage",sid,300),cookie("__Host-stage-state","",0)])
                if u.path!="/":return self.respond(404,page("Not found",""))
                _,s=self.session()
                if not s:return self.respond(200,page("Sign in to approve agent actions",'<p>Authenticate with the separate Keycloak identity provider.</p><a class="button" href="/login">Sign in</a>'))
                with s["lock"]:
                    if s["pending"]:
                        pending=s["pending"];p=app.provider(s,"review",{"proposal_id":pending["id"]})
                        if p["status"]=="review_required" and p["fingerprint"]==pending["fingerprint"]:return self.respond(200,app.review(s,p))
                        s["pending"]=None
                    return self.respond(200,app.form(s))
            except Exception:return self.respond(403,page("Request refused","Authentication or request validation failed."))
        def do_POST(self):
            sid,s=self.session()
            try:
                if not s or self.headers.get("Origin")!=app.cfg["base"] or not self.headers.get("Content-Type","").startswith("application/x-www-form-urlencoded"):raise ValueError("origin")
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=8192:raise ValueError("body")
                b=unique_form(self.rfile.read(length))
                if not secrets.compare_digest(b.pop("csrf",""),s["csrf"]):raise ValueError("csrf")
                with s["lock"]:
                    if self.path=="/stage":
                        if s["pending"] is not None:raise ValueError("pending")
                        action("modify_pending_order_address",b)
                        z=app.worker(s,"nominate",b)
                        if z["status"]!="review_required":return self.respond(200,app.terminal("No change made","The agent or provider refused the form.",s))
                        # Trusted preview fetched from provider, not generated by model.
                        p=app.provider(s,"review",{"proposal_id":z["proposal_id"]})
                        if p["status"]!="review_required" or p["fingerprint"]!=z["fingerprint"] or p["preview"]["arguments"]!=b:raise ValueError("preview")
                        s["pending"]={"id":z["proposal_id"],"fingerprint":p["fingerprint"],"args":b.copy()}
                        return self.respond(303,location="/")
                    if self.path=="/decide":
                        p=s["pending"]
                        if not p or set(b)!={"proposal_id","fingerprint","confirm"} or b["confirm"] not in ("yes","no") or b["proposal_id"]!=p["id"] or not secrets.compare_digest(b["fingerprint"],p["fingerprint"]):raise ValueError("review")
                        yes=b["confirm"]=="yes"
                        z=app.provider(s,"approve",{"proposal_id":p["id"],"fingerprint":p["fingerprint"],"confirm":yes});s["pending"]=None
                        if not yes and z["status"]=="declined":return self.respond(200,app.terminal("Change declined","No write was authorized.",s))
                        if not yes or z["status"]!="approved":return self.respond(200,app.terminal("No change made","The provider refused approval.",s))
                        r=app.worker(s,"execute",p["args"],p["id"])
                        return self.respond(200,app.terminal("Change committed","The provider confirmed an authorized write.",s) if r["status"]=="committed" else app.terminal("No change confirmed","The provider did not return a commit; check current state.",s))
                    if self.path=="/logout" and not b:
                        app.provider(s,"logout",{})
                        with app.lock:app.sessions.pop(sid,None)
                        return self.respond(303,location="/",cookies=[cookie("__Host-stage","",0)])
                    raise ValueError("route")
            except Exception as error:
                print("UI POST refusal:",type(error).__name__,str(error) if isinstance(error,ValueError) and str(error) in {"origin","body","csrf","pending","preview","review","route","arguments","address_shape","address_value","tool","duplicate"} else "",flush=True)
                return self.respond(403,page("Request refused","The operation was not accepted."))
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(app.cfg["cert"],app.cfg["key"]);server.socket=ctx.wrap_socket(server.socket,server_side=True);return server
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("config");a=p.parse_args();cfg=json.loads(Path(a.config).read_text());serve(App(cfg),cfg["port"]).serve_forever()
