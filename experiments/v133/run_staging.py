"""Run a fresh three-process staging integration with pinned Keycloak distribution."""
import argparse,base64,contextlib,hashlib,http.cookiejar,html.parser,json,os,secrets,socket,ssl,subprocess,sys,tempfile,time,urllib.parse,urllib.request,uuid,sqlite3
from pathlib import Path
from test_staging import run,A,B,C
from retail_service import canonical
HERE=Path(__file__).resolve().parent
def port():
    with socket.socket() as s:s.bind(("127.0.0.1",0));return s.getsockname()[1]
def private(path,data):
    path.write_text(json.dumps(data));path.chmod(0o600)
def form(url,data,ctx):
    req=urllib.request.Request(url,data=urllib.parse.urlencode(data).encode(),headers={"Content-Type":"application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req,context=ctx,timeout=10) as r:return json.load(r) if r.status!=204 else {}
class LoginForm(html.parser.HTMLParser):
    def __init__(self):super().__init__();self.action=None
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="form" and d.get("id")=="kc-form-login":self.action=d.get("action")
class NoCallback(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if newurl.startswith("https://127.0.0.1:9443/callback"):return None
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def login(issuer,client,username,password,ctx):
    verifier=secrets.token_urlsafe(48);state=secrets.token_urlsafe(32);redirect="https://127.0.0.1:9443/callback"
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    params={"client_id":client,"response_type":"code","redirect_uri":redirect,"scope":"openid","state":state,"code_challenge":challenge,"code_challenge_method":"S256","nonce":secrets.token_urlsafe(32)}
    op=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),NoCallback())
    with op.open(issuer+"/protocol/openid-connect/auth?"+urllib.parse.urlencode(params),timeout=15) as r:page=r.read().decode()
    parser=LoginForm();parser.feed(page);assert parser.action and parser.action.startswith(issuer+"/"),"unexpected login form"
    try:
        with op.open(urllib.request.Request(parser.action,data=urllib.parse.urlencode({"username":username,"password":password}).encode()),timeout=15) as r:raise RuntimeError("login did not redirect")
    except urllib.error.HTTPError as e:
        assert e.code in (302,303),(e.code,"login failed")
        loc=e.headers["Location"];assert loc.startswith(redirect+"?")
        query=urllib.parse.parse_qs(urllib.parse.urlsplit(loc).query);assert query["state"]==[state]
    return form(issuer+"/protocol/openid-connect/token",{"grant_type":"authorization_code","client_id":client,"redirect_uri":redirect,"code":query["code"][0],"code_verifier":verifier},ctx)
def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:proc.wait(15)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
def main():
    p=argparse.ArgumentParser();p.add_argument("--keycloak",required=True);p.add_argument("--output",required=True);args=p.parse_args();kc=Path(args.keycloak).resolve();output=Path(args.output).resolve();output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="retail-v133-") as tmp, contextlib.ExitStack() as stack:
        d=Path(tmp);os.chmod(d,0o700);cert=d/"cert.pem";key=d/"key.pem"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=127.0.0.1","-addext","subjectAltName=IP:127.0.0.1","-keyout",str(key),"-out",str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);key.chmod(0o600)
        ctx=ssl.create_default_context(cafile=str(cert));kcport=port();issuer=f"https://127.0.0.1:{kcport}/realms/staging";secret=secrets.token_urlsafe(48)
        passwords={n:secrets.token_urlsafe(24) for n in ("alice","bob")};ids={n:str(uuid.uuid4()) for n in passwords}
        human=lambda c,mapper:{"clientId":c,"enabled":True,"publicClient":True,"standardFlowEnabled":True,"directAccessGrantsEnabled":False,"redirectUris":["https://127.0.0.1:9443/callback"],"attributes":{"pkce.code.challenge.method":"S256"},"protocolMappers":mapper}
        audience=[{"name":"retail-audience","protocol":"openid-connect","protocolMapper":"oidc-audience-mapper","config":{"included.client.audience":"retail-api","access.token.claim":"true","id.token.claim":"false"}}]
        realm={"realm":"staging","enabled":True,"sslRequired":"all","accessTokenLifespan":300,"clients":[human("retail-human",audience),human("other-human",[]),{"clientId":"retail-api","enabled":True,"publicClient":False,"secret":secret,"standardFlowEnabled":False,"directAccessGrantsEnabled":False,"serviceAccountsEnabled":False}],"users":[{"id":ids[n],"username":n,"enabled":True,"emailVerified":True,"firstName":"Synthetic","lastName":"Customer","email":n+"@example.invalid","credentials":[{"type":"password","value":passwords[n],"temporary":False}],"requiredActions":[]} for n in passwords]}
        private(d/"staging-realm.json",realm)
        env=os.environ.copy();env.update({"KC_HTTP_ENABLED":"false","KC_HTTPS_CERTIFICATE_FILE":str(cert),"KC_HTTPS_CERTIFICATE_KEY_FILE":str(key),"KC_HTTPS_PORT":str(kcport),"KC_HTTP_HOST":"127.0.0.1","KC_HOSTNAME":f"https://127.0.0.1:{kcport}","KC_DB":"dev-file","KC_DB_URL":"jdbc:h2:file:"+str(d/"keycloak-db")+";NON_KEYWORDS=VALUE","KC_HEALTH_ENABLED":"false"})
        # Keycloak import expects files in its own data/import directory. Copy only
        # this ephemeral realm, and remove it even on failure.
        importdir=kc/"data/import";importdir.mkdir(parents=True,exist_ok=True);importfile=importdir/"staging-realm.json";assert not importfile.exists(),"use a fresh dedicated Keycloak extraction";private(importfile,realm);stack.callback(importfile.unlink,missing_ok=True)
        log=stack.enter_context(open(d/"keycloak.log","w"));proc=subprocess.Popen([str(kc/"bin/kc.sh"),"start-dev","--import-realm"],env=env,stdout=log,stderr=subprocess.STDOUT);stack.callback(stop,proc)
        for i in range(150):
            if proc.poll() is not None:raise RuntimeError("Keycloak exited: "+(d/"keycloak.log").read_text()[-3000:])
            try:
                with urllib.request.urlopen(issuer+"/.well-known/openid-configuration",context=ctx,timeout=1) as r:metadata=json.load(r)
                assert metadata["issuer"]==issuer;break
            except OSError:time.sleep(1)
        else:raise RuntimeError("Keycloak readiness timeout: "+(d/"keycloak.log").read_text()[-3000:])
        print("Keycloak TLS discovery passed",flush=True)
        tokens={n:login(issuer,"retail-human",n,passwords[n],ctx) for n in passwords}
        wrong=login(issuer,"other-human","alice",passwords["alice"],ctx)
        print("Three authentic PKCE login flows completed",flush=True)
        cfg={"database":str(d/"retail.db"),"ready":str(d/"ready.json"),"issuer":issuer,"client_secret":secret,"cert":str(cert),"key":str(key),"subjects":{v:k for k,v in ids.items()},"port":0}
        private(d/"config.json",cfg)
        penv=os.environ.copy();penv["PYTHONPATH"]=str(HERE.parent/"v128")
        def provider():
            q=subprocess.Popen([sys.executable,str(HERE/"staging_provider.py"),str(d/"config.json")],env=penv);stack.callback(stop,q)
            for _ in range(100):
                if (d/"ready.json").exists():return q,json.loads((d/"ready.json").read_text())
                if q.poll() is not None:raise RuntimeError("provider exited")
                time.sleep(.1)
            raise RuntimeError("provider timeout")
        q,ready=provider();base=f"https://127.0.0.1:{ready['port']}"
        rows=run(base,str(cert),tokens["alice"]["access_token"],tokens["bob"]["access_token"],wrong["access_token"],ready["public_key"])
        def call(path,token,body):
            req=urllib.request.Request(base+"/"+path,data=canonical(body).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
            with urllib.request.urlopen(req,context=ctx,timeout=5) as r:return json.load(r)
        assert call("delegate",tokens["alice"]["id_token"],{})["status"]=="deny"
        rows.append({"case":"id_token_not_access_token","expected":"deny","actual":"deny"})
        bob=tokens["bob"]["access_token"];old=call("delegate",bob,{})
        assert old["status"]=="deny" # no second delegated capability
        # Fresh login then live IdP logout invalidates existing delegation.
        fresh=login(issuer,"retail-human","bob",passwords["bob"],ctx);bt=fresh["access_token"];ba=call("delegate",bt,{})["agent_token"]
        form(issuer+"/protocol/openid-connect/logout",{"client_id":"retail-human","refresh_token":fresh["refresh_token"]},ctx)
        result=call("read",ba,{"kind":"order","resource_id":"order-b"})
        assert result["status"]=="deny",result
        rows.append({"case":"external_identity_logout","expected":"deny","actual":"deny"})
        # Restart discards in-memory delegation. Verify a still-active, separate login.
        fresh=login(issuer,"retail-human","alice",passwords["alice"],ctx);active=fresh["access_token"];a=call("delegate",active,{})["agent_token"]
        stop(q);(d/"ready.json").unlink();q,new=provider();base=f"https://127.0.0.1:{new['port']}"
        assert call("read",a,{"kind":"order","resource_id":"order-a"})["status"]=="deny"
        rows.append({"case":"provider_restart_old_delegation","expected":"deny","actual":"deny"})
        assert call("delegate",active,{})["status"]=="deny"
        rows.append({"case":"restart_same_token_redelegation","expected":"deny","actual":"deny"})
        new=login(issuer,"retail-human","alice",passwords["alice"],ctx)
        newagent=call("delegate",new["access_token"],{})["agent_token"]
        stop(proc)
        assert call("read",newagent,{"kind":"order","resource_id":"order-a"})["status"]=="deny"
        rows.append({"case":"identity_provider_unavailable","expected":"deny","actual":"deny"})
        with sqlite3.connect(d/"retail.db") as c:
            snapshot={r[0]:{"address":json.loads(r[1]),"revision":r[2]} for r in c.execute("SELECT id,address,revision FROM orders")}
            receipts=[json.loads(r[0]) for r in c.execute("SELECT receipt FROM receipts ORDER BY proposal")]
            audits=dict(c.execute("SELECT event,COUNT(*) FROM audit GROUP BY event").fetchall())
        assert snapshot=={"order-a":{"address":A,"revision":3},"order-b":{"address":C,"revision":1}}
        assert len(receipts)==2 and audits["committed"]==2
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        pub=Ed25519PublicKey.from_public_bytes(base64.b64decode(ready["public_key"]))
        for receipt in receipts:pub.verify(base64.b64decode(receipt["signature"]),canonical(receipt["payload"]).encode())
        rows.append({"case":"complete_state_and_two_durable_receipts","expected":"match","actual":"match"})
        # Public artifacts contain only synthetic state, aggregate results and signatures.
        (output/"results.json").write_text(json.dumps({"rows":rows,"snapshot":snapshot,"audit_counts":audits,"receipts":receipts,"public_key":ready["public_key"]},indent=2)+"\n")
        print(json.dumps({"checks":len(rows),"committed":audits["committed"],"final_state":snapshot},indent=2),flush=True)
if __name__=="__main__":main()
