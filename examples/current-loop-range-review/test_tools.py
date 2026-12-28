"""Synthetic range expectations; run manually, no hardware/model validation."""
import copy
import json
import unittest
from agent import assess, load_snapshot, POLICY, execute, unique_object

AS_OF = "2026-12-28T12:00:30Z"


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = load_snapshot()
        self.policy = copy.deepcopy(POLICY)

    def run_case(self):
        return assess(self.snapshot, self.policy, AS_OF)

    def test_nominal_interval(self):
        r = self.run_case()
        self.assertEqual(r["pressure_interval_kpa_g"], {
            "minimum": {"numerator": 1975, "denominator": 4},
            "maximum": {"numerator": 2025, "denominator": 4}})
        self.assertEqual(r["slope_kpa_per_uA"], {"numerator": 1, "denominator": 16})
        self.assertEqual(r["status"], "within_demo_band")
        self.assertFalse(r["plc_updated"])
        self.assertFalse(r["fault_diagnosed"])

    def test_endpoints_and_zero_error(self):
        self.snapshot["absolute_error_uA"] = 0
        for current, pressure in [(4000, 0), (20000, 1000)]:
            self.snapshot["current_uA"] = current
            r = self.run_case()
            self.assertTrue(r["entire_current_interval_covered"])
            self.assertEqual(r["pressure_interval_kpa_g"]["minimum"],
                             {"numerator": pressure, "denominator": 1})

    def test_crossing_mapping_boundary_is_unknown_pressure(self):
        self.snapshot["current_uA"] = 4000
        r = self.run_case()
        self.assertEqual(r["current_position"], "crosses_nominal_boundary")
        self.assertIsNone(r["pressure_interval_kpa_g"])
        self.assertEqual(r["status"], "outside_mapping_scope")
        self.assertEqual(r["affine_projection_kpa_g"]["minimum"], {"numerator": -25, "denominator": 4})

    def test_under_and_over_range_never_clamp(self):
        self.snapshot["absolute_error_uA"] = 0
        for current, position, value in [(0, "below_nominal_range", -250),
                                         (21000, "above_nominal_range", 2125)]:
            self.snapshot["current_uA"] = current
            r = self.run_case()
            self.assertEqual(r["current_position"], position)
            self.assertIsNone(r["pressure_interval_kpa_g"])
            expected = {"numerator": value, "denominator": 1 if current == 0 else 2}
            self.assertEqual(r["affine_projection_kpa_g"]["minimum"], expected)

    def test_demo_band_endpoints_and_overlap(self):
        self.snapshot["absolute_error_uA"] = 0
        for current, status in [(8800, "within_demo_band"), (15200, "within_demo_band"),
                                (8784, "below_demo_band"), (15216, "above_demo_band")]:
            self.snapshot["current_uA"] = current
            self.assertEqual(self.run_case()["status"], status)
        self.snapshot.update(current_uA=8800, absolute_error_uA=16)
        self.assertEqual(self.run_case()["status"], "overlaps_demo_boundary")

    def test_contract_types_scope_and_declarations(self):
        original = copy.deepcopy(self.snapshot)
        for key, value in [("current_uA", True), ("absolute_error_uA", -1),
                           ("channel_id", "OTHER"), ("current_unit", "mA"),
                           ("pressure_reference", "absolute"), ("unclipped_reading", 1)]:
            self.snapshot = copy.deepcopy(original)
            self.snapshot[key] = value
            with self.assertRaises(ValueError):
                self.run_case()

    def test_policy_spans_and_band(self):
        for key, value in [("current_high_uA", 4000), ("pressure_high_kpa_g", 0),
                           ("demo_min_kpa_g", 701), ("demo_max_kpa_g", 1001)]:
            self.policy = copy.deepcopy(POLICY)
            self.policy[key] = value
            with self.assertRaises(ValueError):
                self.run_case()

    def test_freshness_microsecond_boundary(self):
        assess(self.snapshot, self.policy, "2026-12-28T12:01:00Z")
        for stamp in ("2026-12-28T12:01:00.000001Z", "2026-12-28T11:59:59Z"):
            with self.assertRaises(ValueError):
                assess(self.snapshot, self.policy, stamp)

    def test_tool_scope_and_duplicate_json(self):
        with self.assertRaises(ValueError):
            execute("compute_range", {"review_id": "OTHER"}, "LOOP-DEMO-A", AS_OF, self.snapshot)
        with self.assertRaises(ValueError):
            json.loads('{"current_uA":4000,"current_uA":20000}', object_pairs_hook=unique_object)


if __name__ == "__main__":
    unittest.main()
