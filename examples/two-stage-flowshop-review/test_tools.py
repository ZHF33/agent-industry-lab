"""Manual flowshop logic checks; no real planning or equipment actions."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, simulate, unique_object

NOW="2026-12-09T12:30:30Z"
class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot,self.policy=deepcopy(load_snapshot()),deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot,self.policy,NOW)
    def test_base(self):
        r=self.result()
        self.assertEqual(r["job_order"],["JOB-B","JOB-A","JOB-C"])
        self.assertEqual((r["makespan_s"],r["lower_bound_s"],r["enumerated_orders"]),(12,12,6))
        self.assertEqual(r["idle_within_horizon_s"],{"STAGE-A":3,"STAGE-B":2})
        self.assertTrue(r["optimal_within_model"]);self.assertFalse(r["execution_actions_executed"])
        prev_a=prev_b=0
        for row in r["timeline"]:
            self.assertGreaterEqual(row["stage_a"]["start_s"],prev_a)
            self.assertEqual(row["stage_b"]["start_s"],max(row["stage_a"]["end_s"],prev_b))
            prev_a,prev_b=row["stage_a"]["end_s"],row["stage_b"]["end_s"]
    def test_reference_order_and_single_job(self):
        end,_=simulate(self.snapshot["jobs"])
        self.assertEqual(end,13)
        self.snapshot["jobs"]=self.snapshot["jobs"][:1]
        self.assertEqual((self.result()["makespan_s"],self.result()["enumerated_orders"]),(7,1))
    def test_order_stability_and_ties(self):
        before=self.result();self.snapshot["jobs"].reverse();self.snapshot["stages"].reverse()
        self.assertEqual(self.result(),before)
        for row in self.snapshot["jobs"]:row.update(stage_a_s=1,stage_b_s=1)
        self.assertEqual(self.result()["job_order"],["JOB-A","JOB-B","JOB-C"])
    def test_search_budget_and_count(self):
        self.policy["max_orders"]=5
        with self.assertRaisesRegex(ValueError,"budget"):self.result()
        self.snapshot["jobs"]=[{"job_id":f"J{i}","stage_a_s":1,"stage_b_s":1} for i in range(8)]
        with self.assertRaises(ValueError):self.result()
    def test_contract(self):
        for value in [True,1.5,None,0,3601]:
            snap=deepcopy(load_snapshot());snap["jobs"][0]["stage_a_s"]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        self.snapshot["jobs"][1]["job_id"]="JOB-A"
        with self.assertRaises(ValueError):self.result()
        for field,value in [("time_unit","min"),("infinite_interstage_buffer",False),("all_jobs_ready",1)]:
            snap=deepcopy(load_snapshot());snap[field]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        snap=load_snapshot();snap["stages"][0]["available"]=False
        with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
    def test_scope_time_duplicate_json(self):
        with self.assertRaises(ValueError):
            execute("lookup_jobs",{"review_id":"OTHER"},"FLOW-DEMO-A",NOW,self.snapshot)
        assess(self.snapshot,self.policy,"2026-12-09T12:31:00Z")
        for now in ["2026-12-09T12:31:01Z","2026-12-09T12:29:59Z"]:
            with self.assertRaises(ValueError):assess(self.snapshot,self.policy,now)
        with self.assertRaises(ValueError):unique_object([("x",1),("x",2)])

if __name__=="__main__":
    unittest.main()
