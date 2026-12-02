#!/usr/bin/env python3
"""parts/goal.py: goal get/set/done/pause/resume/clear, reminders when the agent stops (up to the limit), none
after a failed turn, while paused or when a person's message waits; the model's tool goal; state and save."""
import json
import os
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
import core.text  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from core.errors import BrainError  # noqa: E402


def tool_msg(name, args, cid="c1"):
    return {"content": None, "tool_calls": [{"id": cid, "type": "function",
                                             "function": {"name": name, "arguments": json.dumps(args)}}]}


def users(r):
    return [x["msg"]["content"] for x in r.agent.conv.records if x["msg"]["role"] == "user"]


class TestGoalCommands(unittest.TestCase):
    def test_get_set_marks_clear(self):
        with helper.Running() as r:
            r.on_loop(lambda: r.agent.loop.pause())          # no turns: only the commands
            res = r.tool("goal")
            self.assertEqual((res.returncode, res.stdout), (1, ""))
            self.assertIn("goal: error: none: there is no goal", res.stderr)
            self.assertEqual(r.tool("goal", "get", "--json").stdout, "null\n")
            res = r.tool("goal", "set", "--limit", "3", "write", "three", "files")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout, "goal set: write three files\n")   # paused: not started
            out = r.tool("goal").stdout
            self.assertIn("goal: write three files\nstatus: active\nreminders: 0 of 3\n", out)
            g = json.loads(r.tool("goal", "get", "--json").stdout)
            self.assertEqual((g["status"], g["limit"], g["set_by"]), ("active", 3, "command"))
            self.assertEqual(r.state()["goal"]["text"], "write three files")
            self.assertEqual(r.tool("goal", "set", "-", input="from stdin\n").returncode, 0)
            self.assertEqual(r.state()["goal"]["text"], "from stdin")
            self.assertEqual(r.state()["goal"]["limit"], 10)
            self.assertEqual(r.tool("goal", "set", input="").returncode, 2)    # empty
            self.assertEqual(r.tool("goal", "set", "--limit", "0", "x").returncode, 2)
            self.assertEqual(r.tool("goal", "set", "--limit", "x", "y").returncode, 2)
            self.assertEqual(r.tool("goal", "set", "--what", "y").returncode, 2)
            self.assertEqual(r.tool("goal", "pause", "lunch").stdout, "goal paused\n")
            self.assertEqual((r.state()["goal"]["status"], r.state()["goal"]["reason"]), ("paused", "lunch"))
            self.assertEqual(r.tool("goal", "resume", "x").returncode, 2)
            self.assertEqual(r.tool("goal", "resume").stdout, "goal active\n")
            res = r.tool("goal", "done", "--abandoned", "no", "disk")
            self.assertEqual(res.stdout, "goal abandoned\n")
            self.assertEqual(r.state()["goal"]["reason"], "no disk")
            self.assertEqual(r.tool("goal", "done").stdout, "goal done\n")
            self.assertEqual(r.tool("goal", "clear").stdout, "goal cleared\n")
            self.assertIsNone(r.state()["goal"])
            for sub in ("done", "pause", "resume"):
                res = r.tool("goal", sub)
                self.assertEqual(res.returncode, 1, sub)
                self.assertIn("there is no goal", res.stderr)
            self.assertEqual(r.tool("goal", "clear").stdout, "no goal\n")
            self.assertIn("usage: goal get [--json] | set", r.tool("goal", "-h").stdout)
            self.assertIn("usage: goal set [--limit N]", r.tool("goal", "set", "-h").stdout)
            self.assertEqual(r.tool("goal", "nope").returncode, 2)       # round 8: goal nope = goal get nope
            self.assertEqual(r.agent.conv.count, 0)

    def test_away_registered(self):
        reg = helper.Running().make_only().reg
        self.assertEqual({c.sub: c.away for c in reg.subs("goal")},
                         {"get": "read", "set": "spool", "done": "spool", "pause": "spool", "resume": "spool",
                          "clear": "spool"})

    def test_saved_and_loaded(self):
        with helper.Running() as r:
            r.on_loop(lambda: r.agent.loop.pause())
            r.tool("goal", "set", "keep", "me")
            self.assertTrue(r.state()["dirty"])
            r.call("ctl", "save")
            with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                self.assertEqual(json.loads(f.readline())["parts"]["goal"]["text"], "keep me")
            r.tool("goal", "clear")
            r.call("ctl", "load")
            self.assertEqual(r.state()["goal"]["text"], "keep me")
            self.assertEqual(r.state()["goal"]["status"], "active")
            r.agent.parts["goal"].load({"text": 3})        # not readable: forgotten
            self.assertIsNone(r.state()["goal"])


