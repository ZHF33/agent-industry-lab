"""Manual exact scheduling-model checks; no actual dispatch."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW="2026-12-04T12:30:30Z"
class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot=deepcopy(load_snapshot()); self.policy=deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot,self.policy,NOW)
    def values(self,values):
        self.snapshot["jobs"]=[{"job_id":f"J{i:02d}","duration_s":v} for i,v in enumerate(values)]
    def test_base(self):
        r=self.result()
        self.assertEqual([m["load_s"] for m in r["assignments"]],[15,15])
        self.assertEqual([j["job_id"] for j in r["assignments"][0]["schedule"]],["JOB-A","JOB-B"])
        self.assertEqual((r["makespan_s"],r["lower_bound_s"],r["enumerated_partitions"]),(15,15,16))
        self.assertTrue(r["optimal_within_model"]); self.assertFalse(r["execution_actions_executed"])
        assigned=[j["job_id"] for m in r["assignments"] for j in m["schedule"]]
        self.assertEqual(len(assigned),len(set(assigned)))
    def test_loose_lower_bound(self):
        self.values([2,2,2]); r=self.result()
        self.assertEqual((r["makespan_s"],r["lower_bound_s"],r["gap_to_lower_bound_s"]),(4,3,1))
        self.assertTrue(r["optimal_within_model"])
    def test_stable_tie(self):
        self.values([1,1,1,1])
        self.assertEqual([j["job_id"] for j in self.result()["assignments"][0]["schedule"]],["J00","J01"])
    def test_input_order(self):
        before=self.result()
        self.snapshot["jobs"].reverse(); self.snapshot["machines"].reverse()
        self.assertEqual(self.result(),before)
    def test_budget_before_search(self):
        self.policy["max_partitions"]=15
        with self.assertRaisesRegex(ValueError,"budget"): self.result()
    def test_bounds_and_types(self):
        for value in [True,1.5,None,0,3601]:
            snap=deepcopy(load_snapshot()); snap["jobs"][0]["duration_s"]=value
            with self.assertRaises(ValueError): assess(snap,self.policy,NOW)
        self.values([1]*13)
        with self.assertRaises(ValueError): self.result()
    def test_machine_and_model(self):
        self.snapshot["machines"][1]["available"]=False
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot(); self.snapshot["identical_machines"]=1
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot(); self.policy["duration_unit"]="min"
        with self.assertRaises(ValueError): self.result()
    def test_duplicate_scope_and_age(self):
        self.snapshot["jobs"][1]["job_id"]="JOB-A"
        with self.assertRaises(ValueError): self.result()
        self.snapshot=load_snapshot()
        assess(self.snapshot,self.policy,"2026-12-04T12:31:00Z")
        with self.assertRaises(ValueError): assess(self.snapshot,self.policy,"2026-12-04T12:31:01Z")
        with self.assertRaises(ValueError):
            execute("lookup_jobs",{"plan_id":"OTHER"},"PLAN-DEMO-A",NOW,self.snapshot)
        with self.assertRaises(ValueError): unique_object([("x",1),("x",2)])
if __name__=="__main__":
    unittest.main()
