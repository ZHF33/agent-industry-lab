"""Manual domain tests; no model calls or equipment access."""
from copy import deepcopy
from fractions import Fraction
import unittest
from agent import POLICY, assess, execute, interpolate, load_snapshot, unique_object

NOW="2026-11-30T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot=deepcopy(load_snapshot())
        self.policy=deepcopy(POLICY)

    def result(self):
        return assess(self.snapshot,self.policy,NOW)

    def test_interior_and_bounds(self):
        r=self.result()
        self.assertEqual(r["nominal_volume"],{"numerator":1400,"denominator":1,"unit":"L"})
        self.assertEqual(r["volume_interval"]["lower"]["numerator"],1320)
        self.assertEqual(r["volume_interval"]["upper"]["numerator"],1480)
        self.assertEqual(len(r["bracketing_segments"]),1)
        self.assertFalse(r["tank_actions_executed"])

    def test_knot_straddles_slopes(self):
        self.snapshot["height_mm"]=100
        r=self.result()
        self.assertEqual(r["nominal_volume"]["numerator"],1000)
        self.assertEqual(r["volume_interval"]["lower"]["numerator"],950)
        self.assertEqual(r["volume_interval"]["upper"]["numerator"],1080)

    def test_endpoints_and_zero_error(self):
        for height,volume in [(0,0),(300,4500)]:
            self.snapshot["height_mm"]=height
            self.snapshot["height_error_mm"]=0
            self.assertEqual(self.result()["nominal_volume"]["numerator"],volume)

    def test_interval_outside_is_unknown(self):
        self.snapshot["height_mm"]=300
        r=self.result()
        self.assertEqual(r["status"],"unknown_volume")
        self.assertIsNone(r["nominal_volume"])
        self.assertIsNone(r["volume_interval"])

    def test_exact_fraction(self):
        points=[{"height_mm":0,"volume_l":0},{"height_mm":3,"volume_l":10}]
        self.assertEqual(interpolate(points,1),Fraction(10,3))
        with self.assertRaises(ValueError): interpolate(points,4)

    def test_duplicate_and_unsorted_points(self):
        for points in [
            [{"height_mm":0,"volume_l":0},{"height_mm":0,"volume_l":10}],
            [{"height_mm":100,"volume_l":1000},{"height_mm":0,"volume_l":0}],
            [{"height_mm":0,"volume_l":10},{"height_mm":100,"volume_l":0}],
        ]:
            self.snapshot["table"]["points"]=points
            with self.assertRaises(ValueError): self.result()

    def test_wrong_table_reference(self):
        self.snapshot["table"]["source"]="OTHER"
        with self.assertRaises(ValueError): self.result()

    def test_invalid_types_bounds_and_units(self):
        for field,value in [("height_mm",True),("height_mm",125.0),("height_error_mm",-1),("height_error_mm",101)]:
            snap=deepcopy(load_snapshot()); snap[field]=value
            with self.assertRaises(ValueError): assess(snap,self.policy,NOW)
        self.policy["volume_unit"]="m3"
        with self.assertRaises(ValueError): self.result()

    def test_freshness_scope_and_completeness(self):
        assess(self.snapshot,self.policy,"2026-11-30T12:31:00Z")
        for when in ["2026-11-30T12:31:01Z","2026-11-30T12:29:59Z"]:
            with self.assertRaises(ValueError): assess(self.snapshot,self.policy,when)
        with self.assertRaises(ValueError):
            execute("lookup_tank",{"tank_id":"OTHER"},"TANK-DEMO-A",NOW,self.snapshot)
        self.snapshot["declared_complete"]=1
        with self.assertRaises(ValueError): self.result()

    def test_point_budget_and_duplicate_json(self):
        self.snapshot["table"]["points"]*=5
        with self.assertRaises(ValueError): self.result()
        with self.assertRaises(ValueError): unique_object([("x",1),("x",2)])

if __name__=="__main__":
    unittest.main()
