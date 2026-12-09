#!/usr/bin/env python3
"""Round 8 (the parts put together): the default subcommand, away tables, drop_tool, the paused / resumed
events, the socket path check, no arguments in the log of a failing command, the pause between auto compactions,
the turn's usage taken from the brain that answered."""
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
import core.text  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from core.registry import Registry  # noqa: E402
from test_compact import Brain as CompactBrain  # noqa: E402


async def nothing(agent, call):
    return 0


async def boom(agent, call):
    raise RuntimeError("broke with %s" % call.args)


class TestRound8(unittest.TestCase):
    def test_default_subcommand_takes_options_and_unknown_words(self):
        with helper.Running() as r:
            res = r.tool("goal", "--json")                         # goal get --json: no goal is JSON null, exit 1
            self.assertEqual((res.returncode, res.stdout), (1, "null\n"))
            self.assertIn("usage: goal get [--json] | set", r.tool("goal", "-h").stdout)   # -h: the whole group
            self.assertEqual(r.tool("llm", "-l").returncode, 0)
            self.assertIn("model", json.loads(r.tool("llm", "--json").stdout))
            self.assertEqual(r.tool("hook").stdout, "no hooks\n")
            r.call("ask", "one")
            r.call("ask", "two")
            self.assertEqual(len(r.tool("history", "-n", "1").stdout.splitlines()), 1)
            self.assertEqual(len(r.tool("history", "1-2").stdout.splitlines()), 2)
            self.assertEqual(r.tool("goal", "bogus").returncode, 2)  # goes to goal get, which takes no words
            self.assertEqual(r.tool("ctl", "-x").returncode, 2)      # a group without a default: as before

    def test_away_table_and_drop_tool(self):
        reg = Registry()
        c = reg.command("t", nothing, away={"--last": "read", "*": None})
        self.assertEqual([c.away_for(a) for a in ([], ["--last", "2"], ["--id", "1"])], [None, "read", None])
        c = reg.command("u", nothing, away="spool")
        self.assertEqual(c.away_for(["x"]), "spool")
        for bad in ({}, {"x": "later"}, {"": "read"}, ["read"]):
            self.assertRaises(ValueError, lambda: reg.command("v", nothing, away=bad))
        d = {"type": "function", "function": {"name": "t1", "parameters": {}}}
        reg.model_tool(d, nothing)
        self.assertEqual(reg.drop_tool("t1"), (d, nothing))
        self.assertEqual((reg.drop_tool("t1"), reg.model_tools()), (None, []))
        reg = helper.Running().make_only().reg
        tools, listen = reg.find("tools"), reg.find("listen")
        self.assertEqual([tools.away_for(a) for a in ([], ["-l"], ["get", "x"], ["add", "p"], ["rm", "x"])],
                         ["read", "read", "read", "spool", "spool"])
        self.assertEqual([listen.away_for(a) for a in ([], ["--last", "1"], ["--follow"])], [None, "read", None])

    def test_paused_and_resumed_events(self):
        seen = []

        def attach(agent):
            agent.bus.on("paused", lambda d: seen.append("paused"))
            agent.bus.on("resumed", lambda d: seen.append("resumed"))
        with helper.Running(parts=[helper.part("seen", attach)]) as r:
            r.call("ctl", "pause")
            r.call("ctl", "pause")                                   # already paused: no second event
            r.call("ctl", "resume")
            r.wait(lambda: seen == ["paused", "resumed"], what="the two events")

    def test_socket_path_too_long(self):
        r = helper.Running()                                          # just for its fresh work area
        try:
            xdg = os.path.join(r.tmp, "x" * (110 - len(r.tmp)))
            os.mkdir(xdg, 0o700)
            res = subprocess.run([sys.executable, os.path.join(helper.HERE, "agentd.py"), "--brain", "echo"],
                                 cwd=r.tmp, env=dict(helper.ENV, XDG_RUNTIME_DIR=xdg), capture_output=True,
                                 text=True, stdin=subprocess.DEVNULL, timeout=20)
            self.assertEqual(res.returncode, 1, res.stderr)
            self.assertIn("a unix socket path can be at most 107 bytes", res.stderr)
            self.assertIn("XDG_RUNTIME_DIR", res.stderr)
            self.assertEqual(os.listdir(os.path.join(xdg, "aos", "proc")), [])     # its directory is gone
            self.assertNotIn("running", os.listdir(os.path.join(r.tmp, ".aos", "agent")))
        finally:
            helper.wipe(r.tmp)

    def test_failing_command_logs_no_arguments(self):
        logs = []
        core.text.sink = logs.append
        try:
            with helper.Running(parts=[helper.part("boom", lambda a: a.reg.command("boom", boom))]) as r:
                res = r.tool("boom", "api_key=sk-SECRET")
                self.assertEqual(res.returncode, 1)
                self.assertIn("InternalError", res.stderr)
        finally:
            core.text.sink = None
        line = [x for x in logs if x.startswith("command boom")]
        self.assertEqual(line, ["command boom failed: RuntimeError"])
        self.assertFalse([x for x in logs if "SECRET" in x])

    def test_auto_compaction_waits_three_turns(self):
        b = CompactBrain(usage=900)                                    # every prompt: 90% of the window
        with helper.Running(b) as r:
            self.assertEqual(r.tool("llm", "set", "context_window=1000").returncode, 0)
            self.assertEqual(r.tool("compact", "auto", "50", "--keep-last", "1").returncode, 0)
            r.call("ask", "a")                                         # 1 turn only: nothing to compact yet
            r.call("ask", "b")                                         # compacts (turn a)
            r.wait(lambda: len(b.asked) == 1 and not r.state()["compact"]["pending"], what="first compaction")
            for t in ("c", "d"):                                       # 1 and 2 turns after it: not again
                r.call("ask", t)
            self.assertEqual((len(b.asked), r.state()["compact"]["turns_since_auto"]), (1, 2))
            r.call("ask", "e")                                         # the third: again
            r.wait(lambda: len(b.asked) == 2 and not r.state()["compact"]["pending"], what="second compaction")

    def test_usage_is_from_the_brain_that_answered(self):
        class Slow(FakeBrain):
            async def __call__(self, messages, tools):
                import asyncio
                await asyncio.sleep(0.5)
                return await super().__call__(messages, tools)
        old = Slow([{"content": "old", "usage": {"total_tokens": 11}}])
        with helper.Running(old) as r:
            r.tool("say", "hi")
            r.wait(lambda: r.state()["stage"] == "thinking", what="thinking")
            r.on_loop(lambda: setattr(r.agent, "brain", FakeBrain()))      # a new brain while the old one answers
            r.wait(lambda: r.state()["turns"] == 1, what="the turn")
            self.assertEqual(r.agent.loop.usage, {"total_tokens": 11})


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
