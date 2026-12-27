"""Synthetic normal/boundary/invalid input tests; run manually, no services."""
import unittest

def parse_count(value):
    if type(value) is not int or not 0<=value<=999:
        raise ValueError("count must be integer 0..999")
    return value

class CountTests(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(parse_count(12),12)

    def test_boundaries(self):
        for value in (0,999):
            with self.subTest(value=value):
                self.assertEqual(parse_count(value),value)

    def test_outside(self):
        for value in (-1,1000):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_count(value)

    def test_wrong_types(self):
        for value in (True,"12",None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_count(value)

if __name__=="__main__":unittest.main(verbosity=2)
