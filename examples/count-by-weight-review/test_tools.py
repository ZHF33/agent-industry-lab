from copy import deepcopy
import unittest
from agent import POLICY, assess, load_snapshot, unique_object
NOW="2026-12-21T12:00:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self,policy=POLICY):return assess(self.s,policy,NOW)
    def test_base(self):
        r=self.result()
        self.assertEqual(r["raw_net_mass_mg"],{"minimum":98900,"maximum":101100})
        self.assertEqual(r["count_bounds"],{"minimum":98,"maximum":102})
        self.assertEqual(r["candidate_count"],5)
        self.assertIsNone(r["selected_count"])
        self.assertFalse(r["inventory_updated"])
    def test_tight_unique(self):
        self.s["gross_error_mg"]=100
        r=self.result({**POLICY,"piece_min_mg":999,"piece_max_mg":1001})
        self.assertEqual(r["selected_count"],100)
    def test_no_integer(self):
        self.s.update(gross_mg=1000,gross_error_mg=0,tare_mg=0,tare_error_mg=0)
        r=self.result({**POLICY,"piece_min_mg":300,"piece_max_mg":300})
        self.assertEqual(r["status"],"no_feasible_count")
        self.assertEqual(r["integer_constraints"],{"lower":4,"upper":3})
        self.assertIsNone(r["selected_count"])
    def test_negative_net(self):
        self.s.update(gross_mg=1000,gross_error_mg=0,tare_mg=2000,tare_error_mg=0)
        self.assertEqual(self.result()["status"],"negative_net_range")
    def test_zero_and_partial_negative(self):
        self.s.update(gross_mg=0,gross_error_mg=0,tare_mg=0,tare_error_mg=0)
        self.assertEqual(self.result()["selected_count"],0)
        self.s.update(gross_mg=100,gross_error_mg=100,tare_mg=100,tare_error_mg=100)
        r=self.result()
        self.assertEqual(r["effective_net_mass_mg"],{"minimum":0,"maximum":200})
        self.assertEqual(r["selected_count"],0)
    def test_exact_boundary(self):
        self.s.update(gross_mg=100000,gross_error_mg=0,tare_mg=0,tare_error_mg=0)
        self.assertEqual(self.result({**POLICY,"piece_min_mg":1000,"piece_max_mg":1000})["selected_count"],100)
    def test_bad_contract(self):
        for key,value in [("gross_mg",True),("gross_error_mg",102001),("single_sku",1),("sku","OTHER"),("mass_unit","g"),("bound_model","gaussian")]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
    def test_freshness_and_future(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-21T12:01:00Z")["candidate_count"],5)
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-21T12:01:00.000001Z")
        self.s["issued_at"]="2026-12-21T12:00:31Z"
        with self.assertRaises(ValueError):self.result()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):unique_object([("gross_mg",1),("gross_mg",2)])
if __name__=="__main__":unittest.main()
