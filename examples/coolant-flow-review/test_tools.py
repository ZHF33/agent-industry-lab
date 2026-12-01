"""Manual pure-tool tests; no model calls or equipment."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW="2026-12-01T12:04:30Z"
class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot=deepcopy(load_snapshot())
        self.policy=deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot,self.policy,NOW)
    def test_irregular_durations(self):
        r=self.result()
        self.assertEqual(r["estimated_total"],{"numerator":3000,"denominator":1,"unit":"mL"})
        self.assertEqual([row["seconds"] for row in r["segments"]],[60,60,120])
        self.assertEqual([row["estimated_volume"]["numerator"] for row in r["segments"]],[900,900,1200])
        self.assertEqual((r["covered_seconds"],r["unknown_seconds"]),(240,0))
        self.assertFalse(r["equipment_actions_executed"])
    def test_gap_withholds_total(self):
        self.snapshot["readings"].pop(2)
        r=self.result()
        self.assertEqual(r["status"],"partial_estimate")
        self.assertIsNone(r["estimated_total"])
        self.assertEqual(r["covered_segment_estimate"]["numerator"],900)
        self.assertEqual((r["covered_seconds"],r["unknown_seconds"]),(60,180))
    def test_all_gaps(self):
        self.snapshot["readings"]=[self.snapshot["readings"][0],self.snapshot["readings"][-1]]
        r=self.result()
        self.assertEqual(r["covered_seconds"],0)
        self.assertEqual(r["covered_segment_estimate"]["numerator"],0)
        self.assertIsNone(r["estimated_total"])
    def test_zero_valid_missing_invalid(self):
        for row in self.snapshot["readings"]: row["flow_ml_min"]=0
        self.assertEqual(self.result()["estimated_total"]["numerator"],0)
        self.snapshot["readings"][0]["flow_ml_min"]=None
        with self.assertRaises(ValueError): self.result()
    def test_time_order_and_duplicate(self):
        self.snapshot["readings"][1]["at"]=self.snapshot["readings"][0]["at"]
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot(); self.snapshot["readings"].reverse()
        with self.assertRaises(ValueError): self.result()
    def test_missing_boundary(self):
        self.snapshot["readings"].pop(0)
        with self.assertRaises(ValueError): self.result()
    def test_bad_types_and_unit(self):
        for value in [True,600.0,-1,6001]:
            snap=deepcopy(load_snapshot()); snap["readings"][1]["flow_ml_min"]=value
            with self.assertRaises(ValueError): assess(snap,self.policy,NOW)
        self.policy["flow_unit"]="L/min"
        with self.assertRaises(ValueError): self.result()
    def test_fractional_time_and_snapshot_before_sample(self):
        self.snapshot["readings"][1]["at"]="2026-12-01T12:01:00.5Z"
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot(); self.snapshot["issued_at"]="2026-12-01T12:03:59Z"
        with self.assertRaises(ValueError): self.result()
    def test_age_and_scope(self):
        assess(self.snapshot,self.policy,"2026-12-01T12:05:00Z")
        with self.assertRaises(ValueError): assess(self.snapshot,self.policy,"2026-12-01T12:05:01Z")
        with self.assertRaises(ValueError): assess(self.snapshot,self.policy,"2026-12-01T12:03:59Z")
        with self.assertRaises(ValueError):
            execute("lookup_flow",{"line_id":"OTHER"},"COOLANT-DEMO-A",NOW,self.snapshot)
    def test_budget_and_declarations(self):
        self.snapshot["readings"]*=9
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot(); self.snapshot["declared_complete"]=1
        with self.assertRaises(ValueError): self.result()
        with self.assertRaises(ValueError): unique_object([("x",1),("x",2)])
if __name__=="__main__":
    unittest.main()
