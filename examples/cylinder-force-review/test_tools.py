"""Synthetic ideal-force domain expectations; manual tests, not hardware validation."""
import copy
import json
import unittest
from agent import assess, load_snapshot, POLICY, execute, unique_object

AS_OF = "2026-12-29T12:00:30Z"


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = load_snapshot()
        self.policy = copy.deepcopy(POLICY)

    def run_case(self):
        return assess(self.snapshot, self.policy, AS_OF)

    def test_sample_opposing_pressure_and_enclosure(self):
        r = self.run_case()
        self.assertEqual(r["cap_area_coefficient_pi_mm2"], {"numerator": 400, "denominator": 1})
        self.assertEqual(r["annular_area_coefficient_pi_mm2"], {"numerator": 300, "denominator": 1})
        self.assertEqual(r["force_coefficient_pi_N"], {
            "minimum": {"numerator": 249, "denominator": 2},
            "maximum": {"numerator": 271, "denominator": 2}})
        self.assertEqual(r["ideal_force_enclosure_N"], {
            "minimum": {"numerator": 78225591, "denominator": 200000},
            "maximum": {"numerator": 1064217, "denominator": 2500}})
        self.assertEqual(r["comparison"], "overlaps_demo_load")
        self.assertFalse(r["safety_clearance"])
        self.assertFalse(r["valve_updated"])

    def test_more_back_pressure_reduces_force(self):
        first = self.run_case()["nominal_force_coefficient_pi_N"]
        self.snapshot["rod_side_kpa_g"] = 200
        second = self.run_case()["nominal_force_coefficient_pi_N"]
        self.assertEqual(first, {"numerator": 130, "denominator": 1})
        self.assertEqual(second, {"numerator": 100, "denominator": 1})

    def test_zero_force_is_not_missing(self):
        self.snapshot.update(cap_kpa_g=300, cap_error_kpa=0,
                             rod_side_kpa_g=400, rod_side_error_kpa=0)
        r = self.run_case()
        self.assertEqual(r["force_sign"], "zero_only")
        self.assertEqual(r["ideal_force_enclosure_N"]["minimum"], {"numerator": 0, "denominator": 1})

    def test_negative_force_uses_outward_pi_products(self):
        self.snapshot.update(cap_kpa_g=0, cap_error_kpa=0,
                             rod_side_kpa_g=100, rod_side_error_kpa=0)
        r = self.run_case()
        self.assertEqual(r["force_sign"], "retraction_negative")
        self.assertEqual(r["ideal_force_enclosure_N"], {
            "minimum": {"numerator": -11781, "denominator": 125},
            "maximum": {"numerator": -942477, "denominator": 10000}})

    def test_load_comparisons(self):
        for load, expected in [(0, "ideal_lower_meets_demo_load"),
                               (400, "overlaps_demo_load"),
                               (1000, "ideal_upper_below_demo_load")]:
            self.policy["demo_load_N"] = load
            self.assertEqual(self.run_case()["comparison"], expected)

    def test_dimensions_units_and_declarations(self):
        original = copy.deepcopy(self.snapshot)
        for key, value in [("rod_mm", 40), ("bore_mm", True), ("pressure_unit", "kPa_abs"),
                           ("diameter_unit", "cm"), ("simultaneous_pressures", 1),
                           ("cylinder_id", "OTHER")]:
            self.snapshot = copy.deepcopy(original)
            self.snapshot[key] = value
            with self.assertRaises(ValueError):
                self.run_case()

    def test_nonnegative_pressure_bounds(self):
        for center, error in [(0, 1), (400, -1), (400, True)]:
            self.snapshot.update(cap_kpa_g=center, cap_error_kpa=error)
            with self.assertRaises(ValueError):
                self.run_case()

    def test_microsecond_age_boundary(self):
        assess(self.snapshot, self.policy, "2026-12-29T12:01:00Z")
        for stamp in ("2026-12-29T12:01:00.000001Z", "2026-12-29T11:59:59Z"):
            with self.assertRaises(ValueError):
                assess(self.snapshot, self.policy, stamp)

    def test_tool_scope_and_duplicate_json(self):
        with self.assertRaises(ValueError):
            execute("compute_force", {"review_id": "OTHER"}, "CYL-DEMO-A", AS_OF, self.snapshot)
        with self.assertRaises(ValueError):
            json.loads('{"bore_mm":40,"bore_mm":50}', object_pairs_hook=unique_object)


if __name__ == "__main__":
    unittest.main()
