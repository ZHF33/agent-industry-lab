"""Read-only resource waiting-cycle review on bounded synthetic evidence."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

POLICY={"source":"wait-policy-demo-01","cell_id":"CELL-DEMO-A",
        "issued_at":"2026-11-29T12:30:00Z","max_age_seconds":60,
        "lock_mode":"exclusive_nonreentrant","wait_mode":"all_required"}
RESOURCE_PATH=Path(__file__).with_name("resource_snapshot.json")
def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(RESOURCE_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, cell_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["cell_id"] != cell_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value



def identifier(value):
    if not isinstance(value,str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}",value) is None:
        raise ValueError("Bounded ASCII identifier required")
    return value


def declared_ids(values):
    if not isinstance(values,list) or not 1 <= len(values) <= 12:
        raise ValueError("Expected 1..12 declared identifiers")
    if any(identifier(value) != value for value in values) or len(set(values)) != len(values):
        raise ValueError("Distinct identifiers required")
    return set(values)


def first_cycle(graph):
    """Return one closed directed witness, not all cyclic vertices."""
    colors={node:0 for node in graph}
    stack=[]
    def visit(node):
        colors[node]=1
        stack.append(node)
        for neighbor in sorted(graph[node]):
            if colors[neighbor]==1:
                return stack[stack.index(neighbor):]+[neighbor]
            if colors[neighbor]==0:
                found=visit(neighbor)
                if found:
                    return found
        stack.pop()
        colors[node]=2
        return []
    for node in sorted(graph):
        if colors[node]==0:
            found=visit(node)
            if found:
                return found
    return []


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["cell_id"],as_of)
    age=(instant(as_of)-instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"],3600):
        raise ValueError("Fresh resource snapshot required")
    if snapshot["declared_complete"] is not True or snapshot["atomic_snapshot"] is not True:
        raise ValueError("Complete, same-instant snapshot declarations required")
    if policy["lock_mode"]!="exclusive_nonreentrant" or policy["wait_mode"]!="all_required":
        raise ValueError("Only exclusive non-reentrant resources with AND waits supported")
    tasks=declared_ids(snapshot["tasks"])
    resources=declared_ids(snapshot["resources"])
    holds,waits=snapshot["holds"],snapshot["waits"]
    if not isinstance(holds,list) or len(holds)>12 or not isinstance(waits,list) or len(waits)>48:
        raise ValueError("Snapshot row budget exceeded")
    owners={}
    for row in holds:
        if not isinstance(row,dict) or set(row)!={"resource_id","owner"}:
            raise ValueError("Invalid holder row")
        resource,owner=identifier(row["resource_id"]),identifier(row["owner"])
        if resource not in resources or owner not in tasks or resource in owners:
            raise ValueError("Unknown reference or duplicate resource ownership")
        owners[resource]=owner
    graph={task:set() for task in tasks}
    edges,unowned,seen=[],[],set()
    for row in waits:
        if not isinstance(row,dict) or set(row)!={"task_id","resource_id"}:
            raise ValueError("Invalid wait row")
        task,resource=identifier(row["task_id"]),identifier(row["resource_id"])
        if task not in tasks or resource not in resources or (task,resource) in seen:
            raise ValueError("Unknown reference or duplicate wait")
        seen.add((task,resource))
        if resource not in owners:
            unowned.append({"task_id":task,"resource_id":resource})
            continue
        owner=owners[resource]
        graph[task].add(owner)
        edges.append({"waiter":task,"holder":owner,"resource_id":resource})
    edges.sort(key=lambda edge:(edge["waiter"],edge["holder"],edge["resource_id"]))
    unowned.sort(key=lambda row:(row["task_id"],row["resource_id"]))
    cycle=first_cycle(graph)
    witness=[]
    for waiter,holder in zip(cycle,cycle[1:]):
        witness.append(next(edge for edge in edges if edge["waiter"]==waiter and edge["holder"]==holder))
    return {"source":"wait-cycle-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "cell_id":policy["cell_id"],
            "status":"cycle_evidence" if cycle else ("waits_without_cycle" if waits else "no_waits"),
            "cycle_witness":cycle,"witness_edges":witness,"blocking_edges":edges,
            "blocked_tasks":sorted(task for task in tasks if graph[task]),
            "unowned_waits":unowned,"resource_actions_executed":False}
TOOL_DESCRIPTIONS={
    "lookup_policy":"Read exclusive non-reentrant, all-required wait semantics and freshness budget",
    "lookup_resources":"Read fixed synthetic holder/waiter snapshot and its scope/completeness declarations",
    "detect_wait_cycle":"Build waiter-to-holder graph and return one closed cycle with resource evidence",
}

def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"cell_id": {"type": "string"}},
                            "required": ["cell_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, cell_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"cell_id": cell_id}:
        raise ValueError("Invalid tool or cell argument")
    validate_scope(snapshot, POLICY, cell_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_resources":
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
