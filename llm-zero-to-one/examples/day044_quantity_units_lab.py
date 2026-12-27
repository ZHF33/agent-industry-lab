"""Manual unit-contract lesson. Standard library, no model or network."""
from fractions import Fraction
import re

UNITS = {
    "ms": ("time", "s", Fraction(1, 1000)),
    "s": ("time", "s", Fraction(1)),
    "min": ("time", "s", Fraction(60)),
    "g": ("mass", "g", Fraction(1)),
    "kg": ("mass", "g", Fraction(1000)),
}

def to_base(quantity):
    if not isinstance(quantity, dict) or set(quantity) != {"value", "unit"}:
        raise ValueError("fields")
    value, unit = quantity["value"], quantity["unit"]
    if not isinstance(value, str):
        raise ValueError("text")
    if re.fullmatch(r"(?:0|[1-9][0-9]{0,5})(?:\.[0-9]{1,3})?", value) is None:
        raise ValueError("format")
    if not isinstance(unit, str) or unit not in UNITS:
        raise ValueError("unit")
    dimension, base_unit, scale = UNITS[unit]
    return dimension, base_unit, Fraction(value) * scale

def add(left, right):
    a, b = to_base(left), to_base(right)
    if a[:2] != b[:2]:
        raise ValueError("dimension")
    return a[0], a[1], a[2] + b[2]

def show(result):
    dimension, unit, value = result
    return f"{value.numerator}/{value.denominator} {unit} ({dimension})"

def main():
    for value, unit in [("1500", "ms"), ("1.5", "s"), ("2", "min"), ("2", "kg")]:
        print(f"{value} {unit} -> {show(to_base({'value': value, 'unit': unit}))}")
    print("sum ->", show(add({"value": "1500", "unit": "ms"}, {"value": "2", "unit": "s"})))
    cases = [
        ("mixed", lambda: add({"value": "2", "unit": "kg"}, {"value": "2", "unit": "s"})),
        ("case", lambda: to_base({"value": "2", "unit": "Min"})),
        ("float", lambda: to_base({"value": 1.5, "unit": "s"})),
        ("comma", lambda: to_base({"value": "1,5", "unit": "s"})),
    ]
    for label, action in cases:
        try:
            action()
        except ValueError as error:
            print(f"{label}: rejected {error}")
        else:
            raise AssertionError(f"Expected rejection: {label}")

if __name__ == "__main__":
    main()
