from copy import deepcopy
import unittest
from agent import POLICY, assess, load_snapshot, unique_object
NOW="2026-12-20T12:00:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self):return assess(self.s,POLICY,NOW)
    def test_base(self):
        r=self.result()
        self.assertEqual(r["status"],"unique_under_assumptions")
        self.assertEqual((r["total_ticks"],r["total_volume_ml"]),(110,11000))
        self.assertEqual([x["min_wraps"] for x in r["intervals"]],[1,0])
        self.assertFalse(r["production_released"])
    def test_ambiguous(self):
        self.s["readings"]=[{"at":"2026-12-20T11:59:40Z","count":980},{"at":"2026-12-20T12:00:20Z","count":40}]
        r=self.result()
        self.assertEqual(r["status"],"ambiguous_wraps")
        self.assertIsNone(r["total_ticks"])
        self.assertEqual(r["intervals"][0]["candidate_count"],2)
        self.assertEqual(r["feasible_total_bounds_ticks"],{"minimum":60,"maximum":1060})
    def test_impossible(self):
        self.s["readings"][1]["count"]=500
        r=self.result()
        self.assertEqual(r["status"],"inconsistent_evidence")
        self.assertIsNone(r["total_volume_ml"])
        self.assertIsNone(r["feasible_total_bounds_ticks"]["minimum"])
    def test_unchanged_is_ambiguous_for_long_gap(self):
        self.s["readings"]=[{"at":"2026-12-20T11:59:40Z","count":40},{"at":"2026-12-20T12:00:20Z","count":40}]
        r=self.result()
        self.assertEqual((r["intervals"][0]["min_ticks"],r["intervals"][0]["max_ticks"]),(0,1000))
    def test_phase_cap_boundary(self):
        self.s["readings"]=self.s["readings"][1:]
        self.s["readings"][1]["count"]=341
        self.assertEqual(self.result()["total_ticks"],301)
        self.s["readings"][1]["count"]=342
        self.assertEqual(self.result()["status"],"inconsistent_evidence")
    def test_contract(self):
        for key,value in [("no_reset",1),("forward_only",False),("meter_id","OTHER"),("count_unit","L")]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
        for value in [True,-1,1000]:
            s=deepcopy(self.s);s["readings"][0]["count"]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
    def test_order_and_future(self):
        self.s["readings"][1]["at"]=self.s["readings"][0]["at"]
        with self.assertRaises(ValueError):self.result()
        self.s=deepcopy(load_snapshot());self.s["readings"][-1]["at"]="2026-12-20T12:00:21Z"
        with self.assertRaises(ValueError):self.result()
    def test_freshness(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-20T12:01:20Z")["total_ticks"],110)
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-20T12:01:20.000001Z")
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):unique_object([("count",1),("count",2)])
if __name__=="__main__":unittest.main()
