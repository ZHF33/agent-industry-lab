"""Bounded two-product integer mix; no dispatch, allocation or business writes."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

POLICY = {
    "source": "product-mix-policy-demo-01", "review_id": "MIX-DEMO-A",
    "issued_at": "2026-12-12T12:30:00Z", "max_age_seconds": 60,
    "horizon_id": "PERIOD-01", "product_ids": ["SKU-A", "SKU-B"],
    "resource_units": {"machine_minutes": "min", "material_units": "piece"},
    "quantity_unit": "piece", "value_unit": "contribution_point",
    "model": "two_products_linear_integer_no_setup", "max_combinations": 441,
}
PRODUCTS_PATH = Path(__file__).with_name("products_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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
        raise ValueError("Bounded ASCII product identifier required")
    return value


def nonnegative_integer(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("Expected bounded nonnegative integer")
    return value


def summarize_mix(quantities, products, capacities):
    """Pure calculation after validation; no data mutation or external effects."""
    usage = {resource: sum(qty * row["usage_per_unit"][resource]
                          for qty, row in zip(quantities, products))
             for resource in capacities}
    value = sum(qty * row["contribution_per_unit"] for qty, row in zip(quantities, products))
    return {
        "quantities": {row["product_id"]: qty for qty, row in zip(quantities, products)},
        "contribution_points": value, "resource_usage": usage,
        "resource_remaining": {resource: capacities[resource] - usage[resource] for resource in capacities},
        "resource_deficit": {resource: max(usage[resource] - capacities[resource], 0) for resource in capacities},
        "feasible": all(usage[resource] <= capacities[resource] for resource in capacities),
    }


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    age = (instant(as_of) - instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"], 3600):
        raise ValueError("Fresh capacity/product snapshot required")
    for key in ["declared_complete", "capacity_dedicated", "all_inputs_ready", "no_setup_losses"]:
        if snapshot[key] is not True:
            raise ValueError("Explicit linear capacity declarations required")
    if snapshot["horizon_id"] != policy["horizon_id"] or snapshot["quantity_unit"] != "piece" or policy["quantity_unit"] != "piece":
        raise ValueError("Horizon or quantity unit mismatch")
    if snapshot["resource_units"] != policy["resource_units"] or policy["value_unit"] != "contribution_point" or policy["model"] != "two_products_linear_integer_no_setup":
        raise ValueError("Unsupported model or resource units")
    capacities = snapshot["capacities"]
    if not isinstance(capacities, dict) or set(capacities) != set(policy["resource_units"]):
        raise ValueError("Exact resource capacities required")
    for capacity in capacities.values():
        nonnegative_integer(capacity, 10000)
    products = snapshot["products"]
    if not isinstance(products, list) or len(products) != 2:
        raise ValueError("Exactly two products required")
    seen, count = set(), 1
    for row in products:
        if not isinstance(row, dict) or set(row) != {"product_id", "min_qty", "max_qty", "usage_per_unit", "contribution_per_unit"}:
            raise ValueError("Exact product fields required")
        key = identifier(row["product_id"])
        if key in seen:
            raise ValueError("Duplicate product identifier")
        seen.add(key)
        low = nonnegative_integer(row["min_qty"], 20)
        high = nonnegative_integer(row["max_qty"], 20)
        if low > high:
            raise ValueError("Minimum exceeds maximum quantity")
        count *= high - low + 1
        nonnegative_integer(row["contribution_per_unit"], 10**6)
        usage = row["usage_per_unit"]
        if not isinstance(usage, dict) or set(usage) != set(capacities):
            raise ValueError("Exact per-unit resource fields required")
        for value in usage.values():
            positive_integer(value, 1000)
    if seen != set(policy["product_ids"]):
        raise ValueError("Product scope mismatch")
    if count > positive_integer(policy["max_combinations"], 441):
        raise ValueError("Combination budget exceeded before enumeration")
    products = sorted(products, key=lambda row: row["product_id"])
    minimum = summarize_mix(tuple(row["min_qty"] for row in products), products, capacities)
    ranges = [range(row["min_qty"], row["max_qty"] + 1) for row in products]
    selected, best_key, examined, feasible_count = None, None, 0, 0
    for quantities in product(*ranges):
        candidate = summarize_mix(quantities, products, capacities)
        examined += 1
        if not candidate["feasible"]:
            continue
        feasible_count += 1
        key = (-candidate["contribution_points"], sum(quantities), quantities)
        if best_key is None or key < best_key:
            best_key, selected = key, candidate
    if examined != count:
        raise RuntimeError("Incomplete combination enumeration")
    return {
        "source": "product-mix-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"], "horizon_id": policy["horizon_id"],
        "status": "mix_candidate" if selected is not None else "no_feasible_mix",
        "quantity_unit": "piece", "value_unit": "contribution_point",
        "resource_units": policy["resource_units"], "examined_combinations": examined,
        "feasible_combinations": feasible_count, "selected": selected,
        "minimum_mix": minimum, "optimal_within_model": selected is not None,
        "optimality_scope": policy["model"], "execution_actions_executed": False,
    }


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read two-product scope, integer model, resource units and finite search budget",
    "lookup_products": "Read synthetic product bounds, per-unit resource use, contribution points and dedicated capacities",
    "optimize_mix": "Enumerate bounded integer production mixes; maximize contribution within both resources or report no feasible mix",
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
    if name == "lookup_products":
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
