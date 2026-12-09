#!/usr/bin/env python3
"""parts/context.py: turns, messages, bytes; the token counts the brain reported; the window and the % used;
the same numbers in ctl state."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402


class TestContext(unittest.TestCase):
    def test_before_any_usage(self):
        with helper.Running() as r:
            res = r.tool("context")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout, "turns\t0\nmessages\t0\nbytes\t0\n"
                             "tokens\tnone yet (the model has not reported token counts since this agent started)\n"
                             "window\tunknown (set it with: llm set context_window=TOKENS)\n")
            r.call("ask", "hi")                              # the echo brain reports no usage
            j = json.loads(r.tool("context", "--json").stdout)
            self.assertEqual((j["turns"], j["messages"], j["usage"], j["used_percent"]), (1, 2, None, None))
            self.assertEqual(j["bytes"], r.agent.conv.size()["bytes"])
            self.assertEqual(r.tool("context", "x").returncode, 2)
            self.assertEqual(r.tool("context", "-l").returncode, 2)
            self.assertIn("usage: context", r.tool("context", "-h").stdout)
            self.assertEqual(r.agent.reg.find("context").away, "read")

    def test_usage_window_and_state(self):
        usage = {"prompt_tokens": 100, "completion_tokens": 25, "total_tokens": 125, "other": {"x": 1}}
        brain = FakeBrain([{"content": "one", "usage": usage}, {"content": "two", "usage": {"prompt_tokens": 7}}])
        with helper.Running(brain) as r:
            r.call("ask", "first")
            out = r.tool("context").stdout
            self.assertIn("tokens\tprompt 100, completion 25, total 125 (the model's last reply)\n", out)
            self.assertIn("window\tunknown", out)
            self.assertNotIn("used", out)
            r.tool("llm", "set", "context_window=1000")
            out = r.tool("context").stdout
            self.assertTrue(out.endswith("window\t1000 tokens\nused\t12.5% of the window (125 tokens)\n"), out)
            st = r.state()["context"]
            self.assertEqual(st, json.loads(r.tool("context", "--json").stdout))       # --json is context's own
            self.assertEqual(st, json.loads(r.call("context", "--json")[0]["out"]))
            self.assertEqual((st["usage"], st["used_percent"], st["turns"]),
                             ({"prompt_tokens": 100, "completion_tokens": 25, "total_tokens": 125}, 12.5, 1))
            r.call("ask", "second")                         # only prompt_tokens: used is that
            st = r.state()["context"]
            self.assertEqual((st["used_tokens"], st["used_percent"], st["messages"]), (7, 0.7, 4))
            self.assertIn("tokens\tprompt 7 (the model's last reply)\n", r.tool("context").stdout)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
