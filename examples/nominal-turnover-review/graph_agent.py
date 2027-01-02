"""LangGraph tool loop and resumable human review; synthetic data only."""
import json
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from agent import chat, execute, instant, load_snapshot, POLICY, validate_scope


class State(TypedDict, total=False):
    ticket: dict
    snapshot: dict
    messages: list
    rounds: int
    trace: list
    sources: list
    calls: list
    route: str
    result: dict


def build_graph(model=chat):
    def initialize(state):
        ticket = state["ticket"]
        if set(ticket) != {"case_id", "review_id", "as_of", "description"} or any(not isinstance(v, str) or not v.strip() or len(v) > 2000 for v in ticket.values()):
            raise ValueError("Invalid ticket fields")
        if ticket["case_id"] != "TURNOVER-CASE-001":
            raise ValueError("Unsupported case")
        instant(ticket["as_of"])
        snapshot = load_snapshot()
        validate_scope(snapshot, POLICY, ticket["review_id"], ticket["as_of"])
        prompt = "Review nominal liquid inventory turnover t=V/Q only. Autonomously choose lookup_policy, lookup_inventory, compute_turnover, read feedback and cite exact source IDs. Tools return lists; compute_turnover returns [report], unpack element zero. Preserve nominal_turnover_minutes rational minimum/nominal/maximum and time_budget_status. Positive bounded intervals use Vlow/Qhigh and Vhigh/Qlow. Constant inventory, steady throughflow, same control volume, single liquid phase and consistent volumetric basis are required declarations. The absolute errors are combined bounds, not independent statistical errors or confidence intervals; the conservative envelope does not assert all endpoints are jointly achievable. A nominal value below the synthetic 12 min budget does not prove the full interval meets it. This is not minimum/maximum actual or molecular residence time, disinfection/cleaning, reaction completion or safe release. Do not change pumps, valves, flow or schedules, send messages or control equipment. Human accepts/rejects report only. Reply concise Chinese."
        return {"snapshot": snapshot, "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": json.dumps(ticket, ensure_ascii=False)}], "rounds": 0, "trace": [], "sources": []}

    def inference(state):
        if state["rounds"] >= 4:
            raise RuntimeError("Model round limit reached")
        message = model(state["messages"])
        if not isinstance(message, dict):
            raise ValueError("Malformed model response")
        messages = state["messages"] + [message]
        calls = message.get("tool_calls") or []
        rounds = state["rounds"] + 1
        if calls:
            if not isinstance(calls, list) or len(calls) > 3:
                raise ValueError("Invalid tool call count")
            return {"messages": messages, "rounds": rounds, "calls": calls, "route": "tools"}
        advice = message.get("content", "")
        if not isinstance(advice, str) or not advice.strip():
            raise ValueError("No final advice")
        completed = {entry["tool"] for entry in state["trace"] if not entry.get("error")}
        missing = {"lookup_policy", "lookup_inventory", "compute_turnover"} - completed
        if missing:
            messages.append({"role": "user", "content": "Call these missing read-only tools before final advice: " + ", ".join(sorted(missing))})
            return {"messages": messages, "rounds": rounds, "route": "model"}
        cited = [source for source in state["sources"] if source in advice]
        if state["sources"] and not cited:
            messages.append({"role": "user", "content": "Cite at least one exact source ID in your final advice: " + ", ".join(state["sources"])})
            return {"messages": messages, "rounds": rounds, "route": "model"}
        result = {"case_id": state["ticket"]["case_id"], "status": "human_review_required", "advice_untrusted": advice, "cited_sources": cited, "tool_trace": state["trace"], "model_rounds": rounds, "actions_executed": False, "flow_updated": False, "vessel_controlled": False, "turnover_report": next(entry["result"][0] for entry in reversed(state["trace"]) if entry["tool"] == "compute_turnover" and not entry.get("error"))}
        return {"messages": messages, "rounds": rounds, "route": "review", "result": result}

    def tools_node(state):
        messages, trace, sources = list(state["messages"]), list(state["trace"]), set(state["sources"])
        for call in state["calls"]:
            if not isinstance(call, dict) or not isinstance(call.get("function"), dict):
                raise ValueError("Malformed tool call")
            function = call["function"]
            name, arguments = function.get("name"), function.get("arguments")
            if not isinstance(name, str):
                raise ValueError("Malformed tool name")
            try:
                result = execute(name, arguments, state["ticket"]["review_id"], state["ticket"]["as_of"], state["snapshot"])
                sources.update(item["source"] for item in result)
                entry = {"round": state["rounds"], "tool": name, "arguments": arguments, "result": result}
            except (ValueError, TypeError, KeyError):
                result = {"error": "Invalid tool, system scope or evidence. Correct arguments using ticket review_id."}
                entry = {"round": state["rounds"], "tool": name if name in {"lookup_policy", "lookup_inventory", "compute_turnover"} else "<unknown>", "arguments": {"redacted": True}, "error": result["error"], "result": result}
            trace.append(entry)
            messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result, ensure_ascii=False)})
        return {"messages": messages, "trace": trace, "sources": sorted(sources)}

    def review(state):
        decision = interrupt({"type": "nominal_turnover_review", "result": state["result"]})
        if not isinstance(decision, dict) or decision.get("decision") not in {"approve", "reject"} or not isinstance(decision.get("reviewer"), str) or not decision["reviewer"].strip():
            raise ValueError("A named reviewer and approve/reject decision are required")
        return {"result": {**state["result"], "status": "reviewed" if decision["decision"] == "approve" else "rejected", "review": decision, "actions_executed": False}}

    builder = StateGraph(State)
    for name, node in [("initialize", initialize), ("model", inference), ("tools", tools_node), ("review", review)]:
        builder.add_node(name, node)
    builder.add_edge(START, "initialize")
    builder.add_edge("initialize", "model")
    builder.add_conditional_edges("model", lambda state: state["route"], {"tools": "tools", "model": "model", "review": "review"})
    builder.add_edge("tools", "model")
    builder.add_edge("review", END)
    return builder.compile(checkpointer=InMemorySaver())
