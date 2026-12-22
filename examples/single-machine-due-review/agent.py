"""EDD single-machine maximum-lateness report; no dispatch or due-date edits."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

POLICY={"source":"single-due-policy-demo-01","review_id":"DUE-DEMO-A",
        "issued_at":"2026-12-22T12:00:00Z","max_age_seconds":60,
        "machine_id":"MACHINE-01","plan_start":"2026-12-22T12:10:00Z"}
JOBS_PATH=Path(__file__).with_name("jobs_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(JOBS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value




def bounded(value,minimum,maximum):
    if type(value) is not int or not minimum<=value<=maximum:
        raise ValueError("Strict bounded integer required")
    return value


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["review_id"],as_of)
    cutoff=instant(as_of)
    age=cutoff-instant(snapshot["issued_at"])
    age_us=(age.days*86400+age.seconds)*1000000+age.microseconds
    if age_us>positive_integer(policy["max_age_seconds"],3600)*1000000:
        raise ValueError("Fresh jobs snapshot required")
    origin=instant(policy["plan_start"])
    if snapshot["machine_id"]!=policy["machine_id"] or instant(snapshot["plan_start"])!=origin:
        raise ValueError("Machine or plan origin mismatch")
    if cutoff>origin:raise ValueError("Review must precede or equal unstarted plan")
    if snapshot["time_unit"]!="s":raise ValueError("Seconds required")
    for key in ("single_machine","all_available_at_start","no_setup_time","no_interruptions","declared_complete"):
        if snapshot[key] is not True:raise ValueError("Explicit single-machine model declarations required")
    jobs=snapshot["jobs"]
    if not isinstance(jobs,list) or not 1<=len(jobs)<=12:raise ValueError("1..12 jobs required")
    seen=set()
    for job in jobs:
        if not isinstance(job,dict) or set(job)!={"job_id","duration_s","due_after_start_s"}:
            raise ValueError("Exact job fields required")
        key=job["job_id"]
        if not isinstance(key,str) or re.fullmatch(r"JOB-[A-Z]{1,8}",key) is None or key in seen:
            raise ValueError("Unique bounded job ID required")
        seen.add(key)
        bounded(job["duration_s"],1,7200)
        bounded(job["due_after_start_s"],0,86400)
    ordered=sorted(jobs,key=lambda job:(job["due_after_start_s"],job["job_id"]))
    elapsed=0
    timeline=[]
    for job in ordered:
        begin=elapsed
        elapsed+=job["duration_s"]
        late=elapsed-job["due_after_start_s"]
        timeline.append({"job_id":job["job_id"],"start_offset_s":begin,
                         "completion_offset_s":elapsed,"due_after_start_s":job["due_after_start_s"],
                         "lateness_s":late,"tardiness_s":max(0,late)})
    worst=max(item["lateness_s"] for item in timeline)
    return {"source":"single-due-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"machine_id":policy["machine_id"],
            "plan_start":origin.isoformat(),"timeline":timeline,
            "makespan_s":elapsed,"max_lateness_s":worst,"max_tardiness_s":max(0,worst),
            "all_due_met":worst<=0,"objective":"minimize maximum signed completion-minus-due",
            "optimality_scope":"single machine; all available at origin; nonpreemptive; no setup/downtime",
            "tie_break":"job_id ascending for equal due offset",
            "production_released":False,"jobs_dispatched":False,"execution_actions_executed":False}


TOOL_DESCRIPTIONS={
 "lookup_policy":"Read machine and fixed planning origin for maximum-lateness review",
 "lookup_jobs":"Read synthetic ready jobs, positive durations, due offsets and model declarations",
 "compute_sequence":"Build earliest-due-date sequence and exact completion/lateness evidence under fixed assumptions"
}

def tools():
    return [{"type":"function","function":{"name":name,"description":description,
             "parameters":{"type":"object","properties":{"review_id":{"type":"string"}},
                           "required":["review_id"],"additionalProperties":False}}}
            for name,description in TOOL_DESCRIPTIONS.items()]

def execute(name,arguments,review_id,as_of,snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments!={"review_id":review_id}:
        raise ValueError("Invalid tool or review argument")
    validate_scope(snapshot,POLICY,review_id,as_of)
    if name=="lookup_policy":return [POLICY]
    if name=="lookup_jobs":return [snapshot]
    return [assess(snapshot,POLICY,as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
