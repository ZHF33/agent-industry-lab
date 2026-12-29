"""Scripted control tests, not real model validation. Run manually if desired."""
import json
from pathlib import Path
import unittest
from langgraph.types import Command
from graph_agent import build_graph


def call(name):
    return {"function": {"name": name, "arguments": {"review_id": "CYL-DEMO-A"}}}


def evidence():
    return {"role": "assistant", "content": "", "tool_calls": [
        call("lookup_policy"), call("lookup_cylinder"), call("compute_force")]}


def answer():
    return {"role":"assistant","content":"cylinder-force-result-demo-01: ideal extension coefficient249/2..271/2 N per pi, force enclosure391.127955..425.6868N overlaps demo400N; no safety clearance or valve change."}


class GraphTests(unittest.TestCase):
    def ticket(self):
        return json.loads(Path(__file__).with_name("sample.json").read_text(encoding="utf-8"))

    def test_review(self):
        replies = iter([evidence(), answer()])

        def scripted_model(messages):
            if messages[-1]["role"] == "tool":
                self.assertIn("cylinder-force-result-demo-01", messages[-1]["content"])
            return next(replies)

        graph = build_graph(scripted_model)
        config = {"configurable": {"thread_id": "demo-review"}, "recursion_limit": 16}
        graph.invoke({"ticket": self.ticket()}, config)
        self.assertEqual(graph.get_state(config).next, ("review",))
        result = graph.invoke(Command(resume={"decision": "approve", "reviewer": "test"}), config)
        self.assertEqual(result["result"]["status"], "reviewed")
        self.assertFalse(result["result"]["actions_executed"])
        self.assertEqual(len(result["result"]["tool_trace"]), 3)

    def test_tool_error_can_be_corrected(self):
        replies = iter([{"role": "assistant", "tool_calls": [call("not_allowed")]}, evidence(), answer()])
        graph = build_graph(lambda messages: next(replies))
        config = {"configurable": {"thread_id": "demo-correct"}, "recursion_limit": 16}
        graph.invoke({"ticket": self.ticket()}, config)
        self.assertEqual(graph.get_state(config).next, ("review",))
        trace = graph.get_state(config).values["result"]["tool_trace"]
        self.assertIn("error", trace[0])
        self.assertEqual(trace[0]["tool"], "<unknown>")
        self.assertEqual(trace[0]["arguments"], {"redacted": True})
        self.assertNotIn("not_allowed", json.dumps(trace))


    def test_round_limit(self):
        graph = build_graph(lambda messages: evidence())
        with self.assertRaisesRegex(RuntimeError, "round limit"):
            graph.invoke({"ticket": self.ticket()}, {"configurable": {"thread_id": "demo-limit"}, "recursion_limit": 16})


if __name__ == "__main__":
    unittest.main()
