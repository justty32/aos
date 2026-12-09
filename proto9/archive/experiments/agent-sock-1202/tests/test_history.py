#!/usr/bin/env python3
"""parts/history.py: ls, rm, summarize, set; tool-call groups kept whole; busy; --keep; dirty and conv_changed."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402

CALL = {"content": None, "tool_calls": [
    {"id": "c1", "type": "function", "function": {"name": "read", "arguments": '{"path": "a.txt"}'}},
    {"id": "c2", "type": "function", "function": {"name": "read", "arguments": '{"path": "b.txt"}'}}]}


def seen_events():
    got = []

    def attach(agent):
        agent.bus.on("conv_changed", lambda d: got.append(d["who"]))
        return got
    return helper.part("seen", attach)


class TestHistory(unittest.TestCase):
    def setUp(self):
        self.brain = FakeBrain([CALL, {"content": "both read"}])

    def run_agent(self):
        return helper.Running(self.brain, parts=[seen_events()])

    def three_turns(self, r):
        for t in ("read them", "second", "third"):         # turn 1: user, call(2), result, result, answer = lines 1-5
            r.call("ask", t)

    def test_ls(self):
        with self.run_agent() as r:
            self.assertEqual(r.tool("history").stdout, "")
            self.three_turns(r)
            out = r.tool("history").stdout.splitlines()
            self.assertEqual(len(out), 9)
            self.assertEqual(out[0].split(), ["1", "t1", "user", "read", "them"])
            self.assertIn('calls read({"path": "a.txt"}), read({"path": "b.txt"})', out[1])
            self.assertIn("tool       result of c1: error:", out[2])
            self.assertEqual(out[8].split(), ["9", "t3", "assistant", "echo:", "third"])
            self.assertEqual(r.tool("history", "ls").stdout.splitlines(), out)
            self.assertEqual(r.tool("history", "-n", "2").stdout.splitlines(), out[-2:])
            self.assertEqual(r.tool("history", "2-3").stdout.splitlines(), out[1:3])
            self.assertEqual(r.tool("history", "t2").stdout.splitlines(), out[5:7])
            self.assertEqual(r.tool("history", "t2-").stdout.splitlines(), out[5:])
            self.assertEqual(r.tool("history", "-a").stdout.splitlines(), out)
            self.assertRegex(r.tool("history", "-l", "1").stdout, r"^   1  t1    \d{4}-\S+ +\d+B  user       read them")
            js = [json.loads(x) for x in r.tool("history", "ls", "--json").stdout.splitlines()]
            self.assertEqual(js, r.agent.conv.records)
            self.assertIn("usage: history ls", r.tool("history", "-h").stdout)
            self.assertIn("usage: history ls [-a", r.tool("history", "ls", "-h").stdout)
            for bad, code in (("10", 1), ("0", 1), ("x", 2), ("t9", 1), ("3-2", 1)):
                self.assertEqual(r.tool("history", bad).returncode, code, bad)
            self.assertEqual(r.tool("history", "-a", "-n", "2").returncode, 2)
            self.assertEqual(r.tool("history", "-q").returncode, 2)
            reg = r.agent.reg
            self.assertEqual([reg.find("history " + s).away for s in ("ls", "rm", "summarize", "set")],
                             ["read", None, None, None])

    def test_ls_many(self):
        self.brain = FakeBrain()
        with self.run_agent() as r:
            for i in range(12):
                r.call("ask", "m%d" % i)
            p = r.tool("history")
            self.assertEqual((len(p.stdout.splitlines()), p.stderr), (20, "history: note: lines 1-4 not shown; -a shows all\n"))
            self.assertEqual(len(r.tool("history", "-a").stdout.splitlines()), 24)

    def test_rm(self):
        with self.run_agent() as r:
            self.three_turns(r)
            r.call("ctl", "save")
            p = r.tool("history", "rm", "2-3")
            self.assertEqual(p.returncode, 1)
            self.assertIn("lines 2-3 cut a tool call from its results", p.stderr)
            self.assertIn("use 2-4", p.stderr)
            self.assertIn("line 4 cuts", r.tool("history", "rm", "4").stderr)
            self.assertEqual(len(r.agent.conv.records), 9)
            self.assertFalse(r.state()["dirty"])
            p = r.tool("history", "rm", "--keep", "gone.jsonl", "2-4")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("removed lines 2-4 (3 messages of turn 1); 6 messages left", p.stdout)
            self.assertIn("kept in gone.jsonl", p.stdout)
            with open(os.path.join(r.tmp, "gone.jsonl")) as f:
                kept = [json.loads(x) for x in f]
            self.assertEqual([k["msg"]["role"] for k in kept], ["assistant", "tool", "tool"])
            st = r.state()
            self.assertEqual((st["dirty"], st["messages"]), (True, 6))
            r.wait(lambda: r.agent.parts["seen"] == ["history rm"], what="conv_changed")
            self.assertEqual(r.tool("history", "rm", "-n", "2").returncode, 0)
            self.assertEqual(r.state()["turns"], 2)
            self.assertEqual(r.call("ask", "go on")[-1]["answer"], "echo: go on")
            self.assertEqual([m["content"] for m in self.brain.calls[-1][1:]],
                             ["read them", "both read", "second", "echo: second", "go on"])
            self.assertEqual(r.tool("history", "rm").returncode, 2)
            self.assertEqual(r.tool("history", "rm", "1", "2").returncode, 2)
            p = r.tool("history", "rm", "--keep", "nodir/x", "1")
            self.assertEqual(p.returncode, 1)
            self.assertIn("nothing changed", p.stderr)
            self.assertEqual(len(r.agent.conv.records), 6)

    def test_summarize(self):
        with self.run_agent() as r:
            self.three_turns(r)
            p = r.tool("history", "summarize", "t1-t2", "The", "files", "were", "read.")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("summarized lines 1-7 (7 messages of turns 1, 2)", p.stdout)
            self.assertEqual(r.agent.conv.records[0]["msg"], {"role": "user", "content": "The files were read."})
            self.assertEqual(r.agent.conv.records[0]["turn"], 1)
            p = r.tool("history", "summarize", "--role", "assistant", "1", input="from stdin\n")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(r.agent.conv.records[0]["msg"], {"role": "assistant", "content": "from stdin"})
            self.assertEqual(r.tool("history", "summarize", "--role", "tool", "1", "x").returncode, 2)
            self.assertEqual(r.tool("history", "summarize", "1", input="").returncode, 2)
            self.assertEqual(r.call("ask", "more")[-1]["answer"], "echo: more")

    def test_set(self):
        with self.run_agent() as r:
            self.three_turns(r)
            p = r.tool("history", "set", "6", '{"role": "user", "content": "SECOND"}')
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("replaced line 6", p.stdout)
            self.assertEqual(r.agent.conv.records[5]["msg"]["content"], "SECOND")
            p = r.tool("history", "set", "3", input='{"role": "tool", "tool_call_id": "c1", "content": "AAA"}')
            self.assertEqual(p.returncode, 0, p.stderr)
            for line, js, why in (
                    ("6", "{nope", "not JSON"),
                    ("6", '["x"]', "must be a JSON object"),
                    ("6", '{"role": "robot", "content": "x"}', "role must be one of"),
                    ("6", '{"role": "user"}', "needs content"),
                    ("6", '{"role": "user", "content": "x", "extra": 1}', "cannot have extra"),
                    ("3", '{"role": "tool", "tool_call_id": "c9", "content": "x"}', "with that tool_call_id"),
                    ("3", '{"role": "user", "content": "x"}', "result of tool call c1"),
                    ("2", '{"role": "assistant", "content": "no calls"}', "keep tool_calls with those ids"),
                    ("6", '{"role": "tool", "tool_call_id": "c1", "content": "x"}', "fits only where one was"),
                    ("6", '{"role": "assistant", "tool_calls": [{"id": "z"}]}', "tool_calls[0] must be")):
                p = r.tool("history", "set", line, js)
                self.assertEqual(p.returncode, 1, js)
                self.assertIn(why, p.stderr, js)
            self.assertEqual(r.tool("history", "set", "99", "{}").returncode, 1)
            self.assertEqual(r.tool("history", "set", "x", "{}").returncode, 2)
            self.assertEqual(r.tool("history", "set", "6", input="").returncode, 2)
            self.assertEqual(r.call("ask", "after")[-1]["answer"], "echo: after")

    def test_busy(self):
        self.brain = FakeBrain()
        with self.run_agent() as r:
            r.call("ask", "one")
            r.on_loop(lambda: r.agent.loop.pause())
            r.call("say", "queued")
            r.wait(lambda: r.state()["queue"] == 1)
            for args in (("rm", "1"), ("summarize", "1", "x"), ("set", "1", '{"role": "user", "content": "x"}')):
                p = r.tool("history", *args)
                self.assertEqual(p.returncode, 1, args)
                self.assertIn("history: error: busy: a turn is running or messages are queued", p.stderr)
            self.assertEqual(len(r.tool("history").stdout.splitlines()), 2)    # looking still works
            r.on_loop(lambda: r.agent.loop.resume())
            r.wait(lambda: r.state()["turns"] == 2)
            self.assertEqual(r.tool("history", "rm", "1-2").returncode, 0)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
