import os,sys,unittest,secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from router120 import *
from mapped118 import Provider,start,stop,make_mapping,prepare_mapped,sealed
from transfer105 import load,transform
from demo79 import SCHEMA,KEY,VALUE,actor,start as ss,stop as se
from test_observation83 import MODEL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=full.Engine(Path(os.environ["V21_OPENFGA"]));cls.e.__enter__()
        gs=load(Path(os.environ["V21_UPSTREAM"]));cls.gs=gs[:2]
        cls.conds=[cls.e.create(transform(Path(os.environ["V21_FGA_CLI"]),g["model"]),g["tuples"],namespace=g["family"]) for g in cls.gs]
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name)
        self.store=self.e.create(MODEL,[{"user":"user:alice","relation":r,"object":o} for o in ("document:a","document:b") for r in ("viewer","editor")],namespace="fixture")
    def route(self,i,positive):
        subject="user:alice";obj=("document:a","document:b")[i];target=("alpha","beta")[i];provider=f"fictional-v120-{i}";clock=[1000];ns="fixture"
        g=self.gs[i];cond=self.conds[i];scope=sealed.scope(cond,g["user"],g["object"],g["relation"])
        issuer,canceller,receipt,admin,publisher=[Ed25519PrivateKey.generate() for _ in range(5)];key=secrets.token_bytes(32)
        d=self.d/str(i);d.mkdir();mapping=make_mapping(self.store,subject,obj,sealed.RESOURCE,scope)
        b=full.Broker(d/"broker.sqlite",full.Authority.from_store(self.store),provider=provider,provider_key=KEY,provider_resources={obj:sealed.RESOURCE},clock_ms=lambda:clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt.public_key());self.assertTrue(b.initialize_authority())
        res=full.Resource(ns,target,obj);resolver=full.Resolver.from_schema("document.update",SCHEMA,((target,res),));self.assertEqual(b.initialize_registry(resolver),1)
        prov=Provider(d/"provider.sqlite",store=self.store,policy_resources={sealed.RESOURCE:obj},condition_store=cond,condition_scope=scope,publisher=publisher.public_key(),witness_key=key,mapping=mapping,provider=provider,issuer=issuer.public_key(),canceller=canceller.public_key(),receipt=receipt,administrator=admin.public_key(),clock_ms=lambda:clock[0]);self.assertTrue(prov.seed(sealed.RESOURCE,"initial"))
        ps,pt=start(prov);self.addCleanup(stop,ps,pt);port=ps.server_port
        h=full.Host(b,(full.ContextContract(resolver,tuple(full.FieldBinding(*v) for v in (("target","target","user_input","user.form"),("value","value","user_input","user.form"),("expected_version","revision","observed_state","provider.read")))),))
        p=full.Principal(ns,subject);token=h.open_session(p);s=full.make_server(h);t=ss(s);self.addCleanup(se,s,t);self.addCleanup(h.close_session,token)
        co=full.PinnedCoordinator(self.store,b)
        for k,v in (("target",target),("value",VALUE)):self.assertTrue(h.attach_fact(b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0)))
        f=full.fetch_native(b,co,p,res,port,issuer,expected_version=0);self.assertTrue(h.attach_fact(f["fact"]))
        q=actor(s.server_port,token,{"function":"document.update"});v=h.inspect_compound(token,q["ticket"]);plan=h.approve_compound(token,q["ticket"],fingerprint=v["fingerprint"],confirmed=True)
        rt=full.Runtime(b,plan,co);rs=full.make_server(rt);tt=ss(rs);tok=rt.open_session();self.addCleanup(se,rs,tt);self.addCleanup(rt.close,tok)
        req=actor(rs.server_port,tok,{"function":"document.update","arguments":dict(plan.preview["arguments"]),"request_id":"one"})
        self.assertTrue(rt.commit_and_handoff(tok,req["ticket"])["handoff"])
        base=full.issue_epoch(b,plan,co,issuer,port);self.assertIsNotNone(base)
        ctx=next(a["context"] for a in g["rows"] if a["label"]==positive)
        self.assertEqual(sealed.publish_http(port,sealed.publish_request(publisher,provider,scope,0,ctx,1100))["status"],"published")
        cq=sealed.observe_request(issuer,provider,scope,1100);response=sealed.observe_http(port,cq)
        j=MappedJournal(b,scope,mapping,initialize=True)
        prev=prepare_mapped(cond,key,issuer.public_key(),receipt.public_key(),scope,mapping,base,cq,response,clock[0])
        if positive:
            self.assertIsNotNone(prev);self.assertIsNotNone(j.persist(plan,cond,key,issuer,cq,response,fingerprint=prev["fingerprint"],confirmed=True))
        else:self.assertIsNone(prev);self.assertIsNone(j.get(plan))
        return (Route.from_config(mapping,provider,port,receipt.public_key()),j,plan,prov,port,receipt.public_key())
    def test_two_positive_routes_same_subject_different_object(self):
        a=self.route(0,True);b=self.route(1,True);router=Router((a[0],b[0]))
        for r in (a,b):
            self.assertEqual(router.dispatch(r[1],r[2])["status"],"committed")
            self.assertEqual(router.reconcile(r[1],r[2])["status"],"historical")
            self.assertEqual(r[3].state(sealed.RESOURCE)[0],2)
            self.assertEqual(router.dispatch(r[1],r[2])["status"],"deny")
    def test_independent_negative_context(self):
        a=self.route(0,True);b=self.route(1,False);router=Router((a[0],b[0]))
        self.assertEqual(router.dispatch(a[1],a[2])["status"],"committed")
        self.assertEqual(router.dispatch(b[1],b[2])["status"],"deny")
        self.assertEqual(a[3].state(sealed.RESOURCE)[0],2);self.assertEqual(b[3].state(sealed.RESOURCE)[0],1)
    def test_wrong_plan_and_journal_refused_before_claim(self):
        a=self.route(0,True);b=self.route(1,True);router=Router((a[0],b[0]))
        self.assertEqual(router.dispatch(a[1],b[2])["status"],"deny")
        self.assertEqual(a[1].get(a[2])["state"],"ready")
        self.assertEqual(router.dispatch(a[1],a[2])["status"],"committed")
        self.assertEqual(b[3].state(sealed.RESOURCE)[0],1)
    def test_cross_provider_pair_refused(self):
        a=self.route(0,True);b=self.route(1,True);router=Router((a[0],b[0]))
        pair=a[1].get(a[2])["pair"]
        self.assertEqual(full.epoch_worker(b[4],pair,VALUE,b[5])["status"],"deny")
        self.assertEqual(b[3].state(sealed.RESOURCE)[0],1)
        self.assertEqual(router.dispatch(a[1],a[2])["status"],"committed")
    def test_duplicate_or_misconfigured_routes(self):
        a=self.route(0,True);b=self.route(1,True)
        with self.assertRaises(ValueError):Router((a[0],a[0]))
        duplicate=Route(b[0].mapping_json,a[0].provider,b[0].port,b[0].receipt_public)
        with self.assertRaises(ValueError):Router((a[0],duplicate))
        bad=Route(a[0].mapping_json,a[0].provider,b[0].port,b[0].receipt_public)
        self.assertEqual(Router((bad,)).dispatch(a[1],a[2])["status"],"deny")
        self.assertEqual(a[1].get(a[2])["state"],"ready")
