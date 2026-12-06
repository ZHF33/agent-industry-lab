"""Manual OEE domain tests; no real counters, model or equipment."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW = "2026-12-06T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot, self.policy = deepcopy(load_snapshot()), deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot, self.policy, NOW)
    def test_base(self):
        r = self.result()
        ratios = r["ratios"]
        self.assertEqual(ratios["availability"], {"numerator": 5, "denominator": 6})
        self.assertEqual(ratios["performance"], {"numerator": 5, "denominator": 6})
        self.assertEqual(ratios["quality"], {"numerator": 24, "denominator": 25})
        self.assertEqual(ratios["oee_direct"], {"numerator": 2, "denominator": 3})
        self.assertTrue(r["factor_product_matches_direct"])
        times = r["times_ms"]
        self.assertEqual(list(times["losses"].values()), [600000, 500000, 100000])
        self.assertEqual(sum(times["losses"].values()) + times["fully_productive"], times["planned"])
        self.assertFalse(r["execution_actions_executed"])
    def test_no_output_with_run(self):
        self.snapshot.update(total_count=0, good_count=0)
        r = self.result()
        self.assertIsNone(r["ratios"]["quality"])
        self.assertEqual(r["ratios"]["performance"], {"numerator": 0, "denominator": 1})
        self.assertEqual(r["ratios"]["oee_direct"], {"numerator": 0, "denominator": 1})
        self.assertIsNone(r["factor_product_matches_direct"])
    def test_fully_stopped(self):
        self.snapshot.update(stop_ms=3600000, total_count=0, good_count=0)
        r = self.result()
        self.assertIsNone(r["ratios"]["performance"])
        self.assertIsNone(r["ratios"]["quality"])
        self.assertEqual(r["times_ms"]["losses"]["availability_ms"], 3600000)
    def test_inconsistent_counts_or_basis(self):
        for fields in [{"good_count": 501}, {"total_count": 601}, {"stop_ms": 3600001},
                       {"planned_production_ms": 3600001}, {"stop_ms": 3600000}]:
            snapshot = deepcopy(load_snapshot()); snapshot.update(fields)
            with self.assertRaises(ValueError): assess(snapshot, self.policy, NOW)
    def test_boundary_and_types(self):
        self.snapshot.update(stop_ms=1100000, good_count=0)
        r = self.result()
        self.assertEqual(r["ratios"]["performance"], {"numerator": 1, "denominator": 1})
        self.assertEqual(r["ratios"]["quality"], {"numerator": 0, "denominator": 1})
        for field, value in [("total_count", True), ("stop_ms", 0.5), ("good_count", None),
                             ("planned_production_ms", 0), ("total_count", 1000001)]:
            snapshot = deepcopy(load_snapshot()); snapshot[field] = value
            with self.assertRaises(ValueError): assess(snapshot, self.policy, NOW)
    def test_scope_and_declarations(self):
        for field, value in [("time_unit", "s"), ("product_id", "OTHER"),
                             ("period_start", "2026-12-06T11:00:00Z"),
                             ("first_pass_counts", 1), ("declared_complete", False),
                             ("stop_total_nonoverlapping", False)]:
            snapshot = deepcopy(load_snapshot()); snapshot[field] = value
            with self.assertRaises(ValueError): assess(snapshot, self.policy, NOW)
        with self.assertRaises(ValueError):
            execute("lookup_period", {"review_id": "OTHER"}, "OEE-DEMO-A", NOW, self.snapshot)
    def test_time_and_duplicate_keys(self):
        assess(self.snapshot, self.policy, "2026-12-06T12:31:00Z")
        for now in ["2026-12-06T12:31:01Z", "2026-12-06T12:29:59Z"]:
            with self.assertRaises(ValueError): assess(self.snapshot, self.policy, now)
        with self.assertRaises(ValueError): unique_object([("x", 1), ("x", 2)])

if __name__ == "__main__":
    unittest.main()
