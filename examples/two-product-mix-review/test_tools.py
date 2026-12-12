"""Synthetic mix contract/optimization checks; run manually, no dispatch."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW="2026-12-12T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot,self.policy=deepcopy(load_snapshot()),deepcopy(POLICY)

    def result(self):
        return assess(self.snapshot,self.policy,NOW)

    def test_base(self):
        r=self.result();s=r["selected"]
        self.assertEqual(r["status"],"mix_candidate")
        self.assertEqual((r["examined_combinations"],r["feasible_combinations"]),(36,11))
        self.assertEqual(s["quantities"],{"SKU-A":2,"SKU-B":2})
        self.assertEqual(s["contribution_points"],30)
        self.assertEqual(s["resource_usage"],{"machine_minutes":10,"material_units":10})
        self.assertEqual(s["resource_remaining"],{"machine_minutes":0,"material_units":0})
        self.assertTrue(r["optimal_within_model"]);self.assertFalse(r["execution_actions_executed"])
        for resource,used in s["resource_usage"].items():
            self.assertEqual(used+s["resource_remaining"][resource],self.snapshot["capacities"][resource])

    def test_order_and_ties(self):
        before=self.result();self.snapshot["products"].reverse()
        self.assertEqual(self.result(),before)
        for row in self.snapshot["products"]:row["contribution_per_unit"]=0
        self.assertEqual(self.result()["selected"]["quantities"],{"SKU-A":0,"SKU-B":0})
        self.snapshot["capacities"]={"machine_minutes":1,"material_units":1}
        for row in self.snapshot["products"]:
            row.update(max_qty=1,contribution_per_unit=1,usage_per_unit={"machine_minutes":1,"material_units":1})
        self.assertEqual(self.result()["selected"]["quantities"],{"SKU-A":0,"SKU-B":1})

    def test_minimum_infeasible_and_zero_capacity(self):
        for row in self.snapshot["products"]:row["min_qty"]=2
        self.snapshot["capacities"]["machine_minutes"]=9
        r=self.result()
        self.assertEqual(r["status"],"no_feasible_mix");self.assertIsNone(r["selected"])
        self.assertFalse(r["optimal_within_model"])
        self.assertEqual((r["examined_combinations"],r["feasible_combinations"]),(16,0))
        self.assertEqual(r["minimum_mix"]["resource_deficit"],{"machine_minutes":1,"material_units":0})
        self.snapshot=load_snapshot();self.snapshot["capacities"]={"machine_minutes":0,"material_units":0}
        self.assertEqual(self.result()["selected"]["quantities"],{"SKU-A":0,"SKU-B":0})

    def test_budget_and_contract(self):
        self.policy["max_combinations"]=35
        with self.assertRaisesRegex(ValueError,"budget"):self.result()
        self.policy=deepcopy(POLICY)
        for value in [True,-1,1.5,21]:
            snap=load_snapshot();snap["products"][0]["max_qty"]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        snap=load_snapshot();snap["products"][0]["min_qty"]=6
        with self.assertRaisesRegex(ValueError,"Minimum"):assess(snap,self.policy,NOW)
        snap=load_snapshot();snap["products"][1]["product_id"]="SKU-A"
        with self.assertRaisesRegex(ValueError,"Duplicate"):assess(snap,self.policy,NOW)
        for value in [True,0,1.5,1001]:
            snap=load_snapshot();snap["products"][0]["usage_per_unit"]["machine_minutes"]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        for value in [True,-1,10001]:
            snap=load_snapshot();snap["capacities"]["material_units"]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)

    def test_scope_units_time(self):
        for key,value in [("capacity_dedicated",False),("declared_complete",1),("all_inputs_ready",False),
                          ("no_setup_losses",False),("horizon_id","OTHER"),("quantity_unit","box")]:
            snap=load_snapshot();snap[key]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        snap=load_snapshot();snap["resource_units"]["machine_minutes"]="h"
        with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        with self.assertRaises(ValueError):
            execute("lookup_products",{"review_id":"OTHER"},"MIX-DEMO-A",NOW,self.snapshot)
        assess(self.snapshot,self.policy,"2026-12-12T12:31:00Z")
        for now in ["2026-12-12T12:31:01Z","2026-12-12T12:29:59Z","2026-12-12T12:30:30"]:
            with self.assertRaises(ValueError):assess(self.snapshot,self.policy,now)
        with self.assertRaises(ValueError):unique_object([("x",1),("x",2)])

if __name__=="__main__":
    unittest.main()
