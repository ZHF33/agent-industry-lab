"""Manual calendar contract, precedence and bounded-scan checks."""
import copy
import unittest
from agent import POLICY,assess,execute,load_snapshot,local_date

AS_OF="2026-11-28T12:30:30Z"

class ToolTests(unittest.TestCase):
    def test_reference_date(self):
        result=assess(load_snapshot(),POLICY,AS_OF)
        self.assertEqual(result["due_date"],"2026-12-03")
        self.assertEqual([row["counted"] for row in result["trace"]],[0,0,0,1,2,3])
        self.assertEqual(len(result["trace"]),6)
        self.assertFalse(result["order_actions_executed"])

    def test_working_weekend_override(self):
        snapshot=load_snapshot()
        snapshot["calendar"]["overrides"]["2026-11-28"]=True
        self.assertEqual(assess(snapshot,POLICY,AS_OF)["due_date"],"2026-12-02")

    def test_coverage_and_budget_are_unknown_not_guesses(self):
        snapshot=load_snapshot()
        snapshot["calendar"]["through"]="2026-12-02"
        result=assess(snapshot,POLICY,AS_OF)
        self.assertEqual((result["due_date"],result["unknown_reason"]),(None,"calendar_coverage_exhausted"))
        policy=copy.deepcopy(POLICY)
        policy["max_scan_days"]=2
        result=assess(load_snapshot(),policy,AS_OF)
        self.assertEqual((result["due_date"],result["unknown_reason"]),(None,"scan_budget_exhausted"))

    def test_zero_and_exact_coverage_boundary(self):
        policy=copy.deepcopy(POLICY)
        policy["lead_workdays"]=0
        self.assertEqual(assess(load_snapshot(),policy,AS_OF)["due_date"],"2026-11-27")
        weekend=load_snapshot()
        weekend["release_date"]="2026-11-28"
        self.assertEqual(assess(weekend,policy,AS_OF)["due_date"],"2026-11-28")
        snapshot=load_snapshot()
        snapshot["calendar"]["through"]="2026-12-03"
        self.assertEqual(assess(snapshot,POLICY,AS_OF)["due_date"],"2026-12-03")

    def test_invalid_calendar_and_types(self):
        for kind in ("boolean_lead","weekday","override","incomplete"):
            snapshot,policy=load_snapshot(),copy.deepcopy(POLICY)
            if kind=="boolean_lead":
                policy["lead_workdays"]=True
            elif kind=="weekday":
                snapshot["calendar"]["weekdays"]=[0,0]
            elif kind=="override":
                snapshot["calendar"]["overrides"]["2026-11-30"]=0
            else:
                snapshot["declared_complete"]=False
            with self.assertRaises(ValueError):
                assess(snapshot,policy,AS_OF)
        with self.assertRaises(ValueError):
            local_date("20261127")

    def test_scope_and_age(self):
        with self.assertRaises(ValueError):
            execute("calculate_due",{"order_id":"OTHER"},"ORDER-DEMO-A",AS_OF,load_snapshot())
        self.assertEqual(assess(load_snapshot(),POLICY,"2026-11-28T12:31:00Z")["due_date"],"2026-12-03")
        for time in ("2026-11-28T12:31:01Z","2026-11-28T12:29:59Z"):
            with self.assertRaises(ValueError):
                assess(load_snapshot(),POLICY,time)

if __name__=="__main__":
    unittest.main()
