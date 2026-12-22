from copy import deepcopy
from itertools import permutations
import unittest
from agent import POLICY, assess, load_snapshot, unique_object
NOW="2026-12-22T12:00:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self):return assess(self.s,POLICY,NOW)
    def test_base(self):
        r=self.result()
        self.assertEqual([x["job_id"] for x in r["timeline"]],["JOB-B","JOB-A","JOB-C"])
        self.assertEqual([x["completion_offset_s"] for x in r["timeline"]],[4,11,17])
        self.assertEqual([x["lateness_s"] for x in r["timeline"]],[-1,1,5])
        self.assertEqual(r["max_lateness_s"],5)
        self.assertFalse(r["all_due_met"])
        self.assertFalse(r["jobs_dispatched"])
    def test_three_job_reference(self):
        values=[]
        for order in permutations(self.s["jobs"]):
            values.append(max(sum(j["duration_s"] for j in order[:i+1])-job["due_after_start_s"] for i,job in enumerate(order)))
        self.assertEqual(values,[6,12,5,7,12,7])
        self.assertEqual(self.result()["max_lateness_s"],min(values))
    def test_signed_early(self):
        for job in self.s["jobs"]:job["due_after_start_s"]+=100
        r=self.result()
        self.assertEqual(r["max_lateness_s"],-95)
        self.assertEqual(r["max_tardiness_s"],0)
        self.assertTrue(r["all_due_met"])
    def test_tie_and_order(self):
        for job in self.s["jobs"]:job["due_after_start_s"]=5
        self.s["jobs"].reverse()
        original=deepcopy(self.s)
        self.assertEqual([x["job_id"] for x in self.result()["timeline"]],["JOB-A","JOB-B","JOB-C"])
        self.assertEqual(self.s,original)
    def test_exact_deadline(self):
        self.s["jobs"]=[{"job_id":"JOB-A","duration_s":5,"due_after_start_s":5}]
        r=self.result()
        self.assertEqual(r["max_lateness_s"],0)
        self.assertTrue(r["all_due_met"])
    def test_contract(self):
        for key,value in [("all_available_at_start",1),("no_setup_time",False),("machine_id","OTHER"),("time_unit","min")]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
        for value in [True,0,7201]:
            s=deepcopy(self.s);s["jobs"][0]["duration_s"]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
    def test_duplicates_and_empty(self):
        self.s["jobs"].append(deepcopy(self.s["jobs"][0]))
        with self.assertRaises(ValueError):self.result()
        self.s["jobs"]=[]
        with self.assertRaises(ValueError):self.result()
    def test_freshness_future_and_started(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-22T12:01:00Z")["max_lateness_s"],5)
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-22T12:01:00.000001Z")
        self.s["issued_at"]="2026-12-22T12:00:31Z"
        with self.assertRaises(ValueError):self.result()
        self.s["issued_at"]="2026-12-22T12:10:00Z"
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-22T12:10:01Z")
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):unique_object([("jobs",[]),("jobs",[])])
if __name__=="__main__":unittest.main()
