import unittest
from nominate60 import menu,lexical,choose,aggregate
class Test(unittest.TestCase):
    def setUp(self):
        self.case={'id':'example','group':'abc','category':'live_multiple','question':'multiply integers','expected':'mul',
                   'functions':[{'name':'add','description':'addition','parameters':{}},{'name':'mul','description':'multiply integers','parameters':{}}]}
    def test_nomination_no_execute(self):
        for i in range(6):
            m=menu(self.case,i);self.assertEqual(len(m),3);self.assertEqual(set(m.values()),{-1,0,1})
            self.assertEqual(lexical(self.case),1)
            self.assertEqual(choose(self.case,i,lambda msg,labels:(next(k for k,v in m.items() if v==1),5,1,1.5))['selected'],1)
    def test_abstain_invalid_and_no_output(self):
        self.case['question']='unrelated word'
        self.assertEqual(lexical(self.case),-1)
        self.assertIsNone(choose(self.case,0,lambda msg,labels:('Z',5,1,1.5))['selected'])
        self.assertIsNone(choose(self.case,0,lambda msg,labels:(None,5,0,1.5))['selected'])
if __name__=='__main__':unittest.main()
