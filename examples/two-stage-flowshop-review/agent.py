"""Exact small permutation flowshop review; no dispatch or machine reservation."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from itertools import permutations
from math import factorial
from pathlib import Path

POLICY = {
    "source": "flowshop-policy-demo-01", "review_id": "FLOW-DEMO-A",
    "issued_at": "2026-12-09T12:30:00Z", "max_age_seconds": 60,
    "stage_machines": {"STAGE-A": "MC-A", "STAGE-B": "MC-B"},
    "time_unit": "s", "model": "two_stage_permutation_all_ready_no_setup",
    "max_orders": 5040,
}
JOBS_PATH = Path(__file__).with_name("jobs_snapshot.json")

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
    if not isinstance(value,str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}",value) is None:
        raise ValueError("Bounded ASCII job identifier required")
    return value



def simulate(order):
    """Earliest schedule for a validated common job order on two dedicated stages."""
    end_a = end_b = 0
    timeline = []
    for job in order:
        start_a = end_a
        end_a = start_a + job["stage_a_s"]
        start_b = max(end_a, end_b)
        end_b = start_b + job["stage_b_s"]
        timeline.append({"job_id": job["job_id"],
                         "stage_a": {"start_s": start_a, "end_s": end_a},
                         "stage_b": {"start_s": start_b, "end_s": end_b}})
    return end_b, timeline


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    age = (instant(as_of) - instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"], 3600):
        raise ValueError("Fresh job snapshot required")
    for key in ["declared_complete", "all_jobs_ready", "nonpreemptive",
                "infinite_interstage_buffer", "zero_transfer_time"]:
        if snapshot[key] is not True:
            raise ValueError("Explicit permutation flowshop declarations required")
    if snapshot["time_unit"] != "s" or policy["time_unit"] != "s" or policy["model"] != "two_stage_permutation_all_ready_no_setup":
        raise ValueError("Unsupported flowshop model or time unit")
    stages = snapshot["stages"]
    if not isinstance(stages, list) or len(stages) != 2:
        raise ValueError("Two dedicated stages required")
    found = {}
    for stage in stages:
        if not isinstance(stage, dict) or set(stage) != {"stage_id", "machine_id", "available"}:
            raise ValueError("Exact stage fields required")
        stage_id = identifier(stage["stage_id"])
        if stage_id in found or stage["available"] is not True:
            raise ValueError("Distinct available stages required")
        found[stage_id] = identifier(stage["machine_id"])
    if found != policy["stage_machines"]:
        raise ValueError("Dedicated stage/machine scope mismatch")
    jobs = snapshot["jobs"]
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 7:
        raise ValueError("Expected 1..7 jobs")
    seen = set()
    for job in jobs:
        if not isinstance(job, dict) or set(job) != {"job_id", "stage_a_s", "stage_b_s"}:
            raise ValueError("Exact job fields required")
        job_id = identifier(job["job_id"])
        if job_id in seen:
            raise ValueError("Duplicate job identifier")
        seen.add(job_id)
        positive_integer(job["stage_a_s"], 3600)
        positive_integer(job["stage_b_s"], 3600)
    count = factorial(len(jobs))
    if count > positive_integer(policy["max_orders"], 5040):
        raise ValueError("Order budget exceeded before search")
    jobs = sorted(jobs, key=lambda job: job["job_id"])
    best_key, best_timeline, examined = None, None, 0
    for order in permutations(jobs):
        makespan, timeline = simulate(order)
        key = (makespan, tuple(job["job_id"] for job in order))
        if best_key is None or key < best_key:
            best_key, best_timeline = key, timeline
        examined += 1
    if examined != count:
        raise RuntimeError("Incomplete order enumeration")
    total_a = sum(job["stage_a_s"] for job in jobs)
    total_b = sum(job["stage_b_s"] for job in jobs)
    lower = max(total_a + min(job["stage_b_s"] for job in jobs),
                min(job["stage_a_s"] for job in jobs) + total_b,
                max(job["stage_a_s"] + job["stage_b_s"] for job in jobs))
    return {
        "source": "flowshop-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"], "status": "schedule_candidate",
        "job_order": list(best_key[1]), "makespan_s": best_key[0], "lower_bound_s": lower,
        "gap_to_lower_bound_s": best_key[0] - lower, "enumerated_orders": examined,
        "optimal_within_model": True, "optimality_scope": policy["model"],
        "timeline": best_timeline,
        "idle_within_horizon_s": {"STAGE-A": best_key[0] - total_a, "STAGE-B": best_key[0] - total_b},
        "execution_actions_executed": False,
    }

TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read dedicated A-then-B stages, common-order assumptions and finite search budget",
    "lookup_jobs": "Read synthetic ready jobs and the two operation durations for each job",
    "optimize_order": "Enumerate bounded common job orders; report exact makespan, lower bound and earliest relative timeline",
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
    if name == "lookup_jobs":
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
