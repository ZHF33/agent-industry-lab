"""Synthetic finite-scenario checks; execute manually, no purchasing action."""
from copy import deepcopy
from fractions import Fraction
import unittest
from unittest.mock import patch
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW = "2026-12-11T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot, self.policy = deepcopy(load_snapshot()), deepcopy(POLICY)

    def result(self):
        return assess(self.snapshot, self.policy, NOW)

    def test_base_and_all_candidates(self):
        r = self.result(); selected = r["selected"]
        self.assertEqual(r["candidate_count"], 4)
        self.assertEqual([x["order_qty"] for x in r["candidates"]], [0,5,10,15])
        self.assertEqual([x["cost_display"] for x in r["candidates"]], ["30.000","18.750","25.000","40.000"])
        self.assertEqual(selected["order_qty"], 5)
        self.assertEqual(selected["expected_cost_points"], {"numerator":75,"denominator":4})
        self.assertEqual(selected["expected_shortage_qty"], {"numerator":5,"denominator":4})
        self.assertEqual(selected["expected_leftover_qty"], {"numerator":5,"denominator":4})
        self.assertEqual((selected["stockout_probability_bp"],selected["worst_shortage_qty"]), (2500,5))
        self.assertFalse(r["service_level_guaranteed"])
        self.assertFalse(r["forecast_validated"]); self.assertFalse(r["execution_actions_executed"])
        for row in selected["scenario_details"]:
            self.assertEqual(row["leftover_qty"]-row["shortage_qty"],10-row["demand_qty"])
            self.assertEqual(row["cost_points"],10+row["leftover_qty"]+6*row["shortage_qty"])

    def test_order_ties_display_and_zero_order(self):
        before = self.result(); self.snapshot["scenarios"].reverse()
        self.assertEqual(self.result(),before)
        with patch("agent.display",return_value="0.000"):
            self.assertEqual(self.result()["selected"]["order_qty"],5)
        for field in ["purchase_cost_per_unit","leftover_cost_per_unit","shortage_cost_per_unit"]:
            self.policy[field]=0
        self.assertEqual(self.result()["selected"]["order_qty"],0)
        self.policy=deepcopy(POLICY); self.policy["max_order_qty"]=0
        r=self.result()
        self.assertEqual(r["candidate_count"],1)
        self.assertEqual(r["selected"]["stockout_probability_bp"],7500)

    def test_distribution_and_quantity_contract(self):
        for value in [True,1.5,"2500",0,10001]:
            snap=load_snapshot();snap["scenarios"][0]["probability_bp"]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        self.snapshot["scenarios"][0]["probability_bp"]=2499
        with self.assertRaisesRegex(ValueError,"10000"):self.result()
        self.snapshot=load_snapshot();self.snapshot["scenarios"][1]["scenario_id"]="D-LOW"
        with self.assertRaisesRegex(ValueError,"Duplicate"):self.result()
        for value in [True,-1,1.5,10**6+1]:
            snap=load_snapshot();snap["stock_on_hand"]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        self.snapshot=load_snapshot();self.snapshot["scenarios"]=[]
        with self.assertRaises(ValueError):self.result()

    def test_budget_before_enumeration(self):
        self.policy["max_order_qty"]=105
        with self.assertRaisesRegex(ValueError,"budget"):self.result()
        self.policy["max_order_qty"]=14
        with self.assertRaisesRegex(ValueError,"whole pack"):self.result()
        self.policy["max_order_qty"]=15;self.policy["max_candidates"]=3
        with self.assertRaisesRegex(ValueError,"budget"):self.result()

    def test_declarations_scope_time(self):
        for field,value in [("part_id","OTHER"),("horizon_id","OTHER"),("quantity_unit","box"),
                            ("arrival_before_horizon",False),("distribution_complete",1),
                            ("declared_stock_usable",False),("mutually_exclusive",False),
                            ("no_other_receipts",False)]:
            snap=load_snapshot();snap[field]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        with self.assertRaises(ValueError):
            execute("lookup_scenarios",{"review_id":"OTHER"},"ORDER-DEMO-A",NOW,self.snapshot)
        assess(self.snapshot,self.policy,"2026-12-11T12:31:00Z")
        for now in ["2026-12-11T12:31:01Z","2026-12-11T12:29:59Z","2026-12-11T12:30:30"]:
            with self.assertRaises(ValueError):assess(self.snapshot,self.policy,now)
        with self.assertRaises(ValueError):unique_object([("x",1),("x",2)])

if __name__ == "__main__":
    unittest.main()
