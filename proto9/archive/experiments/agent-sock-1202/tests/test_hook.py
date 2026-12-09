#!/usr/bin/env python3
"""parts/hook.py: hook ls/get/add/rm/reset; a hook gets the event as one JSON line and no API key; tool_before
hooks block on a non-zero exit or a time-out; ctl cancel and ctl stop kill running hooks and what they started."""
import json
import os
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402


def tool_msg(name, args, cid="c1"):
    return {"content": None, "tool_calls": [{"id": cid, "type": "function",
                                             "function": {"name": name, "arguments": json.dumps(args)}}]}


def script(d, name, body):
    p = os.path.join(d, name)
    with open(p, "w") as f:
        f.write("#!/bin/sh\n" + body + "\n")
    os.chmod(p, 0o755)
    return p


def alive(marker):
    return subprocess.run(["pgrep", "-f", "^" + marker], capture_output=True).returncode == 0


def tool_results(r):
    return [x["msg"]["content"] for x in r.agent.conv.records if x["msg"]["role"] == "tool"]


class TestHookCommands(unittest.TestCase):
    def test_add_ls_get_rm_reset(self):
        with helper.Running() as r:
            self.assertEqual((r.tool("hook").stdout, r.tool("hook").returncode), ("no hooks\n", 0))
            script(r.tmp, "h.sh", "exit 0")
            res = r.tool("hook", "add", "--event", "nope", "./h.sh")
            self.assertEqual(res.returncode, 2)
            self.assertIn("no event 'nope'; events: start, queued, turn_start", res.stderr)
            self.assertEqual(r.tool("hook", "add", "--event", "idle", "./missing.sh").returncode, 1)
            self.assertIn("no such file", r.tool("hook", "add", "--event", "idle", "./missing.sh").stderr)
            with open(os.path.join(r.tmp, "plain"), "w"):
                pass
            self.assertIn("not an executable", r.tool("hook", "add", "--event", "idle", "./plain").stderr)
            self.assertIn("not found in PATH", r.tool("hook", "add", "--event", "idle", "no-such-prog-x").stderr)
            self.assertEqual(r.tool("hook", "add", "./h.sh").returncode, 2)          # no --event
            self.assertEqual(r.tool("hook", "add", "--event", "idle").returncode, 2)  # no program
            self.assertEqual(r.tool("hook", "add", "--event=idle", "--timeout-s", "0", "./h.sh").returncode, 2)
            self.assertEqual(r.tool("hook", "add", "--event", "idle", "-n", "a b", "./h.sh").returncode, 2)
            sub = os.path.join(r.tmp, "sub")
            os.mkdir(sub)
            res = r.tool("hook", "add", "--event", "idle", "../h.sh", "-x", "--y", cwd=sub)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout, "added idle-h.sh        idle         %s/h.sh -x --y\n" % r.tmp)
            self.assertEqual(r.tool("hook", "add", "--event", "idle", "-n", "idle-h.sh", "./h.sh").returncode, 1)
            r.tool("hook", "add", "--event", "idle", "./h.sh")                       # idle-h.sh-2
            r.tool("hook", "add", "--event", "tool_before", "--name=t1", "--timeout-s", "2.5", "true")
            self.assertEqual([h["name"] for h in json.loads(r.tool("hook", "ls", "--json").stdout)],
                             ["idle-h.sh", "idle-h.sh-2", "t1"])
            self.assertIn("runs 0, failures 0", r.tool("hook", "ls", "-l").stdout)
            g = json.loads(r.tool("hook", "get", "t1").stdout)
            self.assertEqual((g["event"], g["timeout_s"], g["argv"][0]), ("tool_before", 2.5, "/usr/bin/true"))
            self.assertEqual(r.tool("hook", "get", "zz").returncode, 1)
            self.assertEqual(r.tool("hook", "rm", "t1").stdout, "removed t1\n")
            self.assertEqual(r.tool("hook", "rm", "t1").returncode, 1)
            self.assertEqual(len(r.state()["hooks"]["hooks"]), 2)
            r.call("ctl", "save")
            with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                saved = json.loads(f.readline())["parts"]["hook"]
            self.assertEqual([(h["name"], h["argv"][1:]) for h in saved], [("idle-h.sh", ["-x", "--y"]),
                                                                            ("idle-h.sh-2", [])])
            self.assertEqual(r.tool("hook", "reset").stdout, "removed 2 hook(s)\n")
            r.call("ctl", "load")
            self.assertEqual(len(r.state()["hooks"]["hooks"]), 2)
            self.assertIn("usage: hook ls [-l | --json] | get NAME", r.tool("hook", "-h").stdout)
        self.assertEqual({c.sub: c.away for c in helper.Running().make_only().reg.subs("hook")},
                         {"ls": "read", "get": "read", "add": "spool", "rm": "spool", "reset": "spool"})


