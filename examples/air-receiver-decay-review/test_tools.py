"""Synthetic model checks, run manually; no equipment action."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, load_snapshot

NOW="2026-12-14T12:30:30Z"
class Tests(unittest.TestCase):
    def setUp(self):
        self.s=deepcopy(load_snapshot());self.p=deepcopy(POLICY)
    def result(self):return assess(self.s,self.p,NOW)
    def test_base(self):
        r=self.result()
        self.assertEqual(r["flow_reference_l_min"],{"numerator":100,"denominator":1})
        self.assertEqual(r["reference_loss_l"],{"numerator":1000,"denominator":1})
        self.assertEqual(r["flow_display"],"100.000")
        self.assertEqual(r["screen"],"exceeds_demo_limit")
        self.assertFalse(r["leak_verified"])
    def test_cooling_only(self):
        self.s["observations"][0]["temperature_mk"]=320000
        self.s["observations"][1]["gauge_pressure_pa"]=650000
        r=self.result()
        self.assertEqual(r["reference_loss_l"]["numerator"],0)
        self.assertEqual(r["flow_display"],"0.000")
    def test_inventory_increase(self):
        self.s["observations"][1]["gauge_pressure_pa"]=800000
        r=self.result()
        self.assertEqual(r["status"],"inventory_increased")
        self.assertIsNone(r["flow_reference_l_min"]);self.assertIsNone(r["screen"])
    def test_reverse_input_and_limit(self):
        before=self.result();self.s["observations"].reverse()
        self.assertEqual(self.result(),before)
        self.p["flow_limit_reference_l_min"]=100
        self.assertEqual(self.result()["screen"],"within_demo_limit")
    def test_contract(self):
        for field,value in [("isolated",False),("volume_fixed",1),("temperature_unit","C"),("receiver_id","OTHER")]:
            s=deepcopy(self.s);s[field]=value
            with self.assertRaises(ValueError):assess(s,self.p,NOW)
        for value in [True,0,199999,400001]:
            s=deepcopy(self.s);s["observations"][0]["temperature_mk"]=value
            with self.assertRaises(ValueError):assess(s,self.p,NOW)
        self.s["observations"][0]["observed_at"]="2026-12-14T12:30:00Z"
        with self.assertRaises(ValueError):self.result()
    def test_stale(self):
        with self.assertRaises(ValueError):assess(self.s,self.p,"2026-12-14T12:31:01Z")
if __name__=="__main__":unittest.main()
