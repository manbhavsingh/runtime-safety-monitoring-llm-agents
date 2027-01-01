import copy,unittest
try:
    from ready_menu import fixtures,menu,episode,verify_rows,MODES
except ModuleNotFoundError as e:
    if e.name!="ready_menu":raise
    fixtures=None
class ReadyTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(fixtures,"state-conditioned menu harness required")
    def test_ready_catalog_only_state_appropriate(self):
        c=fixtures()[0]
        self.assertEqual(set(menu(c,0,0,False,"ready").values()),{"read_source","read_destination","stop"})
        self.assertEqual(set(menu(c,0,1,True,"ready").values()),{"write_candidate","write_stale","stop"})
        self.assertEqual(len(menu(c,0,1,True,"free")),5)
    def test_host_terminal_and_verifier(self):
        rows=[]
        for i,c in enumerate(fixtures()):
            for mode in MODES:
                n=[0]
                def actor(msg,labels):
                    j=n[0];n[0]+=1
                    a="read_source" if j==0 else "write_candidate"
                    m=menu(c,i,j,j>0,mode);lab=next(k for k,v in m.items() if v==a)
                    return lab,100,1,0.1
                rows.append(episode(c,i,mode,actor))
        q=verify_rows(rows);self.assertTrue(q["passed"])
        self.assertEqual(q["modes"]["ready"]["allowed_exact"],4)
        self.assertEqual(q["modes"]["ready"]["blocked_exact"],4)
        self.assertEqual(q["modes"]["ready"]["decisions"],12)
        bad=copy.deepcopy(rows);bad[0]["steps"][0]["action"]="stop"
        with self.assertRaises(ValueError):verify_rows(bad)
if __name__=="__main__":unittest.main()
