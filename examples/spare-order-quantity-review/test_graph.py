"""Scripted control tests, not real model validation. Run manually if desired."""
import json
from pathlib import Path
import unittest
from langgraph.types import Command
from graph_agent import build_graph


def call(name):
    return {"function": {"name": name, "arguments": {"review_id": "ORDER-DEMO-A"}}}


def evidence():
    return {"role": "assistant", "content": "", "tool_calls": [
        call("lookup_policy"), call("lookup_scenarios"), call("compare_orders")]}


def answer():
    return {"role": "assistant", "content": "spare-order-result-demo-01: order 5 pieces, expected cost 18.750 cost points, expected shortage 5/4 pieces, stockout probability 2500bp, worst shortage 5; finite-model candidate only, forecast/receipt assumptions need human review."}


class GraphTests(unittest.TestCase):
    def ticket(self):
        return json.loads(Path(__file__).with_name("sample.json").read_text(encoding="utf-8"))

    def test_review(self):
        replies = iter([evidence(), answer()])

        def scripted_model(messages):
            if messages[-1]["role"] == "tool":
                self.assertIn("spare-order-result-demo-01", messages[-1]["content"])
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

    def test_round_limit(self):
        graph = build_graph(lambda messages: evidence())
        with self.assertRaisesRegex(RuntimeError, "round limit"):
            graph.invoke({"ticket": self.ticket()}, {"configurable": {"thread_id": "demo-limit"}, "recursion_limit": 16})


if __name__ == "__main__":
    unittest.main()
