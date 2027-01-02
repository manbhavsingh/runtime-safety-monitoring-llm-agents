import json,os,subprocess,sys,tempfile,unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Thread
HERE=Path(__file__).resolve().parent
for v in ("v42","v43","v46","v30"):sys.path.insert(0,str(HERE.parent/v))
from pinned import Authority,PinnedCoordinator,make_service,Engine,Binding,Task,Resource,task_scope
from recovery import Principal,Request,project,effect_key,payload
from dataflow import FlowSpec
from projection import ProjectionSpec,ProjectionBroker,record_json
from test_multi_policy import MODEL,TUPLES

class MultiProjection(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);path=Path(d.name)/"shared.sqlite"
        self.e=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(self.e.__exit__,None,None,None)
        self.store=self.e.create(MODEL,TUPLES,namespace="fixture");auth=Authority.from_store(self.store)
        self.bs=(ProjectionBroker(path,auth),ProjectionBroker(path,auth));self.assertTrue(self.bs[0].initialize_authority())
        self.coords=tuple(PinnedCoordinator(self.store,b) for b in self.bs)
        self.src=Resource("fixture","notes","document:notes");self.dst=Resource("fixture","draft","document:draft")
        self.user=Principal("fixture","user:alice");self.ps=[];self.scopes=[];self.srvs=[];self.tokens=[];self.values=[]
        record={"label":"fictional label","status":"ready","extra":"unselected fictional item"}
        for i,field in enumerate(("label","status")):
            b=self.bs[i];t=Task(self.user,f"parallel-{i}",((self.src,"read"),(self.dst,"write")))
            p=ProjectionSpec(FlowSpec(t,self.src,self.dst),(field,));self.ps.append(p);scope=task_scope(t);self.scopes.append(scope)
            self.assertTrue(b.register_projection(p));self.assertTrue(b.seed_record(p,record));self.values.append(record_json({field:record[field]}))
            srv=make_service(b,(p.flow.workflow(),),(self.src,self.dst),coordinator=self.coords[i]);self.srvs.append(srv)
            th=Thread(target=srv.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
            self.addCleanup(srv.server.server_close);self.addCleanup(th.join,2);self.addCleanup(srv.server.shutdown)
            self.tokens.append(srv.host.open_session(scope,t))
    def send(self,i,q):
        pkt=json.dumps({"port":self.srvs[i].server.server_port,"token":self.tokens[i],"path":"/v1/propose","body":q})
        return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
    def pair(self,fn):
        with ThreadPoolExecutor(max_workers=2) as e:return list(e.map(fn,(0,1)))
    def key(self,value):return effect_key(project(Request(self.dst.reference,"write","test",value),self.dst.identity))
    def read_both(self):
        out=self.pair(lambda i:self.send(i,payload("notes","read","same-read-id")))
        self.assertEqual([r["http_status"] for r in out],[200,200])
        self.assertEqual([self.bs[i].read_result(self.scopes[i]) for i in (0,1)],self.values)
        self.assertNotEqual(*self.values)
    def pending(self):
        r=self.pair(lambda i:self.send(i,payload("draft","write","same-write-id",self.values[i])))
        self.assertEqual([x["http_status"] for x in r],[202,202]);return [x["ticket"] for x in r]
    def test_concurrent_scopes_and_field_values_independent(self):
        self.read_both()
        cross=self.pair(lambda i:self.send(i,payload("draft","write","cross-value",self.values[1-i])))
        self.assertEqual([x["http_status"] for x in cross],[403,403])
        tickets=self.pending()
        self.assertFalse(self.srvs[0].host.confirm(self.tokens[0],tickets[1],confirmed=True).applied)
        self.assertFalse(self.srvs[1].host.confirm(self.tokens[1],tickets[0],confirmed=True).applied)
        # Trusted exact grant for scope A cannot be consumed by task B.
        a={"key":self.key(self.values[0]),"delta":1};bind=Binding("fixture","user:alice",self.dst.object,"can_edit","write")
        with self.bs[0].authorization_attempt():
            self.assertTrue(self.coords[0].check(bind));self.assertTrue(self.bs[0].bind_observation(self.scopes[0],bind,"counter.add",a))
            tok=self.bs[0].issue(self.scopes[0],"counter.add",a)
        self.assertFalse(self.bs[1].execute(self.scopes[1],tok,"counter.add",a,"cross-grant").applied)
        results=self.pair(lambda i:self.srvs[i].host.confirm(self.tokens[i],tickets[i],confirmed=True))
        self.assertTrue(all(r.applied for r in results))
        for i in (0,1):
            self.assertEqual(self.bs[i].read_state(self.scopes[i],self.key(self.values[i])),1)
            self.assertIsNone(self.bs[i].read_state(self.scopes[i],self.key(self.values[1-i])))
            self.assertEqual(self.send(i,payload("draft","write","duplicate",self.values[i]))["http_status"],403)
        self.assertTrue(self.bs[0].close_task(self.scopes[0]))
        self.assertEqual(self.bs[0].task_status(self.ps[0].flow.task),"closed")
        self.assertEqual(self.bs[1].task_status(self.ps[1].flow.task),"active")
        self.assertIsNone(self.bs[0].read_result(self.scopes[0]))
        self.assertEqual(self.bs[1].read_result(self.scopes[1]),self.values[1])
    def test_one_mediated_epoch_mutation_blocks_both_pending_scopes(self):
        self.read_both();tickets=self.pending()
        self.assertEqual(self.coords[0].delete([TUPLES[2]]),"committed")
        self.assertEqual([b.epoch_status() for b in self.bs],[(2,False),(2,False)])
        results=self.pair(lambda i:self.srvs[i].host.confirm(self.tokens[i],tickets[i],confirmed=True))
        self.assertTrue(all(not r.applied for r in results))
        for i in (0,1):
            self.assertIsNone(self.bs[i].read_state(self.scopes[i],self.key(self.values[i])))
            self.assertIsNone(self.bs[i].read_result(self.scopes[i]))
if __name__=="__main__":unittest.main()
