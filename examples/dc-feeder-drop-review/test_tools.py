from copy import deepcopy
import unittest
from agent import POLICY, assess, load_snapshot, unique_object
NOW="2026-12-19T12:00:30Z"
class Tests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(load_snapshot())
    def result(self):return assess(self.s,POLICY,NOW)
    def test_base(self):
        r=self.result()
        for key,value in [("loop_resistance_uohm",140000),("drop_mv",1400),("predicted_load_mv",22600),("line_loss_mw",14000)]:
            self.assertEqual(r[key],{"numerator":value,"denominator":1})
        self.assertFalse(r["production_released"])
    def test_zero_current(self):
        self.s["current_ma"]=0;r=self.result()
        self.assertEqual(r["drop_mv"]["numerator"],0)
        self.assertEqual(r["line_loss_mw"]["numerator"],0)
        self.assertEqual(r["predicted_load_mv"]["numerator"],24000)
    def test_area_scaling(self):
        self.s["conductor_area_um2"]*=2
        self.assertEqual(self.result()["drop_mv"]["numerator"],700)
    def test_fraction(self):
        self.s["conductor_area_um2"]=3000000
        self.assertEqual(self.result()["loop_resistance_uohm"],{"numerator":350000,"denominator":3})
    def test_infeasible_current(self):
        self.s["current_ma"]=200000;r=self.result()
        self.assertEqual(r["status"],"infeasible_assumed_current")
        self.assertEqual(r["predicted_load_mv"]["numerator"],-4000)
    def test_equal_margin(self):
        self.s["supply_mv"]=21400
        self.assertEqual(self.result()["screen"],"within_demo_voltage")
    def test_bad_contract(self):
        for key,value in [("current_ma",True),("two_equal_conductors",1),("temperature_mc",21000),("area_unit","mm2"),("material_id","OTHER"),("mode","ac")]:
            s=deepcopy(self.s);s[key]=value
            with self.assertRaises(ValueError):assess(s,POLICY,NOW)
    def test_freshness(self):
        self.assertEqual(assess(self.s,POLICY,"2026-12-19T12:01:00Z")["drop_mv"]["numerator"],1400)
        with self.assertRaises(ValueError):assess(self.s,POLICY,"2026-12-19T12:01:00.000001Z")
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):unique_object([("current_ma",1),("current_ma",2)])
if __name__=="__main__":unittest.main()
