"""Expected synthetic results only; execute manually, no real model needed here."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, load_snapshot, unique_object

NOW = "2026-12-18T12:10:30Z"

class Tests(unittest.TestCase):
    def setUp(self):
        self.s = deepcopy(load_snapshot())

    def result(self):
        return assess(self.s, POLICY, NOW)

    def test_base(self):
        r=self.result()
        self.assertEqual((r["raw_clipped_us"],r["union_stop_us"],r["repeated_us"]),(360000000,300000000,60000000))
        self.assertEqual(r["non_stop_fraction"],{"numerator":1,"denominator":2})
        self.assertEqual(r["screen"],"within_demo_budget")
        self.assertFalse(r["production_released"])

    def test_nested_and_adjacent(self):
        self.s["events"]=[
            {"event_id":"EV-1","start":"2026-12-18T12:00:00Z","end":"2026-12-18T12:04:00Z"},
            {"event_id":"EV-2","start":"2026-12-18T12:01:00Z","end":"2026-12-18T12:02:00Z"},
            {"event_id":"EV-3","start":"2026-12-18T12:04:00Z","end":"2026-12-18T12:05:00Z"}]
        r=self.result()
        self.assertEqual(r["union_stop_us"],300000000)
        self.assertEqual(len(r["merged"]),1)
        self.assertEqual(r["repeated_us"],60000000)

    def test_empty_and_outside(self):
        self.s["events"]=[]
        self.assertEqual(self.result()["non_stop_fraction"],{"numerator":1,"denominator":1})
        self.s["events"]=[{"event_id":"EV-1","start":"2026-12-18T11:50:00Z","end":"2026-12-18T12:00:00Z"}]
        self.assertEqual(self.result()["union_stop_us"],0)

    def test_microsecond_exact(self):
        self.s["events"]=[{"event_id":"EV-1","start":"2026-12-18T12:00:00.000001Z","end":"2026-12-18T12:00:00.000002Z"}]
        self.assertEqual(self.result()["union_stop_us"],1)

    def test_order_independent(self):
        before=self.result()
        self.s["events"].reverse()
        self.assertEqual(self.result()["merged"],before["merged"])

    def test_bad_contract(self):
        for key,value in [("declared_complete",1),("asset_id","OTHER"),("interval_semantics","closed")]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)

    def test_bad_interval_and_duplicate(self):
        for end in ["2026-12-18T11:59:00Z","2026-12-18T12:10:01Z"]:
            s=deepcopy(self.s);s["events"][0]["end"]=end
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
        self.s["events"].append(deepcopy(self.s["events"][0]))
        with self.assertRaises(ValueError):self.result()

    def test_freshness_boundary(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-18T12:11:00Z")["union_stop_us"],300000000)
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-18T12:11:00.000001Z")

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):unique_object([("events",[]),("events",[])])

if __name__=="__main__":unittest.main()