class TestHookRuns(unittest.TestCase):
    def test_turn_end_gets_the_event_and_no_key(self):
        os.environ["OPENAI_API_KEY"] = "sk-test-secret"
        try:
            with helper.Running() as r:
                script(r.tmp, "log.sh", 'cat >> events.jsonl; env > env.txt; echo "to stderr" >&2; exit 3')
                r.tool("hook", "add", "--event", "turn_end", "./log.sh")
                r.call("ask", "hello")
                r.wait(lambda: r.state()["hooks"]["hooks"][0]["runs"] == 1, what="the hook ran")
                with open(os.path.join(r.tmp, "events.jsonl")) as f:
                    ev = json.loads(f.read())
                self.assertEqual((ev["event"], ev["hook"]), ("turn_end", "turn_end-log.sh"))
                self.assertEqual(ev["data"], {"id": 1, "status": "done", "answer": "echo: hello"})
                with open(os.path.join(r.tmp, "env.txt")) as f:
                    env = f.read()
                self.assertNotIn("sk-test-secret", env)
                self.assertIn("AOS_HOOK_EVENT=turn_end", env)
                h = r.state()["hooks"]["hooks"][0]
                self.assertEqual((h["failures"], h["last"]["exit"], h["last"]["stderr"]), (1, 3, "to stderr"))
                self.assertIsInstance(h["last"]["ms"], int)
                self.assertEqual(r.agent.conv.count, 1)                  # the turn was not affected
        finally:
            os.environ.pop("OPENAI_API_KEY", None)

    def test_tool_before_blocks(self):
        brain = FakeBrain([tool_msg("shell", {"command": "rm -rf x"}), tool_msg("shell", {"command": "echo hi"}),
                           {"content": "done"}])
        with helper.Running(brain) as r:
            script(r.tmp, "guard.sh", 'if grep -q "rm -rf"; then echo "no rm -rf here"; exit 1; fi')
            r.tool("hook", "add", "--event", "tool_before", "-n", "no-rm", "./guard.sh")
            r.call("ask", "go")
            res = tool_results(r)
            self.assertEqual(res[0], "error: blocked by hook no-rm (exit 1): no rm -rf here")
            self.assertEqual(json.loads(res[1])["stdout"], "hi\n")
            h = r.state()["hooks"]["hooks"][0]
            self.assertEqual((h["runs"], h["failures"], h["blocked"]), (2, 1, 1))

    def test_time_out_blocks_and_nothing_is_left(self):
        brain = FakeBrain([tool_msg("shell", {"command": "echo hi"}), {"content": "done"}])
        with helper.Running(brain) as r:
            script(r.tmp, "slow.sh", "sleep 31.4159 & sleep 31.4159")
            r.tool("hook", "add", "--event", "tool_before", "--timeout-s", "0.5", "./slow.sh")
            t = time.monotonic()
            r.call("ask", "go")
            self.assertLess(time.monotonic() - t, 5)
            self.assertEqual(tool_results(r)[0], "error: blocked by hook tool_before-slow.sh (timed out after "
                                                 "0.5 s): (no output)")
            self.assertEqual(r.state()["hooks"]["hooks"][0]["timeouts"], 1)
            self.assertFalse(alive("sleep 31.4159"))

    def test_cancel_kills_a_running_hook(self):
        with helper.Running() as r:
            script(r.tmp, "slow.sh", "sleep 32.4159")
            r.tool("hook", "add", "--event", "turn_start", "--timeout-s", "60", "./slow.sh")
            r.tool("say", "hi")
            r.wait(lambda: r.state()["hooks"]["hooks"][0]["running"], what="the hook runs")
            r.wait(lambda: alive("sleep 32.4159"), what="the sleep")
            t = time.monotonic()
            self.assertEqual(r.call("ctl", "cancel")[-1]["status"], "cancelled")
            self.assertLess(time.monotonic() - t, 5)
            self.assertFalse(alive("sleep 32.4159"))
            self.assertIn("killed", r.state()["hooks"]["hooks"][0]["last"]["problem"])

    def test_stop_kills_background_hooks(self):
        r = helper.Running()
        with r:
            script(r.tmp, "slow.sh", "sleep 33.4159")
            r.tool("hook", "add", "--event", "idle", "--timeout-s", "60", "./slow.sh")
            r.tool("hook", "add", "--event", "idle", "--timeout-s", "60", "./slow.sh")   # waits behind it
            r.call("ask", "hi")
            r.wait(lambda: alive("sleep 33.4159"), what="the hook runs")
            self.assertEqual(r.state()["hooks"]["waiting"], 0)
            t = time.monotonic()
        self.assertLess(time.monotonic() - t, 6)
        self.assertFalse(alive("sleep 33.4159"))


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
