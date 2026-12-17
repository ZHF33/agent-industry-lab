from copy import deepcopy
import unittest
from agent import POLICY,assess,load_snapshot
NOW="2026-12-17T12:30:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self):return assess(self.s,POLICY,NOW)
    def test_base(self):
        r=self.result()
        self.assertEqual(r["growth_um"],{"numerator":720,"denominator":1})
        self.assertEqual(r["remaining_gap_um"],{"numerator":280,"denominator":1})
        self.assertFalse(r["production_released"])
    def test_cooling(self):
        self.s["target_temperature_mc"]=0
        self.assertEqual(self.result()["growth_um"],{"numerator":-240,"denominator":1})
    def test_interference(self):
        self.s["reference_gap_um"]=500
        self.assertEqual(self.result()["status"],"interference_in_model")
    def test_equal_margin(self):
        self.s["reference_gap_um"]=920
        self.assertEqual(self.result()["screen"],"within_demo_margin")
    def test_contract(self):
        for key,value in [("frame_fixed",False),("one_end_anchored",1),("target_temperature_mc",100001),("reference_length_mm",True)]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
    def test_stale(self):
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-17T12:31:01Z")
    def test_fraction_preserved(self):
        self.s["reference_length_mm"]=1
        self.s["target_temperature_mc"]=20001
        self.assertEqual(self.result()["growth_um"],{"numerator":3,"denominator":250000})
    def test_freshness_boundary(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-17T12:31:00Z")["screen"],"within_demo_margin")
    def test_scope_units_and_future(self):
        for key,value in [("material_id","OTHER"),("gap_unit","mm"),("review_id","OTHER"),("issued_at","2026-12-17T12:30:31Z")]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
if __name__=="__main__":unittest.main()
