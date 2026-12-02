#!/usr/bin/env python3
"""parts/compact.py: compact (summary replaces old turns), nothing to do, brain error, ctl cancel, --keep,
compact auto with context_window, status, ctl state, the save."""
import json
import os
import sys
import threading
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from core.errors import BrainError  # noqa: E402


class Brain(FakeBrain):
    """Echoes turns; a summarize request (system prompt of the summarizer) gets self.summary (text, Exception)."""

    def __init__(self, summary="SUMMARY: the code word is plum", delay=0.0, usage=None):
        super().__init__()
        self.summary, self.sdelay, self.turn_usage, self.asked = summary, delay, usage, []

    async def __call__(self, messages, tools):
        if messages and messages[0]["role"] == "system" and messages[0]["content"].startswith("You compress"):
            self.asked.append(messages)
            if self.sdelay:
                import asyncio
                await asyncio.sleep(self.sdelay)
            if isinstance(self.summary, BaseException):
                raise self.summary
            return {"role": "assistant", "content": self.summary}
        if self.turn_usage is not None:
            self.script = [self._echo(messages)]
        return await super().__call__(messages, tools)

    def _echo(self, messages):
        text = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        return {"content": "echo: %s" % text, "usage": {"prompt_tokens": self.turn_usage, "completion_tokens": 3}}


def set_window(r, n):                     # the setting is parts/llm.py's
    res = r.tool("llm", "set", "context_window=%d" % n)
    assert res.returncode == 0, res.stderr


class TestCompact(unittest.TestCase):
    def test_compact(self):
        b = Brain()
        with helper.Running(b) as r:
            p = r.tool("compact")
            self.assertEqual((p.returncode, p.stdout), (0, "nothing to compact: 0 turns in memory, the last 2 are kept\n"))
            for t in ("the code word is plum", "two", "three", "four"):
                r.call("ask", t)
            before = r.agent.conv.size()["bytes"]
            p = r.tool("compact", "keep", "the", "code", "word")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("compacted 2 turns (4 messages) into 1 summary message; kept the last 2 turns; %d -> "
                          % before, p.stdout)
            ask = b.asked[0][1]["content"]
            self.assertIn("[turn 1] USER: the code word is plum", ask)
            self.assertIn("[turn 2] ASSISTANT: echo: two", ask)
            self.assertNotIn("three", ask)
            self.assertTrue(ask.endswith("Instructions for the summary: keep the code word"))
            recs = r.agent.conv.records
            self.assertEqual(len(recs), 5)
            self.assertEqual((recs[0]["turn"], recs[0]["msg"]["role"]), (2, "user"))
            self.assertTrue(recs[0]["msg"]["content"].startswith("[agentd compact] Summary of the earlier conversation "
                                                                 "(turns 1-2, 4 messages)"))
            self.assertTrue(recs[0]["msg"]["content"].endswith("SUMMARY: the code word is plum"))
            st = r.state()
            self.assertEqual((st["turns"], st["dirty"], st["compact"]["last"]["status"]), (3, True, "compacted"))
            self.assertEqual(r.call("ask", "five")[-1]["answer"], "echo: five")
            self.assertTrue(b.calls[-1][1]["content"].startswith("[agentd compact]"))
            p = r.tool("compact", "--keep-last", "3")              # the summary alone is not compacted again
            self.assertIn("nothing to compact", p.stdout)
            p = r.tool("compact", "--keep-last", "0", "--keep", "old.jsonl")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(len(r.agent.conv.records), 1)
            self.assertIn("[turn 2] USER: [agentd compact]", b.asked[-1][1]["content"])
            with open(os.path.join(r.tmp, "old.jsonl")) as f:
                self.assertEqual(len(f.readlines()), 7)
            self.assertIn("last: ", r.tool("compact", "status").stdout)
            self.assertEqual(r.tool("compact", "--keep-last", "x").returncode, 2)
            self.assertEqual(r.tool("compact", "--bogus").returncode, 2)

    def test_brain_error(self):
        b = Brain(summary=BrainError("HTTP 500"))
        with helper.Running(b) as r:
            for t in ("a", "b", "c"):
                r.call("ask", t)
            recs = list(r.agent.conv.records)
            p = r.tool("compact", "--keep-last", "1")
            self.assertEqual(p.returncode, 1)
            self.assertIn("compact: error: brain_error: the model could not summarize (BrainError: HTTP 500); the "
                          "conversation is unchanged", p.stderr)
            self.assertEqual(r.agent.conv.records, recs)
            b.summary = "   "
            self.assertIn("summary was empty", r.tool("compact", "--keep-last", "1").stderr)
            self.assertEqual(r.agent.conv.records, recs)
            self.assertEqual(r.state()["compact"]["last"]["status"], "brain_error")

    def test_cancel(self):
        b = Brain(delay=30)
        with helper.Running(b) as r:
            for t in ("a", "b", "c"):
                r.call("ask", t)
            recs = list(r.agent.conv.records)
            got = []
            th = threading.Thread(target=lambda: got.append(r.tool("compact", "--keep-last", "1")))
            th.start()
            r.wait(lambda: r.state()["stage"] == "compacting", what="compacting")
            self.assertTrue(r.state()["compact"]["running"])
            res = r.call("ctl", "cancel")[-1]
            self.assertEqual((res["status"], res["internal"], res["text"]), ("cancelled", "compacting",
                                                                              "cancelled compacting"))
            th.join(10)
            self.assertEqual(got[0].returncode, 1)
            self.assertIn("cancelled: compaction cancelled; the conversation is unchanged", got[0].stderr)
            self.assertEqual(r.agent.conv.records, recs)
            self.assertEqual(r.state()["stage"], "idle")
            self.assertEqual(r.call("ask", "d")[-1]["answer"], "echo: d")        # the worker goes on

    def test_auto(self):
        b = Brain(usage=100)
        with helper.Running(b) as r:
            p = r.tool("compact", "auto", "50")
            self.assertEqual(p.returncode, 1)
            self.assertIn("needs the context_window setting", p.stderr)
            set_window(r, 1000)
            self.assertEqual(r.tool("compact", "auto", "150").returncode, 2)
            p = r.tool("compact", "auto", "50", "--keep-last", "1")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout, "auto: at 50% of context_window 1000 (keep the last 1 turns)\n")
            for t in ("a", "b", "c"):
                r.call("ask", t)
            self.assertEqual(b.asked, [])                         # 100 of 1000 tokens: not yet
            b.turn_usage = 600
            r.call("ask", "d")
            r.wait(lambda: (r.state()["compact"]["last"] or {}).get("status") == "compacted", what="auto compact")
            st = r.state()["compact"]
            self.assertEqual((st["last"]["auto"], st["last"]["turns"], st["pending"]), (True, 3, False))
            self.assertEqual(r.state()["turns"], 2)
            self.assertIn("(auto) compacted", r.tool("compact", "status").stdout)
            r.call("ctl", "save")
            with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                self.assertEqual(json.loads(f.readline())["parts"]["compact"], {"auto": 50, "keep_last": 1})
            self.assertEqual(r.tool("compact", "auto", "off").stdout, "auto: off\n")
            r.call("ctl", "load")
            self.assertEqual(r.state()["compact"]["auto"], 50)
            self.assertEqual(r.tool("compact", "auto").returncode, 2)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
