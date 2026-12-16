from copy import deepcopy
import unittest
from agent import POLICY,assess,load_snapshot
NOW="2026-12-16T12:30:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self):return assess(self.s,POLICY,NOW)
    def test_fit(self):
        r=self.result()
        self.assertEqual(r["slope"],{"numerator":1,"denominator":1})
        self.assertEqual(r["intercept_um"],{"numerator":4,"denominator":3})
        self.assertEqual(r["sum_squared_residual_um2"],{"numerator":2,"denominator":3})
        self.assertFalse(r["calibration_written"])
    def test_order(self):
        before=self.result();self.s["points"].reverse();self.assertEqual(self.result(),before)
    def test_degenerate(self):
        self.s["points"][1]["reference_um"]=0
        with self.assertRaises(ValueError):self.result()
    def test_invalid(self):
        self.s["points"][0]["reading_um"]=True
        with self.assertRaises(ValueError):self.result()
    def test_stale(self):
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-16T12:31:01Z")
if __name__=="__main__":unittest.main()
