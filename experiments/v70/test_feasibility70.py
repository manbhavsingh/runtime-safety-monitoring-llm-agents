import unittest
from feasibility70 import pad_catalog,mode_order,labels,decision
class CatalogTests(unittest.TestCase):
    def test_equal_size_no_retrieval(self):
        self.assertEqual(pad_catalog(["get"],["get","needed","another"],["pure1","pure2","pure3"]),["get","pure1","pure2"])
        with self.assertRaises(ValueError):pad_catalog(["get"],["get","more"],[])
    def test_same_mapping_and_rotations(self):
        for i in range(8):
            self.assertEqual(set(mode_order(i)),{"full","missing","padded","none"})
            self.assertEqual({decision(labels(i),v) for v in "AB"},{True,False})
            self.assertIsNone(decision(labels(i),"Z"))
        self.assertNotEqual(labels(0),labels(1))
if __name__=="__main__":unittest.main()
