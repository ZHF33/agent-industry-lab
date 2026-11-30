"""Validate a synthetic JSON object; no model, network or business actions."""
import json
import re
from pathlib import Path

PATH = Path(__file__).with_name("day035_ticket.json")

def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate object key")
        value[key] = item
    return value

def reject_constant(text):
    raise ValueError("Non-finite JSON constant rejected")

def validate(text):
    if not isinstance(text, str) or len(text) > 8000:
        raise ValueError("Expected bounded JSON text")
    value = json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)
    if type(value) is not dict or set(value) != {"plan_id", "job_count", "ready"}:
        raise ValueError("Expected exact object fields")
    if not isinstance(value["plan_id"], str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}",value["plan_id"]) is None:
        raise ValueError("Invalid plan identifier")
    if type(value["job_count"]) is not int or not 1 <= value["job_count"] <= 8:
        raise ValueError("Expected integer job count from 1 to 8")
    if type(value["ready"]) is not bool:
        raise ValueError("Expected boolean ready flag")
    return value

def main():
    try:
        source = PATH.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise SystemExit(f"Input unavailable: {error}") from error
    cases = [
        ("valid", source),
        ("missing", '{"plan_id":"PLAN-DEMO-A","ready":false}'),
        ("boolean_count", '{"plan_id":"PLAN-DEMO-A","job_count":true,"ready":false}'),
        ("duplicate_key", '{"plan_id":"PLAN-DEMO-A","job_count":3,"ready":false,"ready":true}'),
        ("non_object", '[]'),
        ("extra_field", '{"plan_id":"PLAN-DEMO-A","job_count":3,"ready":false,"admin":true}'),
    ]
    for label, text in cases:
        try:
            value = validate(text)
        except (ValueError, RecursionError):
            print(f"{label}: rejected")
        else:
            print(f'{label}: accepted jobs={value["job_count"]} ready={value["ready"]}')

if __name__ == "__main__":
    main()
