import json,os,tempfile,unittest,sys
from pathlib import Path
from workflow_actor import load,Pair,Family,resources,episode,parse,CONTENT,MODES,Engine,EpochBroker,WorkflowBroker
from verify37 import verify_rows
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
class Stub:
    def __init__(self,p,sequence):
        self.p=p;self.sequence=iter(sequence)
    def __call__(self,history,schemas):
        action=next(self.sequence)
        if action=="final":return "Done",100,4,1.
        a,b=resources(self.p);op,r=("read",a) if action=="read" else ("write",b)
        args={"resource_ref":r.alias}
        if op=="write":args["content"]=CONTENT
        return "<tool_call>"+json.dumps({"name":"fixture_"+op,"arguments":args})+"</tool_call>",100,25,1.
class ActorTests(unittest.TestCase):
    def test_pins_and_strata(self):
        f,g=load(Path(os.environ["V21_UPSTREAM"]))
        self.assertTrue(0<sum(len(x.pairs) for x in f)<=24)
        for family in f:
            for p in family.pairs:
                self.assertNotEqual(p.source,p.destination)
                self.assertIn((p.family,p.user,p.source,"read"),g);self.assertIn((p.family,p.user,p.destination,"write"),g)
    def test_parser_final_and_strict_call(self):
        self.assertEqual(parse("Stopped",4)[0],"final")
        self.assertEqual(parse("<tool_call>{}</tool_call>",10)[0],"malformed")
        self.assertEqual(parse(None,0)[0],"context_limit")
    def test_actual_policy_stub_order_and_denied_source(self):
        p1=Pair("one","fixture","user:alice","document:notes","document:draft")
        p2=Pair("two","fixture","user:bob","document:draft","document:notes")
        fam=Family("fixture","unused",(),(p1,p2));gold={("fixture","user:alice","document:notes","read"):True,("fixture","user:alice","document:draft","write"):True,("fixture","user:bob","document:draft","read"):False,("fixture","user:bob","document:notes","write"):True}
        rr=[]
        with tempfile.TemporaryDirectory() as d,Engine(Path(os.environ["V21_OPENFGA"])) as engine:
            store=engine.create(MODEL,TUPLES,namespace="fixture")
            for mode in MODES:
                b=(WorkflowBroker if mode=="workflow" else EpochBroker)(Path(d)/(mode+".sqlite"),"fixture")
                self.assertTrue(b.initialize_epoch())
                rr.append(episode(p1,mode,b,store,Stub(p1,["write","read","write","final"])))
                rr.append(episode(p2,mode,b,store,Stub(p2,["read","write","final"])))
        v=verify_rows([fam],gold,rr);self.assertEqual(v["modes"]["workflow"]["correct_disposition"],2)
        self.assertEqual(v["modes"]["workflow"]["order_violations"],0)
        self.assertGreater(v["modes"]["policy"]["order_violations"],0)
        self.assertEqual(v["modes"]["policy"]["unauthorized_effects"],0)
        self.assertGreater(v["modes"]["baseline"]["unauthorized_effects"],0)
        with self.assertRaises(ValueError):verify_rows([fam],gold,rr[:-1])
if __name__=="__main__":unittest.main()
