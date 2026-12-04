"""Bounded exact two-identical-machine load balancing; no dispatch or control."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

POLICY={"source":"two-machine-policy-demo-01","plan_id":"PLAN-DEMO-A",
        "issued_at":"2026-12-04T12:30:00Z","max_age_seconds":60,
        "machine_ids":["MC-A","MC-B"],"duration_unit":"s",
        "model":"two_identical_all_ready_no_setup_v1","max_partitions":2048}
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
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, plan_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["plan_id"] != plan_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value




def identifier(value):
    if not isinstance(value,str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}",value) is None:
        raise ValueError("Bounded ASCII job identifier required")
    return value



def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["plan_id"],as_of)
    age=(instant(as_of)-instant(snapshot["issued_at"])).total_seconds()
    if age>positive_integer(policy["max_age_seconds"],3600) or snapshot["declared_complete"] is not True:
        raise ValueError("Fresh declared-complete job snapshot required")
    if policy["duration_unit"]!="s" or policy["model"]!="two_identical_all_ready_no_setup_v1":
        raise ValueError("Unsupported scheduling model or duration unit")
    if snapshot["all_jobs_ready"] is not True or snapshot["identical_machines"] is not True:
        raise ValueError("Explicit ready/identical-machine declarations required")
    machines=snapshot["machines"]
    if not isinstance(machines,list) or len(machines)!=2:
        raise ValueError("Exactly two available machines required")
    ids=[]
    for machine in machines:
        if not isinstance(machine,dict) or set(machine)!={"machine_id","available"}:
            raise ValueError("Exact machine fields required")
        ids.append(identifier(machine["machine_id"]))
        if machine["available"] is not True:
            raise ValueError("Both machines must be available for this model")
    if sorted(ids)!=policy["machine_ids"]:
        raise ValueError("Machine identifiers must match the fixed distinct pair")
    jobs=snapshot["jobs"]
    if not isinstance(jobs,list) or not 2<=len(jobs)<=12:
        raise ValueError("Expected 2..12 indivisible jobs")
    seen=set()
    for job in jobs:
        if not isinstance(job,dict) or set(job)!={"job_id","duration_s"}:
            raise ValueError("Exact job fields required")
        key=identifier(job["job_id"])
        if key in seen:
            raise ValueError("Duplicate job identifier")
        seen.add(key)
        positive_integer(job["duration_s"],3600)
    jobs=sorted(jobs,key=lambda job:job["job_id"])
    count=1<<(len(jobs)-1)
    if count>positive_integer(policy["max_partitions"],2048):
        raise ValueError("Partition budget exceeded before search")
    total=sum(job["duration_s"] for job in jobs)
    best_key=None; best_a=None
    # Anchor the smallest job on the first interchangeable machine.
    for mask in range(count):
        assigned=[jobs[0]]+[jobs[i] for i in range(1,len(jobs)) if mask & (1<<(i-1))]
        load=sum(job["duration_s"] for job in assigned)
        job_ids=tuple(job["job_id"] for job in assigned)
        key=(max(load,total-load),job_ids)
        if best_key is None or key<best_key:
            best_key,best_a=key,job_ids
    assignments=[]
    for machine_id,first in zip(policy["machine_ids"],[True,False]):
        selected=[job for job in jobs if (job["job_id"] in best_a)==first]
        elapsed=0; schedule=[]
        for job in selected:
            finish=elapsed+job["duration_s"]
            schedule.append({"job_id":job["job_id"],"start_offset_s":elapsed,"end_offset_s":finish})
            elapsed=finish
        assignments.append({"machine_id":machine_id,"load_s":elapsed,"schedule":schedule})
    lower=max(max(job["duration_s"] for job in jobs),(total+1)//2)
    return {"source":"two-machine-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "plan_id":policy["plan_id"],"status":"schedule_candidate",
            "total_work_s":total,"makespan_s":best_key[0],"lower_bound_s":lower,
            "gap_to_lower_bound_s":best_key[0]-lower,"enumerated_partitions":count,
            "method":"exhaustive_symmetry_reduced","optimal_within_model":True,
            "assignments":assignments,"execution_actions_executed":False}

TOOL_DESCRIPTIONS={
    "lookup_policy":"Read the fixed identical-machine model, no-setup/all-ready assumptions and search budget",
    "lookup_jobs":"Read synthetic indivisible jobs, declared readiness and the two available machines",
    "balance_jobs":"Exhaust symmetry-reduced assignments; report makespan, lower bound and relative candidate schedule",
}
def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"plan_id": {"type": "string"}},
                            "required": ["plan_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, plan_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"plan_id": plan_id}:
        raise ValueError("Invalid tool or plan argument")
    validate_scope(snapshot, POLICY, plan_id, as_of)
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
