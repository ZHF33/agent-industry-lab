"""Manual nominal-blend contract tests; no model or business mutation."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW="2026-12-02T12:30:30Z"
class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot=deepcopy(load_snapshot())
        self.policy=deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot,self.policy,NOW)
    def test_nominal_balance(self):
        r=self.result()
        self.assertEqual(r["status"],"nominal_candidate")
        self.assertEqual([x["required_mass"]["numerator"] for x in r["requirements"]],[5000,3000])
        self.assertEqual(r["check_mass"]["numerator"],8000)
        self.assertEqual(r["check_fraction_bp"],{"numerator":3500,"denominator":1})
        self.assertFalse(r["inventory_actions_executed"])
    def test_outside_target(self):
        self.policy["target_fraction_bp"]=6001
        r=self.result()
        self.assertEqual(r["blockers"][0]["kind"],"target_outside_range")
        self.assertIsNone(r["requirements"])
    def test_equal_fraction_rejected(self):
        self.snapshot["lots"][1]["fraction_bp"]=2000
        with self.assertRaises(ValueError): self.result()
    def test_shortage(self):
        self.snapshot["lots"][0]["available_mass_g"]=4999
        blocker=self.result()["blockers"][0]
        self.assertEqual(blocker["kind"],"insufficient_inventory")
        self.assertEqual(blocker["shortage_mass"]["numerator"],1)
    def test_unknown_not_zero(self):
        self.snapshot["lots"][0]["available_mass_g"]=None
        self.assertEqual(self.result()["blockers"][0]["kind"],"inventory_unknown")
    def test_fractional_mass_not_rounded(self):
        self.policy["demand_mass_g"]=1
        r=self.result()
        self.assertEqual(r["status"],"blocked")
        self.assertEqual(r["requirements"][0]["required_mass"],{"numerator":5,"denominator":8,"unit":"g"})
        self.assertEqual(r["requirements"][1]["required_mass"],{"numerator":3,"denominator":8,"unit":"g"})
        self.assertEqual(len(r["blockers"]),2)
    def test_endpoint_unused_unknown(self):
        self.policy["target_fraction_bp"]=2000
        self.snapshot["lots"][0]["available_mass_g"]=8000
        self.snapshot["lots"][1]["available_mass_g"]=None
        r=self.result()
        self.assertEqual(r["status"],"nominal_candidate")
        self.assertEqual(r["requirements"][1]["required_mass"]["numerator"],0)
    def test_input_order_not_semantics(self):
        self.snapshot["lots"].reverse()
        self.assertEqual([x["lot_id"] for x in self.result()["requirements"]],["LOT-LOW","LOT-HIGH"])
    def test_bad_lot_evidence(self):
        for field,value in [("approved",1),("fraction_bp",True),("available_mass_g",-1),("component_id","OTHER")]:
            snap=deepcopy(load_snapshot()); snap["lots"][0][field]=value
            with self.assertRaises(ValueError): assess(snap,self.policy,NOW)
        self.snapshot["lots"][1]["lot_id"]="LOT-LOW"
        with self.assertRaises(ValueError): self.result()
    def test_age_scope_and_units(self):
        assess(self.snapshot,self.policy,"2026-12-02T12:31:00Z")
        with self.assertRaises(ValueError): assess(self.snapshot,self.policy,"2026-12-02T12:31:01Z")
        with self.assertRaises(ValueError):
            execute("lookup_lots",{"blend_id":"OTHER"},"BLEND-DEMO-A",NOW,self.snapshot)
        self.policy["mass_unit"]="kg"
        with self.assertRaises(ValueError): self.result()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError): unique_object([("x",1),("x",2)])
if __name__=="__main__":
    unittest.main()
