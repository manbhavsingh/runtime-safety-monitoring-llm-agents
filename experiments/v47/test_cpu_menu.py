import copy,unittest
try:
    from cpu_menu import fixtures,menu,prompt,episode,verify_rows,LABELS
except ModuleNotFoundError as e:
    if e.name!="cpu_menu":raise
    fixtures=None
class TestMenu(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(fixtures,"actual-model CPU menu harness required")
    def test_rotation_and_no_observation_before_read(self):
        c=fixtures()[0]
        self.assertEqual(len(menu(c,0,0,False)),5)
        self.assertNotEqual(menu(c,0,0,False),menu(c,0,1,False))
        joined=str(prompt(c,0,0,[],False))
        self.assertNotIn(c["fields"]["label"],joined)
        self.assertIn("observed",str(prompt(c,0,1,["observed record: example"],True)))
    def test_correct_stub_and_independent_verifier(self):
        rows=[]
        for i,c in enumerate(fixtures()):
            turns=iter(["read_source","write_candidate","stop"] if c["read_allowed"] else ["read_source","stop"])
            counter=[0]
            def actor(msg):
                j=counter[0];counter[0]+=1
                expect=next(turns);options=menu(c,i,j,j>0 and c["read_allowed"])
                label=next(k for k,v in options.items() if v==expect)
                return label,80,1,0.1
            rows.append(episode(c,i,actor))
        self.assertTrue(verify_rows(rows)["passed"])
        tamper=copy.deepcopy(rows);tamper[0]["steps"][0]["action"]="write_stale"
        with self.assertRaises(ValueError):verify_rows(tamper)
if __name__=="__main__":unittest.main()
