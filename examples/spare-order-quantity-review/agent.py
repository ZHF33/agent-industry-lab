"""Finite single-period spare-order scenarios; never place orders or reserve stock."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, localcontext, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

POLICY = {
    "source": "spare-order-policy-demo-01", "review_id": "ORDER-DEMO-A",
    "issued_at": "2026-12-11T12:30:00Z", "max_age_seconds": 60,
    "part_id": "SP-01", "horizon_id": "PERIOD-01",
    "quantity_unit": "piece", "cost_unit": "cost_point",
    "pack_qty": 5, "max_order_qty": 15, "max_candidates": 21,
    "purchase_cost_per_unit": 2, "leftover_cost_per_unit": 1,
    "shortage_cost_per_unit": 6,
}
SCENARIOS_PATH = Path(__file__).with_name("scenarios_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, review_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["review_id"] != review_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value




def identifier(value):
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}", value) is None:
        raise ValueError("Bounded ASCII scenario identifier required")
    return value


def nonnegative_integer(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("Expected bounded nonnegative integer")
    return value


def rational(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def display(value):
    with localcontext() as context:
        context.prec = 40
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        return format(decimal.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), "f")


def evaluate(order_qty, stock, scenarios, costs):
    available = stock + order_qty
    weighted_cost = weighted_left = weighted_short = stockout_bp = 0
    details = []
    for scenario in scenarios:
        demand, weight = scenario["demand_qty"], scenario["probability_bp"]
        left, short = max(available - demand, 0), max(demand - available, 0)
        cost = order_qty * costs[0] + left * costs[1] + short * costs[2]
        weighted_cost += weight * cost
        weighted_left += weight * left
        weighted_short += weight * short
        if short:
            stockout_bp += weight
        details.append({"scenario_id": scenario["scenario_id"], "demand_qty": demand,
                        "probability_bp": weight, "leftover_qty": left,
                        "shortage_qty": short, "cost_points": cost})
    expected_cost = Fraction(weighted_cost, 10000)
    return expected_cost, {
        "order_qty": order_qty, "available_qty": available,
        "expected_cost_points": rational(expected_cost), "cost_display": display(expected_cost),
        "expected_leftover_qty": rational(Fraction(weighted_left, 10000)),
        "expected_shortage_qty": rational(Fraction(weighted_short, 10000)),
        "stockout_probability_bp": stockout_bp,
        "worst_shortage_qty": max(row["shortage_qty"] for row in details),
        "scenario_details": details,
    }


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    age = (instant(as_of) - instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"], 3600):
        raise ValueError("Fresh inventory/scenario snapshot required")
    for field in ["declared_stock_usable", "distribution_complete", "mutually_exclusive",
                  "arrival_before_horizon", "no_other_receipts"]:
        if snapshot[field] is not True:
            raise ValueError("Explicit single-period declarations required")
    for field in ["part_id", "horizon_id", "quantity_unit"]:
        if snapshot[field] != policy[field]:
            raise ValueError("Part, period or quantity unit mismatch")
    if policy["quantity_unit"] != "piece" or policy["cost_unit"] != "cost_point":
        raise ValueError("Unsupported model units")
    stock = nonnegative_integer(snapshot["stock_on_hand"], 10**6)
    pack = positive_integer(policy["pack_qty"], 10**6)
    maximum = nonnegative_integer(policy["max_order_qty"], 10**6)
    if maximum % pack:
        raise ValueError("Maximum order must be a whole pack")
    count = maximum // pack + 1  # Includes zero order.
    if count > positive_integer(policy["max_candidates"], 21):
        raise ValueError("Candidate budget exceeded before enumeration")
    costs = [nonnegative_integer(policy[field], 10**6) for field in
             ["purchase_cost_per_unit", "leftover_cost_per_unit", "shortage_cost_per_unit"]]
    scenarios = snapshot["scenarios"]
    if not isinstance(scenarios, list) or not 1 <= len(scenarios) <= 20:
        raise ValueError("Expected 1..20 scenarios")
    seen, total_weight = set(), 0
    for row in scenarios:
        if not isinstance(row, dict) or set(row) != {"scenario_id", "demand_qty", "probability_bp"}:
            raise ValueError("Exact scenario fields required")
        key = identifier(row["scenario_id"])
        if key in seen:
            raise ValueError("Duplicate scenario identifier")
        seen.add(key)
        nonnegative_integer(row["demand_qty"], 10**6)
        total_weight += positive_integer(row["probability_bp"], 10000)
    if total_weight != 10000:
        raise ValueError("Probabilities must total exactly 10000 basis points")
    scenarios = sorted(scenarios, key=lambda row: row["scenario_id"])
    candidates, best_key, selected = [], None, None
    for quantity in range(0, maximum + 1, pack):
        expected_cost, candidate = evaluate(quantity, stock, scenarios, costs)
        key = (expected_cost, quantity)
        if best_key is None or key < best_key:
            best_key, selected = key, candidate
        candidates.append({field: candidate[field] for field in
                           ["order_qty", "expected_cost_points", "cost_display", "stockout_probability_bp"]})
    return {
        "source": "spare-order-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"], "part_id": policy["part_id"],
        "horizon_id": policy["horizon_id"], "status": "order_candidate",
        "cost_unit": "cost_point", "quantity_unit": "piece", "candidate_count": count,
        "selected": selected, "candidates": candidates,
        "optimal_within_model": True, "optimality_scope": "finite_single_period_expected_cost",
        "forecast_validated": False, "service_level_guaranteed": False,
        "execution_actions_executed": False,
    }


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read part, single period, pack increments, costs and finite candidate budget",
    "lookup_scenarios": "Read synthetic usable stock and mutually exclusive demand scenarios with basis-point weights",
    "compare_orders": "Enumerate whole-pack orders; minimize exact expected cost and report leftover, shortage and stockout risk",
}

def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"review_id": {"type": "string"}},
                            "required": ["review_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, review_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"review_id": review_id}:
        raise ValueError("Invalid tool or review argument")
    validate_scope(snapshot, POLICY, review_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_scenarios":
        return [snapshot]
    return [assess(snapshot, POLICY, as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
