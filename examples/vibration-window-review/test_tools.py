"""Synthetic signed-window contract and exact RMS checks; execute manually."""
from copy import deepcopy
from datetime import timedelta
from fractions import Fraction
import unittest
from unittest.mock import patch
from agent import POLICY, assess, execute, load_snapshot, unique_object, instant

NOW="2026-12-13T12:30:30Z"

class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot,self.policy=deepcopy(load_snapshot()),deepcopy(POLICY)

    def result(self):
        return assess(self.snapshot,self.policy,NOW)

    def test_base_and_energy_identity(self):
        r=self.result()
        self.assertEqual(r["sample_count"],8)
        self.assertEqual((r["dc_velocity_mm_s"],r["total_rms_mm_s"],r["ac_rms_mm_s"]),("1.000","2.236","2.000"))
        self.assertEqual(r["peak_abs_mm_s"],"3.000")
        self.assertEqual(r["total_mean_square_um2_s2"],{"numerator":5000000,"denominator":1})
        self.assertEqual(r["ac_mean_square_um2_s2"],{"numerator":4000000,"denominator":1})
        self.assertEqual(r["screen"],"within_demo_limit") # Inclusive exact boundary.
        def fraction(field):
            value=r[field];return Fraction(value["numerator"],value["denominator"])
        self.assertEqual(fraction("total_mean_square_um2_s2"),
                         fraction("ac_mean_square_um2_s2")+fraction("mean_velocity_um_s")**2)
        self.assertFalse(r["fault_diagnosed"]);self.assertFalse(r["execution_actions_executed"])

    def test_bias_shift_sign_and_constant(self):
        before=self.result();self.snapshot["samples"].reverse()
        self.assertEqual(self.result(),before)
        for row in self.snapshot["samples"]:row["velocity_um_s"]+=1000
        shifted=self.result()
        self.assertEqual(shifted["ac_rms_mm_s"],"2.000")
        self.assertEqual(shifted["total_rms_mm_s"],"2.828")
        for row in self.snapshot["samples"]:row["velocity_um_s"]=1000
        constant=self.result()
        self.assertEqual((constant["total_rms_mm_s"],constant["ac_rms_mm_s"]),("1.000","0.000"))
        self.assertTrue(constant["zero_ac_observed"])
        self.assertFalse(constant["fault_diagnosed"])
        for row in self.snapshot["samples"]:row["velocity_um_s"]=0
        self.assertEqual(self.result()["total_rms_mm_s"],"0.000")

    def test_exact_screen_independent_of_display(self):
        for row in self.snapshot["samples"]:
            row["velocity_um_s"]=4000 if row["sequence"]%2==0 else -2000
        with patch("agent.display_mm_s",return_value="0.000"):
            self.assertEqual(self.result()["screen"],"exceeds_demo_limit")

    def test_sample_contract_and_rails(self):
        for value in [True,1.5,"1000",20000,-20000,20001]:
            snap=load_snapshot();snap["samples"][0]["velocity_um_s"]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        self.snapshot["samples"][0]["sequence"]=1
        with self.assertRaisesRegex(ValueError,"sequence"):self.result()
        for size in [3,65]:
            snap=load_snapshot();snap["samples"]=(snap["samples"]*9)[:size]
            with self.assertRaisesRegex(ValueError,"4..64"):assess(snap,self.policy,NOW)

    def test_time_cadence_and_old_observation(self):
        self.snapshot["samples"][1]["observed_at"]="2026-12-13T12:29:59.941Z"
        with self.assertRaisesRegex(ValueError,"cadence"):self.result()
        snap=load_snapshot();snap["samples"][1]["observed_at"]="2026-12-13T12:29:59.9400001Z"
        with self.assertRaisesRegex(ValueError,"precision"):assess(snap,self.policy,NOW)
        snap=load_snapshot();snap["window_end"]="2026-12-13T12:29:59.999Z"
        with self.assertRaisesRegex(ValueError,"final sample"):assess(snap,self.policy,NOW)
        snap=load_snapshot()
        for field in ["window_start","window_end"]:
            snap[field]=(instant(snap[field])-timedelta(seconds=40)).isoformat()
        for row in snap["samples"]:
            row["observed_at"]=(instant(row["observed_at"])-timedelta(seconds=40)).isoformat()
        with self.assertRaisesRegex(ValueError,"Fresh observed"):assess(snap,self.policy,NOW)

    def test_scope_declarations_and_freshness(self):
        for field,value in [("sensor_id","OTHER"),("axis","Y"),("unit","mm/s"),
                            ("declared_complete",1),("clipping_detected",True),
                            ("clipping_detected",0),("cadence_us",True)]:
            snap=load_snapshot();snap[field]=value
            with self.assertRaises(ValueError):assess(snap,self.policy,NOW)
        with self.assertRaises(ValueError):
            execute("lookup_window",{"review_id":"OTHER"},"VIB-DEMO-A",NOW,self.snapshot)
        assess(self.snapshot,self.policy,"2026-12-13T12:31:00Z")
        for now in ["2026-12-13T12:31:01Z","2026-12-13T12:29:59Z","2026-12-13T12:30:30"]:
            with self.assertRaises(ValueError):assess(self.snapshot,self.policy,now)
        with self.assertRaises(ValueError):unique_object([("x",1),("x",2)])

if __name__=="__main__":
    unittest.main()
