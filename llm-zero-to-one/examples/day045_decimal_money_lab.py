"""Manual decimal-money contract experiment. No model, payment or network."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN, localcontext
import re

MODES = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN}
CENT = Decimal("0.01")

def price(value):
    if not isinstance(value, str):
        raise ValueError("price_text")
    if re.fullmatch(r"(?:0|[1-9][0-9]{0,5})(?:\.[0-9]{1,3})?", value) is None:
        raise ValueError("price_format")
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError("finite_price")
    return result

def total(lines, stage="line", mode="half_up"):
    if stage not in {"line", "total"} or mode not in MODES:
        raise ValueError("rounding_policy")
    if not isinstance(lines, list) or not 1 <= len(lines) <= 20:
        raise ValueError("line_count")
    with localcontext() as context:
        context.prec = 28
        amounts = []
        for line in lines:
            if not isinstance(line, dict) or set(line) != {"unit_price", "quantity", "currency"}:
                raise ValueError("line_fields")
            if line["currency"] != "CNY":
                raise ValueError("currency")
            quantity = line["quantity"]
            if type(quantity) is not int or not 1 <= quantity <= 1000:
                raise ValueError("quantity")
            raw = price(line["unit_price"]) * quantity
            amounts.append(raw.quantize(CENT, rounding=MODES[mode]) if stage == "line" else raw)
        answer = sum(amounts, Decimal("0")).quantize(CENT, rounding=MODES[mode])
        return {"currency": "CNY", "amount": format(answer, ".2f"), "stage": stage, "mode": mode}

def main():
    lines = [{"unit_price": "1.005", "quantity": 1, "currency": "CNY"} for _ in range(3)]
    for stage, mode in [("line", "half_up"), ("total", "half_up"), ("line", "half_even")]:
        result = total(lines, stage, mode)
        print(f'{stage}/{mode}: {result["amount"]} {result["currency"]}')
    print("decimal_sum:", Decimal("0.1") + Decimal("0.2"))
    for value in [1.005, "NaN", "1e2", "1,00"]:
        try:
            price(value)
        except ValueError as error:
            print(f"{value!r}: rejected {error}")
        else:
            raise AssertionError("Expected invalid price")
    for field, value in [("currency", "USD"), ("quantity", True)]:
        changed = [dict(lines[0], **{field: value})]
        try:
            total(changed)
        except ValueError as error:
            print(f"{field}: rejected {error}")
        else:
            raise AssertionError("Expected contract rejection")

if __name__ == "__main__":
    main()
