from copy import deepcopy
import unittest
from agent import POLICY,assess,load_snapshot,unique_object
NOW="2026-12-25T12:00:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self,policy=POLICY):return assess(self.s,policy,NOW)
    def test_base(self):
        r=self.result();peak=r["earliest_peak_window"]
        self.assertEqual((peak["start_s"],peak["end_s"],peak["energy_j"]),(600,1500,3600000))
        self.assertEqual(peak["average_w"],{"numerator":4000,"denominator":1})
        self.assertEqual(sum(x["overlap_s"] for x in r["peak_contributions"]),900)
        self.assertEqual(sum(x["energy_j"] for x in r["peak_contributions"]),3600000)
        self.assertEqual(r["screen"],"above_demo_limit")
        self.assertFalse(r["billing_demand_verified"])
    def test_shifted_boundary_needed(self):
        self.s["segments"][-1]["watts"]=0
        peak=self.result()["earliest_peak_window"]
        self.assertEqual(peak["start_s"],300)
        self.assertEqual(peak["average_w"],{"numerator":11000,"denominator":3})
    def test_flat_earliest(self):
        for segment in self.s["segments"]:segment["watts"]=1000
        r=self.result()
        self.assertEqual(r["earliest_peak_window"]["start_s"],0)
        self.assertFalse(r["complete_tie_enumeration_guaranteed"])
    def test_full_and_unit_window(self):
        peak=self.result({**POLICY,"window_seconds":1800})["earliest_peak_window"]
        self.assertEqual(peak["average_w"],{"numerator":8000,"denominator":3})
        peak=self.result({**POLICY,"window_seconds":1})["earliest_peak_window"]
        self.assertEqual((peak["start_s"],peak["average_w"]["numerator"]),(600,5000))
    def test_limit_equality(self):
        self.assertEqual(self.result({**POLICY,"demo_limit_w":4000})["screen"],"within_demo_limit")
    def test_coverage(self):
        for value in (599,601):
            s=deepcopy(self.s);s["segments"][1]["start_s"]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
        self.s["segments"][-1]["end_s"]=1700
        with self.assertRaises(ValueError):self.result()
    def test_contract(self):
        for key,value in [("piecewise_constant_watts",1),("power_unit","kW"),("asset_id","OTHER")]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
        self.s["segments"][0]["watts"]=True
        with self.assertRaises(ValueError):self.result()
        self.s=deepcopy(load_snapshot())
        with self.assertRaises(ValueError):self.result({**POLICY,"window_seconds":1801})
    def test_freshness_future(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-25T12:01:00Z")["earliest_peak_window"]["start_s"],600)
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-25T12:01:00.000001Z")
        self.s["issued_at"]="2026-12-25T12:00:31Z"
        with self.assertRaises(ValueError):self.result()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):unique_object([("watts",1),("watts",2)])
if __name__=="__main__":unittest.main()
