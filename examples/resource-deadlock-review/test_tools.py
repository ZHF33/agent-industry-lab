"""Manual deterministic domain checks; no model or business systems."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW="2026-11-29T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot=deepcopy(load_snapshot())
        self.policy=deepcopy(POLICY)

    def result(self):
        return assess(self.snapshot,self.policy,NOW)

    def test_cycle_evidence(self):
        report=self.result()
        self.assertEqual(report["status"],"cycle_evidence")
        self.assertEqual(report["cycle_witness"],["TASK-A","TASK-B","TASK-A"])
        self.assertEqual([edge["resource_id"] for edge in report["witness_edges"]],["JIG-2","JIG-1"])
        self.assertIn("TASK-C",report["blocked_tasks"])
        self.assertNotIn("TASK-C",report["cycle_witness"])
        self.assertFalse(report["resource_actions_executed"])

    def test_chain_without_cycle(self):
        self.snapshot["waits"]=self.snapshot["waits"][1:]
        self.assertEqual(self.result()["status"],"waits_without_cycle")
        self.assertEqual(self.result()["cycle_witness"],[])

    def test_unowned_wait(self):
        self.snapshot["waits"]=[{"task_id":"TASK-C","resource_id":"JIG-3"}]
        report=self.result()
        self.assertEqual(report["blocked_tasks"],[])
        self.assertEqual(len(report["unowned_waits"]),1)

    def test_no_waits(self):
        self.snapshot["waits"]=[]
        self.assertEqual(self.result()["status"],"no_waits")

    def test_nonreentrant_self_wait(self):
        self.snapshot["waits"]=[{"task_id":"TASK-A","resource_id":"JIG-1"}]
        self.assertEqual(self.result()["cycle_witness"],["TASK-A","TASK-A"])

    def test_duplicate_owner(self):
        self.snapshot["holds"].append({"resource_id":"JIG-1","owner":"TASK-C"})
        with self.assertRaises(ValueError): self.result()

    def test_duplicate_wait(self):
        self.snapshot["waits"].append(deepcopy(self.snapshot["waits"][0]))
        with self.assertRaises(ValueError): self.result()

    def test_unknown_task(self):
        self.snapshot["waits"][0]["task_id"]="UNKNOWN"
        with self.assertRaises(ValueError): self.result()

    def test_or_semantics_rejected(self):
        self.policy["wait_mode"]="any_sufficient"
        with self.assertRaises(ValueError): self.result()

    def test_capture_declarations(self):
        for field in ("atomic_snapshot","declared_complete"):
            with self.subTest(field=field):
                snap=deepcopy(self.snapshot); snap[field]=1
                with self.assertRaises(ValueError): assess(snap,self.policy,NOW)

    def test_age_and_scope(self):
        assess(self.snapshot,self.policy,"2026-11-29T12:31:00Z")
        for timestamp in ("2026-11-29T12:31:01Z","2026-11-29T12:29:59Z"):
            with self.assertRaises(ValueError): assess(self.snapshot,self.policy,timestamp)
        with self.assertRaises(ValueError):
            execute("lookup_resources",{"cell_id":"OTHER"},"CELL-DEMO-A",NOW,self.snapshot)

    def test_budgets_and_json_keys(self):
        self.snapshot["tasks"]=["TASK-"+str(n) for n in range(13)]
        with self.assertRaises(ValueError): self.result()
        with self.assertRaises(ValueError): unique_object([("x",1),("x",2)])

    def test_two_cycles_returns_one_witness(self):
        self.snapshot["holds"].append({"resource_id":"JIG-3","owner":"TASK-C"})
        self.snapshot["waits"].append({"task_id":"TASK-C","resource_id":"JIG-3"})
        self.assertEqual(self.result()["cycle_witness"],["TASK-A","TASK-B","TASK-A"])

if __name__=="__main__":
    unittest.main()
