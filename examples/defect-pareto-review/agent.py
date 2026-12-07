"""Bounded defect-frequency Pareto review; no causal diagnosis or production writes."""
import json
import os
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from itertools import groupby
from pathlib import Path

POLICY = {
    "source": "pareto-policy-demo-01", "review_id": "PARETO-DEMO-A",
    "issued_at": "2026-12-07T12:30:00Z", "max_age_seconds": 60,
    "line_id": "LINE-DEMO-A", "product_id": "PRODUCT-DEMO-A",
    "period_start": "2026-12-07T11:30:00Z", "period_end": "2026-12-07T12:30:00Z",
    "category_ids": ["DEF-A", "DEF-B", "DEF-C", "DEF-D", "DEF-E"],
    "target_share": {"numerator": 4, "denominator": 5},
}
DEFECTS_PATH = Path(__file__).with_name("defects_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(DEFECTS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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




def bounded_integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Bounded strict integer required")
    return value


def ratio_record(value):
    if value is None:
        return None
    return {"numerator": value.numerator, "denominator": value.denominator}


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    age = (instant(as_of) - instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"], 3600):
        raise ValueError("Fresh defect snapshot required")
    for name in ["declared_complete", "exclusive_primary_category"]:
        if snapshot[name] is not True:
            raise ValueError("Complete exclusive-primary-category declarations required")
    for name in ["line_id", "product_id", "period_start", "period_end"]:
        if snapshot[name] != policy[name]:
            raise ValueError("Line/product/period scope mismatch")
    if not instant(policy["period_start"]) < instant(policy["period_end"]) <= instant(snapshot["issued_at"]):
        raise ValueError("Completed nonempty period required")
    inspected = bounded_integer(snapshot["inspected_units"], 0, 1000000)
    rejected = bounded_integer(snapshot["rejected_units"], 0, inspected)
    counts = snapshot["counts"]
    if not isinstance(counts, list) or not 1 <= len(counts) <= 12:
        raise ValueError("Bounded category counts required")
    seen, rows = set(), []
    for item in counts:
        if not isinstance(item, dict) or set(item) != {"category_id", "count"}:
            raise ValueError("Exact category fields required")
        category = item["category_id"]
        if not isinstance(category, str) or category not in policy["category_ids"] or category in seen:
            raise ValueError("Known distinct category identifiers required")
        seen.add(category)
        rows.append({"category_id": category, "count": bounded_integer(item["count"], 0, 1000000)})
    if seen != set(policy["category_ids"]):
        raise ValueError("Every fixed category must be reported, including zeros")
    if sum(item["count"] for item in rows) != rejected:
        raise ValueError("Exclusive primary-category counts must reconcile with rejected units")
    numerator = positive_integer(policy["target_share"]["numerator"], 1000)
    denominator = positive_integer(policy["target_share"]["denominator"], 1000)
    if numerator > denominator:
        raise ValueError("Coverage target must be within (0,1]")
    rows.sort(key=lambda item: (-item["count"], item["category_id"]))
    cumulative, selected_count, selected_ids, groups = 0, 0, [], []
    for count, members in groupby(rows, key=lambda item: item["count"]):
        ids = [item["category_id"] for item in members]
        group_count = count * len(ids)
        selected = count > 0 and rejected > 0 and cumulative * denominator < rejected * numerator
        cumulative += group_count
        if selected:
            selected_count += group_count
            selected_ids.extend(ids)
        groups.append({"count_per_category": count, "category_ids": ids,
                       "group_count": group_count, "cumulative_count": cumulative,
                       "cumulative_share": ratio_record(Fraction(cumulative, rejected) if rejected else None),
                       "selected": selected})
    if cumulative != rejected:
        raise RuntimeError("Cumulative count reconciliation failed")
    return {
        "source": "pareto-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"],
        "status": "no_inspections" if inspected == 0 else "no_rejects" if rejected == 0 else "calculated",
        "inspected_units": inspected, "rejected_units": rejected,
        "reject_rate": ratio_record(Fraction(rejected, inspected) if inspected else None),
        "target_share": ratio_record(Fraction(numerator, denominator)), "groups": groups,
        "selected_category_ids": selected_ids, "selected_rejected_units": selected_count,
        "selected_share": ratio_record(Fraction(selected_count, rejected) if rejected else None),
        "tie_policy": "include_entire_equal_count_group", "ranking_basis": "frequency_not_severity_or_causality",
        "execution_actions_executed": False,
    }

TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read fixed line/product/period, exclusive category set, target and inclusive-tie rule",
    "lookup_defects": "Read synthetic exclusive primary-defect category counts and inspected/rejected totals",
    "build_pareto": "Reconcile counts, group equal frequencies, accumulate coverage and retain whole threshold tie groups",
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
    if name == "lookup_defects":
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
