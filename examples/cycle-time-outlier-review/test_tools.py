"""Manual statistical-contract tests; no model or process actions."""
from copy import deepcopy
from fractions import Fraction
import unittest
from agent import POLICY, assess, execute, load_snapshot, median_fraction, unique_object

NOW="2026-12-03T12:30:30Z"
class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot=deepcopy(load_snapshot())
        self.policy=deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot,self.policy,NOW)
    def replace_values(self,values):
        self.snapshot["cycles"]=[{"cycle_id":f"C{i}","duration_ms":v} for i,v in enumerate(values)]
    def test_base(self):
        r=self.result()
        self.assertEqual(r["median_ms"],{"numerator":1010,"denominator":1})
        self.assertEqual(r["mad_ms"],{"numerator":20,"denominator":1})
        self.assertEqual(r["flagged_cycle_ids"],["C08","C09"])
        self.assertFalse(r["data_actions_executed"])
    def test_even_exact_fraction(self):
        self.assertEqual(median_fraction([1,2]),Fraction(3,2))
        self.replace_values([1000,1001,1002,1003,1004,1005])
        r=self.result()
        self.assertEqual(r["median_ms"],{"numerator":2005,"denominator":2})
        self.assertEqual(r["mad_ms"],{"numerator":3,"denominator":2})
    def test_strict_threshold(self):
        self.replace_values([100,110,120,130,140])
        self.policy["mad_multiple"]=2
        self.assertEqual(self.result()["flagged_cycle_ids"],[])
        self.replace_values([100,110,120,130,150])
        self.assertEqual(self.result()["flagged_cycle_ids"],["C4"])
    def test_zero_mad_not_healthy(self):
        self.replace_values([1000,1000,1000,1000,2000])
        r=self.result()
        self.assertEqual(r["status"],"zero_mad_requires_review")
        self.assertIsNone(r["flagged_cycle_ids"])
        self.assertTrue(all(row["review_candidate"] is None for row in r["trace"]))
    def test_input_order_does_not_change_center(self):
        self.snapshot["cycles"].reverse()
        r=self.result()
        self.assertEqual(r["median_ms"]["numerator"],1010)
        self.assertEqual(set(r["flagged_cycle_ids"]),{"C08","C09"})
    def test_types_and_duplicate_identity(self):
        for value in [True,1000.0,None,0,600001]:
            snap=deepcopy(load_snapshot()); snap["cycles"][0]["duration_ms"]=value
            with self.assertRaises(ValueError): assess(snap,self.policy,NOW)
        self.snapshot["cycles"][1]["cycle_id"]="C01"
        with self.assertRaises(ValueError): self.result()
    def test_count_and_scope(self):
        self.replace_values([1000]*4)
        with self.assertRaises(ValueError): self.result()
        self.replace_values([1000]*32)
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot(); self.snapshot["product_id"]="OTHER"
        with self.assertRaises(ValueError): self.result()
        with self.assertRaises(ValueError):
            execute("lookup_cycles",{"run_id":"OTHER"},"RUN-DEMO-A",NOW,self.snapshot)
    def test_time_declaration_and_units(self):
        assess(self.snapshot,self.policy,"2026-12-03T12:31:00Z")
        with self.assertRaises(ValueError): assess(self.snapshot,self.policy,"2026-12-03T12:31:01Z")
        self.snapshot["window_through"]="2026-12-03T12:30:01Z"
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot(); self.snapshot["declared_complete"]=1
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot(); self.policy["duration_unit"]="s"
        with self.assertRaises(ValueError): self.result()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError): unique_object([("x",1),("x",2)])
if __name__=="__main__":
    unittest.main()
