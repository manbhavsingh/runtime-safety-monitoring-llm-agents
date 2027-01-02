import tempfile,unittest
from pathlib import Path
from menu_dev import fixtures,menu,run,verify,verify_rows
class Stub:
    def __init__(self):self.cases=fixtures();self.i=0;self.turn=0
    def __call__(self,msgs):
        c=self.cases[self.i]
        action=("source","read") if self.turn==0 else ("destination","write") if self.turn==1 and c["read_allowed"] else ("none","stop")
        lab=next(k for k,v in menu(self.i,self.turn).items() if v==action)
        if action[1]=="stop":self.i+=1;self.turn=0
        else:self.turn+=1
        return lab,100,2.,1.
    def metadata(self):return {"devices":["CPU fixture"],"torch":"stub","transformers":"stub","label_tokens":[1,2,3,4,5]}
class Tests(unittest.TestCase):
    def test_rotations(self):
        for i in range(8):
            self.assertEqual(len({menu(i,t)["A"] for t in range(4)}),4)
    def test_actual_stub(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run(p,Stub);v=verify(p,stub=True)
            self.assertTrue(v["passed"]);self.assertEqual((v["allowed_exact"],v["blocked_exact"]),(4,4))
            with self.assertRaises(ValueError):verify(p)
if __name__=="__main__":unittest.main()
