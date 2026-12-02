#!/usr/bin/env python3
"""Events (core/events.py): every event at its moment, in order; tool_before can block; a failing listener costs
one log line and nothing else."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
import core.text  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from core.errors import BrainError  # noqa: E402
from core.events import EVENTS  # noqa: E402


def tool_msg(name, args, cid="c1"):
    return {"content": None, "tool_calls": [{"id": cid, "type": "function",
                                             "function": {"name": name, "arguments": json.dumps(args)}}]}


def recorder(seen, block=None):
    """A part that records (event, data) for every event; block: path whose read is blocked."""
    def attach(agent):
        for name in EVENTS:
            agent.bus.on(name, (lambda n: lambda data: seen.append((n, data)))(name))
        if block:
            async def stop_it(data):                  # an async listener
                if data["name"] == "read" and data["args"].get("path") == block:
                    return {"block": "blocked by the test part"}
            agent.bus.on("tool_before", stop_it)
    return helper.part("recorder", attach)


class TestEvents(unittest.TestCase):
    def test_order_of_one_turn(self):
        seen = []
        brain = FakeBrain([tool_msg("read", {"path": "a.txt"}), {"content": "done", "usage": {"total_tokens": 7}}])
        with helper.Running(brain, parts=[recorder(seen)]) as r:
            with open(os.path.join(r.tmp, "a.txt"), "w") as f:
                f.write("hello")
            res = r.call("ask", "go")
            self.assertEqual((res[-1]["answer"], res[-1]["exit"]), ("done", 0))
            r.wait(lambda: seen and seen[-1][0] == "idle", what="idle")
            names = [n for n, _ in seen]
            self.assertEqual(names, ["start", "queued", "turn_start", "brain_before", "brain_after", "tool_before",
                                     "tool_after", "brain_before", "brain_after", "turn_end", "idle"])
            d = dict((n, x) for n, x in seen if n != "brain_before")
            self.assertEqual(d["queued"], {"id": 1, "text": "go", "who": "ask"})
            self.assertEqual(d["turn_start"], {"id": 1, "text": "go"})
            self.assertEqual([x["round"] for n, x in seen if n == "brain_before"], [1, 2])
            self.assertEqual(d["tool_before"], {"id": 1, "name": "read", "args": {"path": "a.txt"}})
            self.assertEqual(d["tool_after"], {"id": 1, "name": "read", "result": "hello"})
            self.assertEqual((d["brain_after"]["round"], d["brain_after"]["message"]["content"],
                              d["brain_after"]["usage"]), (2, "done", {"total_tokens": 7}))
            self.assertEqual(d["turn_end"], {"id": 1, "status": "done", "answer": "done"})
            self.assertEqual(d["idle"], {"id": 1, "status": "done"})

    def test_tool_before_blocks(self):
        seen = []
        brain = FakeBrain([tool_msg("read", {"path": "secret.txt"}), {"content": "ok"}])
        with helper.Running(brain, parts=[recorder(seen, block="secret.txt")]) as r:
            with open(os.path.join(r.tmp, "secret.txt"), "w") as f:
                f.write("do not show")
            r.call("ask", "read it")
            tool_result = [m for m in brain.calls[1] if m["role"] == "tool"][0]["content"]
            self.assertEqual(tool_result, "blocked by the test part")     # what the model got
            after = [x for n, x in seen if n == "tool_after"][0]
            self.assertEqual(after["result"], "blocked by the test part")
            self.assertNotIn("do not show", json.dumps(brain.calls))

    def test_only_tool_before_can_block(self):
        brain = FakeBrain([tool_msg("read", {"path": "a.txt"}), {"content": "ok"}])

        def attach(agent):
            agent.bus.on("tool_after", lambda d: {"block": "ignored"})
            agent.bus.on("brain_before", lambda d: {"block": "ignored"})
        with helper.Running(brain, parts=[helper.part("noblock", attach)]) as r:
            with open(os.path.join(r.tmp, "a.txt"), "w") as f:
                f.write("content")
            self.assertEqual(r.call("ask", "x")[-1]["answer"], "ok")
            self.assertEqual([m for m in brain.calls[1] if m["role"] == "tool"][0]["content"], "content")

    def test_failing_listener_is_one_log_line(self):
        lines = []

        def attach(agent):
            def boom(data):
                raise RuntimeError("listener trouble")
            agent.bus.on("turn_start", boom)
        core.text.sink = lines.append
        try:
            with helper.Running(parts=[helper.part("boom", attach)]) as r:
                self.assertEqual(r.call("ask", "still works")[-1]["answer"], "echo: still works")
                trouble = [x for x in lines if "listener trouble" in x]
                self.assertEqual(len(trouble), 1, lines)
                self.assertIn("event turn_start", trouble[0])
        finally:
            core.text.sink = None

    def test_unknown_event_name_is_refused(self):
        def attach(agent):
            agent.bus.on("turn_started", print)
        with self.assertRaises(Exception) as cm:
            helper.Running(parts=[helper.part("typo", attach)]).make_only()
        self.assertIn("no event 'turn_started'", str(cm.exception))

    def test_turn_end_statuses_conv_changed_and_stop(self):
        seen = []
        brain = FakeBrain([BrainError("HTTP 500 from x: boom")], delay=0.3)
        r = helper.Running(brain, parts=[recorder(seen)])
        with r:
            self.assertEqual(r.call("ask", "fails")[-1]["status"], "brain_error")
            brain.delay = 5
            r.call("say", "slow")
            r.wait(lambda: r.state()["stage"] == "thinking", what="thinking")
            self.assertEqual(r.call("ctl", "cancel")[-1]["status"], "cancelled")
            r.wait(lambda: len([n for n, _ in seen if n == "turn_end"]) == 2, what="2 turn ends")
            ends = [(x["id"], x["status"], x["answer"]) for n, x in seen if n == "turn_end"]
            self.assertEqual(ends, [(1, "brain_error", None), (2, "cancelled", None)])
            brain.delay = 0
            r.call("ctl", "save")
            self.assertEqual(r.call("ctl", "load")[-1]["status"], "loaded")
            r.wait(lambda: any(n == "conv_changed" for n, _ in seen), what="conv_changed")
            self.assertEqual([x for n, x in seen if n == "conv_changed"], [{"who": "load"}])
            out = r.call("ctl", "stop")[-1]
            stops = [x for n, x in seen if n == "stop"]
            self.assertEqual([x["reason"] for x in stops], ["ctl stop"])
            self.assertEqual((out["status"], out["saved"], out["exit"]), ("stopped", False, 0))


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