class TestReminders(unittest.TestCase):
    def test_reminded_until_the_limit_then_paused(self):
        log = []
        core.text.sink = log.append
        try:
            with helper.Running() as r:                      # echo brain: never marks it done
                res = r.tool("goal", "set", "--limit", "2", "count", "to", "three")
                self.assertEqual(res.stdout, "goal set (started): count to three\n")
                r.wait(lambda: r.state()["goal"]["status"] == "paused", what="paused")
                time.sleep(0.2)
                u = users(r)
                self.assertEqual(len(u), 3)
                self.assertTrue(u[0].startswith("[goal] New goal: count to three\n"))
                self.assertTrue(u[1].startswith("[goal] Reminder 1 of 2: your goal is not done yet.\nGoal: count"))
                self.assertIn('call the tool goal with {"op": "done"}', u[2])
                g = r.state()["goal"]
                self.assertEqual((g["reminders"], g["changed_by"]), (2, "goal"))
                self.assertIn("reminded 2 times", g["reason"])
                self.assertTrue(any("goal: paused after 2 reminders" in x for x in log))
                r.tool("goal", "resume")                     # count from 0, starts again
                r.wait(lambda: r.state()["goal"]["status"] == "paused" and r.agent.conv.count == 6)
        finally:
            core.text.sink = None

    def test_model_marks_it_done(self):
        brain = FakeBrain([tool_msg("goal", {"op": "get"}), {"content": "made a.txt"},
                           tool_msg("goal", {"op": "done", "reason": "all made"}), {"content": "finished"}])
        with helper.Running(brain) as r:
            r.tool("goal", "set", "make", "files")
            r.wait(lambda: r.state()["goal"]["status"] == "done", what="done")
            r.wait(lambda: r.state()["stage"] == "idle" and not r.agent.loop.busy())
            time.sleep(0.2)
            self.assertEqual(r.agent.conv.count, 2)                   # start + one reminder; none after done
            tools = [x["msg"]["content"] for x in r.agent.conv.records if x["msg"]["role"] == "tool"]
            self.assertTrue(tools[0].startswith("goal: make files\nstatus: active"), tools[0])
            self.assertTrue(tools[1].startswith("ok: goal: make files; status: done (all made)"), tools[1])
            self.assertEqual((r.state()["goal"]["set_by"], r.state()["goal"]["changed_by"]), ("command", "model"))

    def test_model_tool_errors_and_set(self):
        brain = FakeBrain([tool_msg("goal", {"op": "done"}), tool_msg("goal", {"op": "fly"}, "c2"),
                           tool_msg("goal", {}, "c3"), tool_msg("goal", {"op": "set", "text": "a", "limit": 1}, "c4"),
                           {"content": "ok"}])
        with helper.Running(brain) as r:
            r.call("ask", "go")
            r.wait(lambda: r.agent.conv.count == 2, what="the reminder turn")
            tools = [x["msg"]["content"] for x in r.agent.conv.records if x["msg"]["role"] == "tool"]
            self.assertEqual(tools[:3], ["error: there is no goal", "error: op must be one of get, set, done, pause, "
                                         "resume", "error: goal needs the argument 'op'"])
            self.assertTrue(users(r)[1].startswith("[goal] Reminder 1 of 1"))
            r.wait(lambda: r.state()["goal"]["status"] == "paused")

    def test_no_reminder_after_a_failed_turn(self):
        with helper.Running(FakeBrain([BrainError("down")])) as r:
            r.tool("goal", "set", "x")
            r.wait(lambda: r.agent.loop.failed_turns == 1)
            time.sleep(0.3)
            self.assertEqual((r.agent.conv.count, r.state()["goal"]["reminders"]), (1, 0))
            self.assertEqual(r.state()["goal"]["status"], "active")

    def test_no_reminder_while_paused_and_people_first(self):
        with helper.Running(FakeBrain(delay=0.3)) as r:
            r.tool("goal", "set", "--limit", "1", "g")       # starts: turn 1
            r.wait(lambda: r.state()["stage"] == "thinking")
            r.tool("say", "a person")                        # queued behind it: no reminder in between
            r.wait(lambda: r.state()["goal"]["status"] == "paused", 10)
            u = users(r)
            self.assertEqual([x[:13] for x in u], ["[goal] New go", "a person", "[goal] Remind"])
        with helper.Running(FakeBrain(delay=0.3)) as r:
            r.tool("goal", "set", "g")
            r.wait(lambda: r.state()["stage"] == "thinking")
            r.on_loop(lambda: r.agent.loop.pause())          # the turn ends; the agent is paused: no reminder
            r.wait(lambda: r.state()["turns"] == 1)
            time.sleep(0.3)
            self.assertEqual((r.state()["turns"], r.state()["goal"]["reminders"]), (1, 0))
            self.assertEqual(r.tool("goal", "resume").stdout, "goal active\n")   # paused agent: not started


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
