"""Review supplier lead-time dates on a bounded synthetic plant calendar."""
import json
import os
import re
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

POLICY = {"source":"workday-policy-demo-01","order_id":"ORDER-DEMO-A",
          "issued_at":"2026-11-28T12:30:00Z","lead_workdays":3,"count_start":False,
          "max_scan_days":31,"max_age_seconds":60}
CALENDAR_PATH=Path(__file__).with_name("order_calendar.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(CALENDAR_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, order_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["order_id"] != order_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value


def local_date(value):
    if not isinstance(value,str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",value) is None:
        raise ValueError("Expected YYYY-MM-DD local date")
    parsed=date.fromisoformat(value)
    if not 2000 <= parsed.year <= 2100:
        raise ValueError("Date outside supported year range")
    return parsed


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["order_id"],as_of)
    age=(instant(as_of)-instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"],3600) or snapshot["declared_complete"] is not True:
        raise ValueError("Fresh complete order/calendar snapshot required")
    lead=policy["lead_workdays"]
    if type(lead) is not int or not 0 <= lead <= 20 or policy["count_start"] is not False:
        raise ValueError("Expected 0..20 workdays with excluded start date")
    budget=positive_integer(policy["max_scan_days"],62)
    start=local_date(snapshot["release_date"])
    calendar=snapshot["calendar"]
    if not isinstance(calendar,dict) or set(calendar)!={"source","from","through","weekdays","overrides"}:
        raise ValueError("Invalid calendar fields")
    left,right=local_date(calendar["from"]),local_date(calendar["through"])
    if not left <= start <= right or (right-left).days > 366:
        raise ValueError("Calendar must cover start and span at most 366 days")
    weekdays=calendar["weekdays"]
    if not isinstance(weekdays,list) or not 1 <= len(weekdays) <= 7:
        raise ValueError("Expected nonempty weekday list")
    if any(type(day) is not int or not 0 <= day <= 6 for day in weekdays) or len(set(weekdays))!=len(weekdays):
        raise ValueError("Distinct weekday numbers 0..6 required")
    overrides=calendar["overrides"]
    if not isinstance(overrides,dict) or len(overrides)>64:
        raise ValueError("At most 64 explicit calendar overrides")
    for day,working in overrides.items():
        if not left <= local_date(day) <= right or type(working) is not bool:
            raise ValueError("Overrides require in-coverage dates and boolean values")
    trace,counted,due,reason=[],0,None,None
    if lead==0:
        due=start.isoformat()
    else:
        for offset in range(1,budget+1):
            current=start+timedelta(days=offset)
            if current>right:
                reason="calendar_coverage_exhausted"
                break
            key=current.isoformat()
            working=overrides[key] if key in overrides else current.weekday() in weekdays
            counted+=int(working)
            trace.append({"date":key,"weekday":current.weekday(),"working":working,
                          "basis":"override" if key in overrides else "weekly_rule","counted":counted})
            if counted==lead:
                due=key
                break
        if due is None and reason is None:
            reason="scan_budget_exhausted"
    return {"source":"workday-result-demo-01",
            "inputs":[snapshot["source"],calendar["source"],policy["source"]],
            "order_id":policy["order_id"],"release_date":start.isoformat(),"lead_workdays":lead,
            "count_start":False,"due_date":due,"status":"date_proposal" if due is not None else "unknown_due_date",
            "unknown_reason":reason,"counted_workdays":counted,"trace":trace,
            "order_actions_executed":False}


TOOL_DESCRIPTIONS={
    "lookup_policy":"Read lead-time workday count, excluded start and finite scan/freshness budgets",
    "lookup_calendar":"Read synthetic order anchor date and explicit bounded plant working calendar",
    "calculate_due":"Count declared workdays with explicit overrides, or report unknown when coverage/budget ends",
}

def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}},
                            "required": ["order_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, order_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"order_id": order_id}:
        raise ValueError("Invalid tool or order argument")
    validate_scope(snapshot, POLICY, order_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_calendar":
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
