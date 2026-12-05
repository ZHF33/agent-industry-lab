"""Manual domain checks; drawing limits, not actual inspection."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, subtract_intervals, unique_object

NOW = "2026-12-05T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot, self.policy = deepcopy(load_snapshot()), deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot, self.policy, NOW)
    def test_base(self):
        result = self.result()
        self.assertEqual([row["clearance_um"] for row in result["fits"]],
                         [{"lower": 5, "upper": 25}, {"lower": -5, "upper": 30},
                          {"lower": -25, "upper": -5}, {"lower": 30, "upper": 40}])
        self.assertEqual([row["status"] for row in result["fits"]],
                         ["within_target", "overlaps_target", "below_target", "above_target"])
        self.assertEqual(list(result["counts"].values()), [1, 1, 1, 1])
        self.assertFalse(result["probability_estimated"])
        self.assertFalse(result["execution_actions_executed"])
    def test_cross_endpoints(self):
        self.assertEqual(subtract_intervals({"lower": 10, "upper": 20},
                                            {"lower": 3, "upper": 7}), (3, 17))
    def test_touch_is_overlap(self):
        row = self.snapshot["fits"][0]
        row["hole_um"] = {"lower": 20000, "upper": 20005}
        row["shaft_um"] = {"lower": 20000, "upper": 20000}
        self.assertEqual(self.result()["fits"][0]["status"], "overlaps_target")
    def test_zero_width_and_sign(self):
        row = self.snapshot["fits"][0]
        row["hole_um"] = row["shaft_um"] = {"lower": 20000, "upper": 20000}
        result = self.result()["fits"][0]
        self.assertEqual(result["gap_sign"], "zero_only")
        self.assertEqual(result["status"], "below_target")
    def test_order(self):
        before = self.result()
        self.snapshot["fits"].reverse()
        self.assertEqual(self.result(), before)
    def test_bad_interval(self):
        for value in [True, 1.5, None, 0, 1000001]:
            snapshot = deepcopy(load_snapshot())
            snapshot["fits"][0]["hole_um"]["lower"] = value
            with self.assertRaises(ValueError): assess(snapshot, self.policy, NOW)
        self.snapshot["fits"][0]["hole_um"] = {"lower": 20, "upper": 10}
        with self.assertRaises(ValueError): self.result()
    def test_identity_unit_revision_and_count(self):
        for field, value in [("fit_id", "FIT-B"), ("drawing_revision", "R2")]:
            snapshot = deepcopy(load_snapshot()); snapshot["fits"][0][field] = value
            with self.assertRaises(ValueError): assess(snapshot, self.policy, NOW)
        self.snapshot["dimension_unit"] = "mm"
        with self.assertRaises(ValueError): self.result()
        self.snapshot = load_snapshot(); self.snapshot["fits"] = []
        with self.assertRaises(ValueError): self.result()
        self.snapshot["fits"] = deepcopy(load_snapshot()["fits"]) * 4
        with self.assertRaises(ValueError): self.result()
    def test_scope_freshness_and_completeness(self):
        assess(self.snapshot, self.policy, "2026-12-05T12:31:00Z")
        for time in ["2026-12-05T12:31:01Z", "2026-12-05T12:29:59Z"]:
            with self.assertRaises(ValueError): assess(self.snapshot, self.policy, time)
        with self.assertRaises(ValueError):
            execute("lookup_fits", {"assembly_id": "OTHER"}, "FIT-DEMO-A", NOW, self.snapshot)
        self.snapshot["declared_complete"] = 1
        with self.assertRaises(ValueError): self.result()
        with self.assertRaises(ValueError): unique_object([("x", 1), ("x", 2)])

if __name__ == "__main__":
    unittest.main()
