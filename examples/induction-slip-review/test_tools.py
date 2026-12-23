from copy import deepcopy
import unittest
from agent import POLICY,assess,load_snapshot,unique_object
NOW="2026-12-23T12:00:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self,policy=POLICY):return assess(self.s,policy,NOW)
    def exact(self,speed):
        self.s.update(frequency_error_millihz=0,speed_error_millirpm=0,speed_millirpm=speed)
    def test_base(self):
        r=self.result()
        self.assertEqual(r["nominal_slip"],{"numerator":1,"denominator":50})
        self.assertEqual(r["slip_interval"],{"minimum":{"numerator":47,"denominator":2997},"maximum":{"numerator":73,"denominator":3003}})
        self.assertEqual(r["screen"],"within_demo_band")
        self.assertFalse(r["fault_diagnosed"])
    def test_zero_and_synchronous(self):
        self.exact(0);self.assertEqual(self.result()["nominal_slip"]["numerator"],1)
        self.exact(1500000);self.assertEqual(self.result()["nominal_slip"]["numerator"],0)
    def test_above_sync(self):
        self.exact(1510000);r=self.result()
        self.assertEqual(r["nominal_slip"],{"numerator":-1,"denominator":150})
        self.assertEqual(r["speed_region"],"above_synchronous_speed")
    def test_reverse(self):
        self.exact(-1500000);r=self.result()
        self.assertEqual(r["nominal_slip"]["numerator"],2)
        self.assertEqual(r["speed_region"],"reverse_relative_to_field")
    def test_band_boundary(self):
        self.exact(1485000)
        self.assertEqual(self.result()["screen"],"within_demo_band")
        self.s["speed_error_millirpm"]=5000
        self.assertEqual(self.result()["screen"],"straddles_demo_band")
    def test_boundary_region(self):
        self.exact(1500000);self.s["speed_error_millirpm"]=5000
        self.assertEqual(self.result()["speed_region"],"boundary_or_mixed_region")
    def test_contract(self):
        for key,value in [("frequency_millihz",True),("rotor_shaft_not_gearbox",1),("frequency_unit","MHz"),("motor_id","OTHER"),("frequency_millihz",10000)]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
        with self.assertRaises(ValueError):self.result({**POLICY,"poles":3})
    def test_freshness_future(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-23T12:01:00Z")["nominal_slip"]["numerator"],1)
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-23T12:01:00.000001Z")
        self.s["issued_at"]="2026-12-23T12:00:31Z"
        with self.assertRaises(ValueError):self.result()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):unique_object([("poles",4),("poles",6)])
if __name__=="__main__":unittest.main()
