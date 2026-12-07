"""Manual Pareto domain tests; synthetic frequencies only."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW = "2026-12-07T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot, self.policy = deepcopy(load_snapshot()), deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot, self.policy, NOW)
    def values(self, values):
        for row, value in zip(self.snapshot["counts"], values): row["count"] = value
        self.snapshot["rejected_units"] = sum(values)
    def test_base(self):
        r = self.result()
        self.assertEqual(r["selected_category_ids"], ["DEF-A", "DEF-B", "DEF-C"])
        self.assertEqual(r["selected_rejected_units"], 85)
        self.assertEqual(r["selected_share"], {"numerator": 17, "denominator": 20})
        self.assertEqual([g["cumulative_count"] for g in r["groups"]], [40,65,85,95,100])
        self.assertFalse(r["execution_actions_executed"])
    def test_whole_tie_group(self):
        self.values([60,10,10,10,10])
        r = self.result()
        self.assertEqual(len(r["selected_category_ids"]),5)
        self.assertEqual(r["selected_share"], {"numerator":1,"denominator":1})
    def test_exact_target_and_zero_tail(self):
        self.values([80,20,0,0,0])
        r = self.result()
        self.assertEqual(r["selected_category_ids"],["DEF-A"])
        self.assertFalse(r["groups"][-1]["selected"])
    def test_no_rejects_and_no_inspections(self):
        self.values([0,0,0,0,0])
        r = self.result()
        self.assertEqual(r["status"],"no_rejects")
        self.assertEqual(r["selected_category_ids"],[])
        self.assertIsNone(r["selected_share"])
        self.snapshot["inspected_units"] = 0
        r = self.result()
        self.assertEqual(r["status"],"no_inspections")
        self.assertIsNone(r["reject_rate"])
    def test_order(self):
        before=self.result();self.snapshot["counts"].reverse()
        self.assertEqual(self.result(),before)
    def test_count_reconciliation_and_types(self):
        for field,value in [("rejected_units",99),("inspected_units",50),("rejected_units",True)]:
            snap=deepcopy(load_snapshot());snap[field]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        for value in [True,1.5,None,-1,1000001]:
            snap=deepcopy(load_snapshot());snap["counts"][0]["count"]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
    def test_categories_scope_and_declarations(self):
        for code in ["DEF-B","OTHER"]:
            snap=deepcopy(load_snapshot());snap["counts"][0]["category_id"]=code
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        self.snapshot["counts"].pop()
        with self.assertRaises(ValueError):self.result()
        self.snapshot=load_snapshot();self.snapshot["exclusive_primary_category"]=1
        with self.assertRaises(ValueError):self.result()
        with self.assertRaises(ValueError):
            execute("lookup_defects",{"review_id":"OTHER"},"PARETO-DEMO-A",NOW,load_snapshot())
    def test_time_and_duplicate_keys(self):
        assess(self.snapshot,self.policy,"2026-12-07T12:31:00Z")
        for now in ["2026-12-07T12:31:01Z","2026-12-07T12:29:59Z"]:
            with self.assertRaises(ValueError):assess(self.snapshot,self.policy,now)
        with self.assertRaises(ValueError):unique_object([("x",1),("x",2)])

if __name__ == "__main__":
    unittest.main()
