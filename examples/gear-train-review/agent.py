"""Exact signed speed propagation for a bounded external fixed-axis shaft chain."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {"source": "gear-train-policy-demo-01", "review_id": "GEAR-DEMO-A",
          "issued_at": "2026-12-27T12:00:00Z", "max_age_seconds": 300,
          "train_id": "TRAIN-01", "input_shaft": "A", "output_shaft": "C",
          "output_min_rpm": 90, "output_max_rpm": 110}
TRAIN_PATH = Path(__file__).with_name("train_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(TRAIN_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})", value) is None:
        raise ValueError("ISO timestamp with offset and at most microsecond precision required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, review_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["review_id"] != review_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")



def bounded(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("Strict bounded integer required")
    return value


def identifier(value):
    if not isinstance(value, str) or re.fullmatch(r"[A-Z][A-Z0-9_-]{0,19}", value) is None:
        raise ValueError("Bounded identifier required")
    return value


def ratio(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def direction(value):
    return "positive" if value > 0 else "negative" if value < 0 else "stopped"


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    age = instant(as_of) - instant(snapshot["issued_at"])
    max_age = bounded(policy["max_age_seconds"], 1, 3600)
    if age.days * 86400000000 + age.seconds * 1000000 + age.microseconds > max_age * 1000000:
        raise ValueError("Fresh train snapshot required")
    if snapshot["train_id"] != policy["train_id"] or snapshot["speed_unit"] != "rpm":
        raise ValueError("Train or speed unit mismatch")
    for key in ("fixed_axes", "parallel_axes", "rigid_same_shaft", "declared_complete"):
        if snapshot[key] is not True:
            raise ValueError("Explicit ordinary-train declarations required")
    if snapshot["direction_convention"] != "common_axis_view":
        raise ValueError("A common viewing direction is required")
    gears, stages = snapshot["gears"], snapshot["stages"]
    if not isinstance(gears, list) or not 2 <= len(gears) <= 8:
        raise ValueError("Two to eight gear definitions required")
    if not isinstance(stages, list) or not 1 <= len(stages) <= 4:
        raise ValueError("One to four ordered external meshes required")
    by_id = {}
    for gear in gears:
        if not isinstance(gear, dict) or set(gear) != {"id", "shaft", "teeth", "module_um"}:
            raise ValueError("Exact gear fields required")
        key = identifier(gear["id"])
        if key in by_id:
            raise ValueError("Duplicate gear identity")
        identifier(gear["shaft"])
        bounded(gear["teeth"], 1, 1000)
        bounded(gear["module_um"], 1, 100000)
        by_id[key] = gear
    current = identifier(policy["input_shaft"])
    output = identifier(policy["output_shaft"])
    if current == output:
        raise ValueError("Distinct input/output shafts required")
    speed = Fraction(bounded(snapshot["input_speed_rpm"], -100000, 100000))
    original = speed
    visited, used = {current}, set()
    total_ratio = Fraction(1)
    trace = []
    for index, stage in enumerate(stages, 1):
        if not isinstance(stage, dict) or set(stage) != {"driver", "driven", "mesh"}:
            raise ValueError("Exact stage fields required")
        if stage["mesh"] != "external_spur":
            raise ValueError("Only external spur meshes supported")
        driver_id, driven_id = identifier(stage["driver"]), identifier(stage["driven"])
        driver, driven = by_id[driver_id], by_id[driven_id]
        if driver["shaft"] != current or driven["shaft"] in visited:
            raise ValueError("Ordered connected acyclic shaft chain required")
        if driver["module_um"] != driven["module_um"]:
            raise ValueError("Paired module mismatch")
        factor = Fraction(-driver["teeth"], driven["teeth"])
        before = speed
        speed *= factor
        total_ratio *= factor
        trace.append({"stage": index, "driver": driver_id, "driven": driven_id,
                      "input_shaft": current, "output_shaft": driven["shaft"],
                      "driver_teeth": driver["teeth"], "driven_teeth": driven["teeth"],
                      "stage_speed_ratio": ratio(factor), "input_rpm": ratio(before),
                      "output_rpm": ratio(speed), "direction": direction(speed),
                      "cumulative_speed_ratio": ratio(total_ratio)})
        used.update((driver_id, driven_id))
        current = driven["shaft"]
        visited.add(current)
    if current != output or used != set(by_id):
        raise ValueError("Terminal shaft or declared gear coverage mismatch")
    low = bounded(policy["output_min_rpm"], -100000, 100000)
    high = bounded(policy["output_max_rpm"], -100000, 100000)
    if low > high:
        raise ValueError("Ordered signed demo band required")
    status = "below_demo_band" if speed < low else "above_demo_band" if speed > high else "within_demo_band"
    return {"source": "gear-train-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
            "review_id": policy["review_id"], "train_id": policy["train_id"],
            "input_rpm": ratio(original), "output_rpm": ratio(speed),
            "output_direction": direction(speed), "output_over_input_ratio": ratio(total_ratio),
            "ratio_definition": "output speed divided by input speed; kinematic factor even at zero input",
            "stages": trace, "used_gears": sorted(used), "mesh_count": len(stages),
            "signed_demo_band_rpm": {"minimum": low, "maximum": high}, "status": status,
            "drive_updated": False, "hardware_certified": False, "execution_actions_executed": False}


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read fixed train, input/output shafts, freshness and signed demo band",
    "lookup_train": "Read bounded synthetic gear/shaft definitions and ordered external meshes",
    "compute_speeds": "Propagate exact signed tooth ratios with chain/coverage checks and per-stage evidence"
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
    if name == "lookup_train":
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
