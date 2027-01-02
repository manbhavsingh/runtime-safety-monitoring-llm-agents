"""Run a fresh three-process staging integration with pinned Keycloak distribution."""
import argparse,base64,contextlib,hashlib,http.cookiejar,html.parser,json,os,secrets,socket,ssl,subprocess,sys,tempfile,time,urllib.parse,urllib.request,uuid,sqlite3
from pathlib import Path
from test_browser import run,D,E
from native_workflow import Native,hashfile
from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from retail_service import canonical
HERE=Path(__file__).resolve().parent
def port():
    with socket.socket() as s:s.bind(("127.0.0.1",0));return s.getsockname()[1]
def private(path,data):
    path.write_text(json.dumps(data));path.chmod(0o600)
def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:proc.wait(15)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
def main():
    p=argparse.ArgumentParser();p.add_argument("--keycloak",required=True);p.add_argument("--output",required=True);p.add_argument("--server",required=True);p.add_argument("--model",required=True);p.add_argument("--browser",required=True);args=p.parse_args();kc=Path(args.keycloak).resolve();output=Path(args.output).resolve();output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="retail-v134-") as tmp, contextlib.ExitStack() as stack:
        d=Path(tmp);os.chmod(d,0o700);cert=d/"cert.pem";key=d/"key.pem"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=127.0.0.1","-addext","subjectAltName=IP:127.0.0.1,DNS:localhost","-keyout",str(key),"-out",str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);key.chmod(0o600)
        ctx=ssl.create_default_context(cafile=str(cert));kcport=port();uiport=port();base=f"https://localhost:{uiport}";issuer=f"https://127.0.0.1:{kcport}/realms/staging";secret=secrets.token_urlsafe(48)
        passwords={n:secrets.token_urlsafe(24) for n in ("alice","bob")};ids={n:str(uuid.uuid4()) for n in passwords}
        human=lambda c,mapper:{"clientId":c,"enabled":True,"publicClient":True,"standardFlowEnabled":True,"directAccessGrantsEnabled":False,"redirectUris":[base+"/callback"],"attributes":{"pkce.code.challenge.method":"S256"},"protocolMappers":mapper}
        audience=[{"name":"retail-audience","protocol":"openid-connect","protocolMapper":"oidc-audience-mapper","config":{"included.client.audience":"retail-api","access.token.claim":"true","id.token.claim":"false"}}]
        realm={"realm":"staging","enabled":True,"sslRequired":"all","accessTokenLifespan":300,"clients":[human("retail-human",audience),{"clientId":"retail-api","enabled":True,"publicClient":False,"secret":secret,"standardFlowEnabled":False,"directAccessGrantsEnabled":False,"serviceAccountsEnabled":False}],"users":[{"id":ids[n],"username":n,"enabled":True,"emailVerified":True,"firstName":"Synthetic","lastName":"Customer","email":n+"@example.invalid","credentials":[{"type":"password","value":passwords[n],"temporary":False}],"requiredActions":[]} for n in passwords]}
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
        cfg={"database":str(d/"retail.db"),"ready":str(d/"ready.json"),"issuer":issuer,"client_secret":secret,"cert":str(cert),"key":str(key),"subjects":{v:k for k,v in ids.items()},"port":0}
        private(d/"provider.json",cfg)
        penv=os.environ.copy();penv["PYTHONPATH"]=os.pathsep.join(str(HERE.parent/x) for x in ["v128","v129","v131","v132","v133"])
        q=subprocess.Popen([sys.executable,str(HERE.parent/"v133/staging_provider.py"),str(d/"provider.json")],env=penv);stack.callback(stop,q)
        for _ in range(100):
            if (d/"ready.json").exists():break
            if q.poll() is not None:raise RuntimeError("provider exited")
            time.sleep(.1)
        else:raise RuntimeError("provider timeout")
        ready=json.loads((d/"ready.json").read_text());provider=f"https://127.0.0.1:{ready['port']}"
        model=stack.enter_context(Native(Path(args.server),Path(args.model)))
        print("Pinned local model ready",flush=True)
        ui={"base":base,"port":uiport,"provider":provider,"issuer":issuer,"ca":str(cert),"cert":str(cert),"key":str(key),"model_port":model.port,"trace":str(d/"native.jsonl")}
        private(d/"ui.json",ui);u=subprocess.Popen([sys.executable,str(HERE/"approval_ui.py"),str(d/"ui.json")],env=penv);stack.callback(stop,u)
        for _ in range(100):
            if u.poll() is not None:raise RuntimeError("UI exited")
            try:
                with urllib.request.urlopen(base,context=ctx,timeout=1) as r:assert r.status==200
                break
            except OSError:time.sleep(.1)
        else:raise RuntimeError("UI timeout")
        cert_obj=x509.load_pem_x509_certificate(cert.read_bytes());spki=base64.b64encode(hashlib.sha256(cert_obj.public_key().public_bytes(Encoding.DER,PublicFormat.SubjectPublicKeyInfo)).digest()).decode()
        def snapshot():
            with sqlite3.connect(d/"retail.db") as c:return {r[0]:{"address":json.loads(r[1]),"revision":r[2]} for r in c.execute("SELECT id,address,revision FROM orders")}
        rows=run(base,passwords,spki,snapshot,str(cert),Path(args.browser).resolve(),output/"review.png")
        traces=[json.loads(x) for x in (d/"native.jsonl").read_text().splitlines()]
        with sqlite3.connect(d/"retail.db") as c:
            receipts=[json.loads(r[0]) for r in c.execute("SELECT receipt FROM receipts ORDER BY proposal")]
            audits=dict(c.execute("SELECT event,COUNT(*) FROM audit GROUP BY event").fetchall())
        assert audits["committed"]==2 and len(receipts)==2
        pub=Ed25519PublicKey.from_public_bytes(base64.b64decode(ready["public_key"]))
        for receipt in receipts:pub.verify(base64.b64decode(receipt["signature"]),canonical(receipt["payload"]).encode())
        assert len(traces)==4 and [x["status"] for x in traces]==["review_required","review_required","deny","review_required"]
        assert all(s["valid_native"] for t in traces for s in t["steps"])
        result={"browser_checks":rows,"traces":traces,"receipts":receipts,"public_key":ready["public_key"],"audit_counts":audits,"snapshot":snapshot(),"model_sha256":hashfile(args.model),"server_sha256":hashfile(args.server)}
        (output/"results.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps({"browser_checks":len(rows),"model_calls":sum(len(t["steps"]) for t in traces),"commits":audits["committed"],"snapshot":snapshot()},indent=2),flush=True)
if __name__=="__main__":main()
