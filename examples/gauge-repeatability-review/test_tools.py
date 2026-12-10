"""Synthetic contract/statistics checks; execute manually, not equipment validation."""
from copy import deepcopy
from fractions import Fraction
import unittest
from unittest.mock import patch
from agent import POLICY, assess, execute, load_snapshot, statistics, unique_object

NOW = "2026-12-10T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot, self.policy = deepcopy(load_snapshot()), deepcopy(POLICY)

    def result(self):
        return assess(self.snapshot, self.policy, NOW)

    def readings(self, values):
        for row, value in zip(self.snapshot["readings"], values):
            row["value_um"] = value

    def test_base_and_exact_centered_moments(self):
        result = self.result()
        self.assertEqual(result["sample_count"], 5)
        self.assertEqual((result["mean_um"], result["range_um"], result["sample_sd_um"]),
                         ("10000.000", 4, "1.581"))
        self.assertEqual(result["sample_variance_um2"], {"numerator": 5, "denominator": 2})
        self.assertEqual(result["screen"], "within_demo_limit")
        self.assertFalse(result["bias_assessed"])
        self.assertFalse(result["part_conformity_assessed"])
        self.assertFalse(result["execution_actions_executed"])

    def test_shift_order_and_zero_spread(self):
        before = self.result()
        self.snapshot["readings"].reverse()
        self.assertEqual(self.result(), before)
        for row in self.snapshot["readings"]:
            row["value_um"] += 900000000
        shifted = self.result()
        self.assertEqual(shifted["sample_sd_um"], before["sample_sd_um"])
        self.assertEqual(shifted["sample_variance_um2"], before["sample_variance_um2"])
        self.assertEqual(shifted["mean_um"], "900010000.000")
        self.readings([20]*5)
        zero = self.result()
        self.assertTrue(zero["zero_observed_spread"])
        self.assertEqual(zero["sample_sd_um"], "0.000")
        self.assertFalse(zero["bias_assessed"])

    def test_threshold_is_exact_and_inclusive(self):
        self.policy["sample_sd_limit_um"] = 1
        self.readings([10, 10, 11, 12, 12])
        self.assertEqual(self.result()["screen"], "within_demo_limit")  # variance=1
        self.readings([10, 10, 10, 12, 12])
        self.assertEqual(statistics([10, 10, 10, 12, 12])[1], Fraction(6, 5))
        with patch("agent.display", return_value="0.000"):
            self.assertEqual(self.result()["screen"], "exceeds_demo_limit")

    def test_contract_rejects_types_count_and_duplicates(self):
        for value in [True, 1.5, "10000", None, 0, 10**9+1]:
            snap = deepcopy(load_snapshot()); snap["readings"][0]["value_um"] = value
            with self.assertRaises(ValueError): assess(snap, self.policy, NOW)
        self.snapshot["readings"].pop()
        with self.assertRaises(ValueError): self.result()
        self.snapshot = load_snapshot()
        self.snapshot["readings"][1]["reading_id"] = "R-01"
        with self.assertRaises(ValueError): self.result()
        self.snapshot = load_snapshot()
        self.snapshot["readings"] *= 7
        with self.assertRaisesRegex(ValueError, "5..30"): self.result()

    def test_conditions_and_observation_window(self):
        for field, value in [("unit", "mm"), ("resolution_um", True),
                             ("same_conditions", 1), ("declared_complete", False),
                             ("environment_stable", False), ("no_adjustment", False)]:
            snap = deepcopy(load_snapshot()); snap[field] = value
            with self.assertRaises(ValueError): assess(snap, self.policy, NOW)
        for field in self.policy["conditions"]:
            snap = load_snapshot(); snap["readings"][0][field] = "OTHER"
            with self.assertRaisesRegex(ValueError, "Mixed"): assess(snap, self.policy, NOW)
        for field, value in [("session_start", "2026-12-10T12:20:00Z"),
                             ("session_end", "2026-12-10T12:30:01Z")]:
            snap = load_snapshot(); snap[field] = value
            with self.assertRaises(ValueError): assess(snap, self.policy, NOW)
        self.snapshot["readings"][0]["observed_at"] = "2026-12-10T12:29:19Z"
        with self.assertRaisesRegex(ValueError, "outside"): self.result()

    def test_scope_time_and_duplicate_json(self):
        with self.assertRaises(ValueError):
            execute("lookup_readings", {"review_id":"OTHER"}, "REPEAT-DEMO-A", NOW, self.snapshot)
        assess(self.snapshot, self.policy, "2026-12-10T12:31:00Z")
        for now in ["2026-12-10T12:31:01Z", "2026-12-10T12:29:59Z",
                    "2026-12-10T12:30:30"]:
            with self.assertRaises(ValueError): assess(self.snapshot, self.policy, now)
        with self.assertRaises(ValueError): unique_object([("x",1),("x",2)])

if __name__ == "__main__":
    unittest.main()
