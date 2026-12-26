from copy import deepcopy
import unittest
from agent import POLICY,assess,load_snapshot,unique_object
NOW="2026-12-26T12:00:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self,policy=POLICY):return assess(self.s,policy,NOW)
    def test_base(self):
        r=self.result()
        self.assertEqual((r["selected_lag_steps"],r["selected_lag_ms"]),(2,2000))
        self.assertEqual(r["best_r_squared"],{"numerator":1,"denominator":1})
        self.assertEqual([x["pairs"] for x in r["candidates"]],[8]*5)
        self.assertEqual(len(r["selected_pair_evidence"]),8)
        self.assertTrue(r["best_at_search_boundary"])
        self.assertFalse(r["clock_updated"])
    def test_zero_lag_and_affine_scaling(self):
        self.s["b"]=[2*x+1 for x in self.s["a"]]
        self.assertEqual(self.result()["selected_lag_steps"],0)
        self.assertEqual(self.result()["selected_lag_ms"],0)
        self.s["a"]=[3*x-7 for x in self.s["a"]]
        self.s["b"]=[5*x+13 for x in self.s["b"]]
        self.assertEqual(self.result()["selected_lag_steps"],0)
    def test_tied_ramps(self):
        self.s["a"]=list(range(12));self.s["b"]=[2*x+1 for x in range(12)]
        r=self.result()
        self.assertEqual(r["status"],"ambiguous_lags")
        self.assertEqual(r["best_lags_steps"],[-2,-1,0,1,2])
        self.assertIsNone(r["selected_lag_steps"])
    def test_weak(self):
        self.s["b"][7]+=1
        r=self.result({**POLICY,"min_r_squared_permille":1000})
        self.assertEqual(r["status"],"weak_match")
        self.assertIsNone(r["selected_lag_ms"])
    def test_negative_not_eligible(self):
        self.s["a"]=list(range(12));self.s["b"]=list(reversed(range(12)))
        r=self.result()
        self.assertEqual(r["status"],"no_positive_match")
        self.assertTrue(all(x["r_squared"]=={"numerator":1,"denominator":1} for x in r["candidates"]))
    def test_constant(self):
        self.s["a"]=[1]*12
        r=self.result()
        self.assertEqual(r["status"],"no_scored_candidates")
        self.assertTrue(all(x["r_squared"] is None for x in r["candidates"]))
    def test_contract(self):
        for key,value in [("same_response_direction",1),("period_ms",True),("value_unit","W"),("sensor_pair_id","OTHER")]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
        self.s["a"][0]=True
        with self.assertRaises(ValueError):self.result()
        self.s=deepcopy(load_snapshot());self.s["a"]=self.s["a"][:8];self.s["b"]=self.s["b"][:8]
        with self.assertRaises(ValueError):self.result({**POLICY,"max_lag_steps":3})
    def test_freshness_future(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-26T12:01:11Z")["selected_lag_steps"],2)
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-26T12:01:11.000001Z")
        self.s["issued_at"]="2026-12-26T12:00:31Z"
        with self.assertRaises(ValueError):self.result()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):unique_object([("a",[]),("a",[])])
if __name__=="__main__":unittest.main()
