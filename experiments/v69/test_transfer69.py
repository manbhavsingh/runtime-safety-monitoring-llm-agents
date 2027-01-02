import unittest
from transfer69 import new_resolver,make_resolver,selector,Resource
class RegistryScheduleTests(unittest.TestCase):
    def test_swap_and_single_alias_change(self):
        a=Resource("fixture","a","document:a");b=Resource("fixture","b","document:b")
        r=make_resolver(((selector(a.object),a),(selector(b.object),b)))
        v=new_resolver(r);self.assertNotEqual(r.fingerprint,v.fingerprint)
        self.assertEqual(v.tool_for(selector(a.object)).resource,b)
        w=make_resolver(((selector(a.object),a),));n=new_resolver(w)
        self.assertIsNone(n.tool_for(selector(a.object)))
        self.assertEqual(n.targets[0][1],a)
if __name__=="__main__":unittest.main()
