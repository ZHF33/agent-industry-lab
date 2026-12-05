"""Shaft/hole drawing-limit propagation; no inspection release or equipment writes."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

POLICY = {
    "source": "fit-policy-demo-01", "assembly_id": "FIT-DEMO-A",
    "issued_at": "2026-12-05T12:30:00Z", "max_age_seconds": 60,
    "drawing_revision": "R1", "dimension_unit": "um",
    "target_clearance_um": {"lower": 5, "upper": 25},
    "max_fits": 12,
}
FITS_PATH = Path(__file__).with_name("fits_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(FITS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, assembly_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["assembly_id"] != assembly_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value




def identifier(value):
    if not isinstance(value,str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}",value) is None:
        raise ValueError("Bounded ASCII fit identifier required")
    return value



def interval(value, lower=1, upper=1000000):
    if not isinstance(value, dict) or set(value) != {"lower", "upper"}:
        raise ValueError("Exact interval fields required")
    a, b = value["lower"], value["upper"]
    if type(a) is not int or type(b) is not int or not lower <= a <= b <= upper:
        raise ValueError("Ordered bounded integer limits required")
    return a, b


def subtract_intervals(left, right):
    a, b = interval(left)
    c, d = interval(right)
    return a - d, b - c


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["assembly_id"], as_of)
    age = (instant(as_of) - instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"], 3600) or snapshot["declared_complete"] is not True:
        raise ValueError("Fresh declared-complete drawing snapshot required")
    if snapshot["dimension_unit"] != "um" or policy["dimension_unit"] != "um":
        raise ValueError("Integer micrometre dimensions required")
    target_low, target_high = interval(policy["target_clearance_um"], -1000000, 1000000)
    fits = snapshot["fits"]
    if not isinstance(fits, list) or not 1 <= len(fits) <= positive_integer(policy["max_fits"], 12):
        raise ValueError("Expected 1..12 fit records")
    rows, seen = [], set()
    for item in fits:
        if not isinstance(item, dict) or set(item) != {"fit_id", "drawing_revision", "hole_um", "shaft_um"}:
            raise ValueError("Exact fit fields required")
        fit_id = identifier(item["fit_id"])
        if fit_id in seen:
            raise ValueError("Duplicate fit identifier")
        seen.add(fit_id)
        if item["drawing_revision"] != policy["drawing_revision"]:
            raise ValueError("Drawing revision mismatch")
        low, high = subtract_intervals(item["hole_um"], item["shaft_um"])
        if target_low <= low and high <= target_high:
            status = "within_target"
        elif high < target_low:
            status = "below_target"
        elif low > target_high:
            status = "above_target"
        else:
            status = "overlaps_target"
        sign = ("always_positive" if low > 0 else "always_negative" if high < 0
                else "zero_only" if low == high == 0 else "includes_zero")
        rows.append({
            "fit_id": fit_id, "drawing_revision": item["drawing_revision"],
            "hole_um": item["hole_um"], "shaft_um": item["shaft_um"],
            "clearance_um": {"lower": low, "upper": high},
            "target_clearance_um": policy["target_clearance_um"],
            "status": status, "gap_sign": sign,
        })
    rows.sort(key=lambda row: row["fit_id"])
    return {
        "source": "fit-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "assembly_id": policy["assembly_id"], "method": "closed_integer_interval_subtraction",
        "basis": "drawing_limits_not_measured_parts", "fits": rows,
        "counts": {name: sum(row["status"] == name for row in rows)
                   for name in ["within_target", "below_target", "above_target", "overlaps_target"]},
        "pairing_model": "all_combinations_enclosure", "probability_estimated": False,
        "execution_actions_executed": False,
    }

TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read target clearance, revision, unit and bounded review rules",
    "lookup_fits": "Read synthetic paired hole/shaft drawing limit records",
    "assess_fits": "Propagate worst-case clearance intervals; classify target containment, separation or overlap",
}

def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"assembly_id": {"type": "string"}},
                            "required": ["assembly_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, assembly_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"assembly_id": assembly_id}:
        raise ValueError("Invalid tool or assembly argument")
    validate_scope(snapshot, POLICY, assembly_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_fits":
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
