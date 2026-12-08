"""Manual pressure-power checks. No pump operation or actual measurements."""
from copy import deepcopy
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

NOW = "2026-12-08T12:30:30Z"
class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot, self.policy = deepcopy(load_snapshot()), deepcopy(POLICY)
    def result(self):
        return assess(self.snapshot, self.policy, NOW)
    def test_base(self):
        r=self.result()
        self.assertEqual(r["delta_pressure_pa"],300000)
        self.assertEqual(r["flow_m3_s"],{"numerator":1,"denominator":600})
        self.assertEqual(r["pressure_power_w"],{"numerator":500,"denominator":1})
        self.assertEqual(r["estimated_wire_to_pressure_ratio"],{"numerator":1,"denominator":2})
        self.assertEqual(r["unattributed_power_difference_w"],{"numerator":500,"denominator":1})
        self.assertFalse(r["shaft_efficiency_measured"]);self.assertFalse(r["execution_actions_executed"])
    def test_fractional_power(self):
        self.snapshot.update(inlet_pressure_kpa=0,outlet_pressure_kpa=1,flow_l_min=1,electric_input_w=1)
        r=self.result()
        self.assertEqual(r["pressure_power_w"],{"numerator":1,"denominator":60})
        self.assertEqual(r["estimated_wire_to_pressure_ratio"],{"numerator":1,"denominator":60})
    def test_equal_power_boundary(self):
        self.snapshot["electric_input_w"]=500
        self.assertEqual(self.result()["estimated_wire_to_pressure_ratio"],{"numerator":1,"denominator":1})
        self.snapshot["electric_input_w"]=499
        with self.assertRaises(ValueError):self.result()
    def test_unsupported_off_reverse_and_types(self):
        for field,value in [("outlet_pressure_kpa",100),("outlet_pressure_kpa",99),
                             ("flow_l_min",0),("electric_input_w",0),("inlet_pressure_kpa",-1),
                             ("flow_l_min",True),("electric_input_w",1.5),("outlet_pressure_kpa",None),
                             ("inlet_pressure_kpa",10001),("flow_l_min",10001)]:
            snap=deepcopy(load_snapshot());snap[field]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
    def test_boundary_and_assumption_mismatch(self):
        for field,value in [("steady",False),("synchronized_readings",1),
                             ("equal_port_elevation",False),("input_power_basis","nameplate"),
                             ("pressure_basis","mixed"),("pump_id","OTHER")]:
            snap=deepcopy(load_snapshot());snap[field]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        self.snapshot["units"]["flow"]="m3/h"
        with self.assertRaises(ValueError):self.result()
        with self.assertRaises(ValueError):
            execute("lookup_readings",{"review_id":"OTHER"},"PUMP-DEMO-A",NOW,load_snapshot())
    def test_observation_age_and_issuance(self):
        self.snapshot["observed_at"]="2026-12-08T12:29:30Z"
        self.result()
        for observed in ["2026-12-08T12:29:29Z","2026-12-08T12:30:01Z"]:
            self.snapshot["observed_at"]=observed
            with self.assertRaises(ValueError):self.result()
    def test_time_and_duplicate_keys(self):
        assess(self.snapshot,self.policy,"2026-12-08T12:31:00Z")
        for now in ["2026-12-08T12:31:01Z","2026-12-08T12:29:59Z"]:
            with self.assertRaises(ValueError):assess(self.snapshot,self.policy,now)
        with self.assertRaises(ValueError):unique_object([("x",1),("x",2)])

if __name__ == "__main__":
    unittest.main()
