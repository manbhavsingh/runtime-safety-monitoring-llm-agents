import unittest
from conformance import compatible
class CompatibilityTests(unittest.TestCase):
    def test_official_algorithm(self):
        self.assertTrue(compatible(None,2020))
        self.assertTrue(compatible("7",2020))
        self.assertFalse(compatible("<=2019",2020))
        self.assertTrue(compatible("6,<=2019",2019))
        self.assertFalse(compatible("6,<=2019",2020))
        self.assertTrue(compatible("=3,7,<=2020",2020))
        self.assertFalse(compatible("=3,7,<=2020",6))
        self.assertTrue(compatible("<=3,7",2020))
        self.assertFalse(compatible("9999",2020))
        with self.assertRaises(ValueError):compatible("banana",2020)
if __name__=="__main__":unittest.main()
