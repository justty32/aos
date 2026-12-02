#!/usr/bin/env python3
"""The shell tool kills what a command leaves running; timeouts; cancel in the middle of calls.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import json
import os
import signal
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Round4  # noqa: E402
from helper_sock import (agentd, request, dump, kill_marked, wait_for, wait_up, InProc, call,  # noqa: E402
                         message_problems)


class TestRound4(Round4):
    """The second review's findings (round 4): M1-M3 and the small ones."""

    # ---- M2
    def test_shell_kills_every_descendant(self):
        tag = "5%05d" % (os.getpid() % 100000)
        self.addCleanup(kill_marked, "sleep %s" % tag)
        cmds = [("timeout 4000 sleep %s1" % tag, 1),                    # GNU timeout: its own process group
                ("bash -c 'set -m; sleep %s2 & echo started'" % tag, None),
                ("python3 -c \"import subprocess; subprocess.Popen(['sleep', '%s3'], start_new_session=True)\""
                 % tag, None),
                ("python3 -c \"import os, subprocess; subprocess.Popen(['sleep', '%s4'], "
                 "preexec_fn=lambda: os.setpgid(0, 0))\"" % tag, None),
                ("setsid -f sleep %s5 >/dev/null 2>&1" % tag, None),
                ("sh -c '(sleep %s6 &) &'" % tag, None),                 # double fork: re-parented to the guard
                ("grep SigIgn /proc/self/status", None),                 # no signal ignored (Low 1)
                ("kill -TERM $PPID; sleep %s7" % tag, None),             # the command signals the guard
                ("kill -KILL $PPID; echo guard gone", None)]             # ...or kills it: no promise then
        script = [{"content": None, "tool_calls": [
            call("shell", dict({"command": c}, **({"timeout_s": t} if t else {})), "s%d" % i)
            for i, (c, t) in enumerate(cmds)]}, {"content": "ok"}]
        with InProc(self.d, agentd.FakeBrain(script), cwd=self.tmp):
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"}, timeout=60)[-1]["answer"], "ok")
            res = [json.loads(h["msg"]["content"]) for h in dump(self.d) if h["msg"]["role"] == "tool"]
        self.assertEqual(res[0]["timed_out"], "killed after 1 s")
        for r in res[1:6]:
            self.assertEqual(r["exit_code"], 0, r)
            self.assertIn("were killed when its shell exited", r["background"])
        self.assertEqual(res[6]["stdout"], "SigIgn:\t0000000000000000\n")
        self.assertIn("got a signal (from the command itself?) and killed", res[7]["killed"])
        self.assertIn("may still be running", res[8]["warning"])                  # never "killed" then
        self.assertNotIn("background", res[8])
        time.sleep(0.3)
        self.assertEqual(subprocess.run(["pgrep", "-f", "sleep %s" % tag], capture_output=True).stdout, b"")

    def test_foreground_timeout_dies_on_cancel_stop_sigkill_sighup(self):
        tag = "6%05d" % (os.getpid() % 100000)
        self.addCleanup(kill_marked, "sleep %s" % tag)

        def running(n):
            return subprocess.run(["pgrep", "-f", "sleep %s%d" % (tag, n)], capture_output=True).stdout != b""

        def started(n):                     # the sleep itself: the ask tool's own command line has "sleep TAG" too
            return subprocess.run(["pgrep", "-f", "^sleep %s%d" % (tag, n)], capture_output=True).stdout != b""
        for n, how in enumerate(("cancel", "stop", "SIGKILL", "SIGHUP")):
            p = self.start_proc()
            wait_up(self.d, proc=p)
            a = self.ask_bg("SH:timeout 4000 sleep %s%d" % (tag, n))
            wait_for(lambda: started(n), 5, "the command")
            if how == "cancel":
                self.assertEqual(self.tool("ctl", "cancel").stdout, "cancelled turn 1\n")
                a.communicate(timeout=10)
                wait_for(lambda: not running(n), 3, "the command to die on cancel")
                self.tool("ctl", "stop")
            elif how == "stop":
                self.assertEqual(self.tool("ctl", "stop").returncode, 0)
            elif how == "SIGKILL":
                p.kill()
            else:
                p.send_signal(signal.SIGHUP)
            self.assertEqual(p.wait(10), -9 if how == "SIGKILL" else 0, how)
            a.communicate(timeout=10)
            wait_for(lambda: not running(n), 3, "the command to die (%s)" % how)

    # ---- small ones
    def test_timeout_strings_and_duplicate_ids_on_cancel(self):
        flag = os.path.join(self.tmp, "second-started")
        script = [{"content": None, "tool_calls": [
            call("shell", {"command": "sleep 30", "timeout_s": "1"}, "a"),       # numeric string: used
            call("shell", {"command": "echo x", "timeout_s": "soon"}, "b"),     # not a number: error
            call("shell", {"command": "echo x", "timeout_s": [1]}, "c")]},
            {"content": "t"},
            {"content": None, "tool_calls": [call("shell", {"command": "echo one"}, "dup"),     # same id twice
                                             call("shell", {"command": "touch %s; sleep 30" % flag}, "dup"),
                                             call("shell", {"command": "echo three"}, "z")]}]
        brain = agentd.FakeBrain(script)
        with InProc(self.d, brain, cwd=self.tmp):
            self.assertEqual(request(self.d, {"op": "ask", "text": "t"}, timeout=30)[-1]["answer"], "t")
            tools = [h["msg"]["content"] for h in dump(self.d) if h["msg"]["role"] == "tool"]
            self.assertEqual(json.loads(tools[0])["timed_out"], "killed after 1 s")
            self.assertEqual(tools[1], "error: bad arguments for shell: timeout_s must be a number of seconds, "
                                       "got 'soon'")
            self.assertEqual(tools[2], "error: bad arguments for shell: timeout_s must be a number of seconds, "
                                       "got list")
            a = self.ask_bg("cancel me during the 2nd of 3 calls")
            wait_for(lambda: os.path.exists(flag), 10, "the second call")
            self.assertEqual(self.tool("ctl", "cancel").stdout, "cancelled turn 2\n")
            a.communicate(timeout=10)
            turn = [r["msg"] for r in dump(self.d) if r["turn"] == 2]
            self.assertEqual([m["role"] for m in turn], ["user", "assistant", "tool", "tool", "tool", "assistant"])
            self.assertEqual([m["tool_call_id"] for m in turn[2:5]], ["dup", "dup", "z"])
            self.assertEqual(json.loads(turn[2]["content"])["stdout"], "one\n")
            for m in turn[3:5]:
                self.assertIn("the turn ended before this call finished", m["content"])
            self.assertEqual(self.tool("ask", "next").stdout, "echo: next\n")
            self.assertEqual(message_problems(brain.calls[-1]), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
