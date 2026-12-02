#!/usr/bin/env python3
"""The model's tools (shell, read, write, edit) in a turn; the cwd; no limit per turn.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import asyncio
import json
import os
import subprocess
import sys
import threading
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base, Round5  # noqa: E402
from helper_sock import (agentd, HERE, ENV, request, ctl, state, dump, kill_marked, slurp, wait_for,  # noqa: E402
                         wait_up, InProc, call)


class Endless:
    """A brain that asks for one more tool call every time (a model that never stops)."""

    def __init__(self):
        self.calls, self.spawned = 0, 0

    def describe(self):
        return {"fake": True, "calls": self.calls}

    async def __call__(self, messages, tools):
        self.calls += 1
        await asyncio.sleep(0.002)
        return {"role": "assistant", "content": None,
                "tool_calls": [call("read", {"path": "no-such-file"}, "e%d" % self.calls)]}


class TestToolLoop(Base):
    def test_shell_read_write_edit(self):
        ws = os.path.join(self.tmp, "ws")
        os.mkdir(ws)
        with open(os.path.join(ws, "latin1.txt"), "wb") as f:
            f.write(b"caf\xe9 one\n")
        script = [
            {"content": None, "tool_calls": [call("write", {"path": "a.txt", "content": "one two\n"}, "w"),
                                             call("edit", {"path": "a.txt", "old_string": "two",
                                                           "new_string": "three"}, "e")]},
            {"content": None, "tool_calls": [call("read", {"path": "a.txt"}, "r"),
                                             call("shell", {"command": "cat a.txt; echo err >&2; exit 3"}, "s")]},
            {"content": None, "tool_calls": [call("edit", {"path": "a.txt", "old_string": "zzz", "new_string": ""}),
                                             call("nope", {}), call("read", {"path": "missing"}),
                                             {"id": "b", "function": {"name": "shell", "arguments": "{bad"}}]},
            {"content": None, "tool_calls": [   # M1: these used to fail the whole turn
                call("edit", {"path": "latin1.txt", "old_string": "one", "new_string": "two"}, "l"),
                {"id": "u", "function": {"name": "write", "arguments":
                                         '{"path": "s.txt", "content": "bad \\ud800 surrogate"}'}},
                call("write", {"path": "x.txt"}, "k"),
                call("shell", {"command": "echo hi", "timeout_s": float("nan")}, "n"),
                call("shell", {"command": "echo hi", "timeout_s": -1}, "m")]},
            {"content": "all done"},
        ]
        brain = agentd.FakeBrain(script)
        with InProc(self.d, brain, cwd=ws):
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"})[-1]["answer"], "all done")
            hist = dump(self.d)
            ctl(self.d, "save")                                          # surrogates are gone: save works
        self.assertEqual(slurp(os.path.join(ws, "a.txt")), "one three\n")
        tools = [h["msg"] for h in hist if h["msg"]["role"] == "tool"]
        self.assertEqual(tools[0]["content"], "wrote 8 bytes to a.txt")
        self.assertEqual(tools[1]["content"], "edited a.txt")
        self.assertEqual(tools[2]["content"], "one three\n")
        self.assertEqual(json.loads(tools[3]["content"]),
                         {"exit_code": 3, "stdout": "one three\n", "stderr": "err\n"})
        self.assertIn("found 0 times", tools[4]["content"])
        self.assertIn("no such tool", tools[5]["content"])
        self.assertTrue(tools[6]["content"].startswith("error: "))
        self.assertEqual(tools[7]["content"], "error: arguments are not JSON")
        self.assertIn("not UTF-8 text", tools[8]["content"])
        self.assertTrue(tools[9]["content"].startswith("wrote "), tools[9])
        self.assertEqual(tools[10]["content"], "error: write needs the argument 'content'")
        for t in tools[11:13]:                                        # bad timeouts: default used, not "nan s"
            self.assertEqual(json.loads(t["content"]), {"exit_code": 0, "stdout": "hi\n", "stderr": ""})
        self.assertEqual([t["tool_call_id"] for t in tools[:4]], ["w", "e", "r", "s"])
        self.assertEqual(len(brain.calls), 5)
        self.assertEqual(brain.calls[4][-1]["role"], "tool")      # results were sent back to the model

    def test_shell_timeout_cap_fifo_and_background(self):
        os.mkfifo(os.path.join(self.tmp, "fifo"))
        tag = "3%05d" % (os.getpid() % 100000)
        self.addCleanup(kill_marked, "sleep %s" % tag)                  # even if an assertion below fails
        script = [{"content": None, "tool_calls": [
            call("shell", {"command": "sleep 30 & sleep 30", "timeout_s": 0.5}, "t"),
            call("shell", {"command": "head -c 200000 /dev/zero"}, "c"),
            call("write", {"path": "fifo", "content": "x"}, "f"),
            call("read", {"path": "fifo"}, "g"),
            call("shell", {"command": "sleep %s1 & echo started" % tag}, "b"),           # M5
            call("shell", {"command": "setsid sleep %s2 >/dev/null 2>&1 & echo setsid" % tag}, "z"),
            call("shell", {"command": "setsid sleep %s3 & echo holds-pipe" % tag}, "h")]},
            {"content": "ok"}]
        with InProc(self.d, agentd.FakeBrain(script), output_cap=1000, shell_timeout=20) as ip:
            fd0 = len(os.listdir("/proc/self/fd"))
            t0 = time.monotonic()
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"}, timeout=30)[-1]["answer"], "ok")
            self.assertLess(time.monotonic() - t0, 5)
            tools = [h["msg"]["content"] for h in dump(self.d) if h["msg"]["role"] == "tool"]
            self.assertLessEqual(len(os.listdir("/proc/self/fd")), fd0)       # no pipe kept open
            self.assertEqual(ip.agent.parts["shell"].spawned, 5)
        t = json.loads(tools[0])
        self.assertEqual(t["exit_code"], None)
        self.assertIn("killed after 0.5 s", t["timed_out"])
        c = json.loads(tools[1])
        self.assertEqual((len(c["stdout"]), c["exit_code"]), (1000, 0))
        self.assertIn("truncated", c)
        self.assertTrue(tools[2].startswith("error: "), tools[2])
        self.assertTrue(tools[3].startswith("error: "), tools[3])
        b = json.loads(tools[4])
        self.assertEqual((b["exit_code"], b["stdout"]), (0, "started\n"))
        self.assertIn("killed", b["background"])
        for t, out in ((tools[5], "setsid\n"), (tools[6], "holds-pipe\n")):  # a new session does not escape
            t = json.loads(t)
            self.assertEqual((t["stdout"], t["background"]),
                             (out, "1 process(es) the command left running were killed when its shell exited"))
        left = subprocess.run(["pgrep", "-f", "sleep %s" % tag], capture_output=True, text=True).stdout.split()
        self.assertEqual(left, [])

    def test_failed_turns_keep_their_work(self):
        brain = agentd.FakeBrain([{"content": None, "tool_calls": [call("shell", {"command": "echo did-it"})]}] * 3
                                 + [agentd.BrainError("HTTP 500 from x: boom")])
        with InProc(self.d, brain):
            r = self.tool("ask", "loop")                                 # brain error after 3 tool rounds
            self.assertEqual(r.returncode, 1)
            self.assertIn("brain_error: HTTP 500 from x: boom", r.stderr)
            self.assertEqual(len(brain.calls), 4)
            st = state(self.d)
            self.assertEqual((st["turns"], st["failed_turns"], st["dirty"]), (1, 1, True))
            roles = [r["msg"]["role"] for r in dump(self.d)]
            self.assertEqual(roles, ["user"] + ["assistant", "tool"] * 3 + ["assistant"])
            note = dump(self.d)[-1]["msg"]["content"]
            self.assertIn("Turn 1 ended without an answer: brain_error", note)     # kept with a note
            self.assertEqual(self.tool("ask", "y").stdout, "echo: y\n")  # and the agent goes on
            self.assertEqual([m["role"] for m in brain.calls[-1]][-3:], ["tool", "assistant", "user"])


class TestRound5(Round5):
    """Round 5: no --ws (tools work in the cwd), no limit per turn, save and load take a directory."""

    # ---- 1. the cwd is where the tools work
    def test_tools_run_in_cwd(self):
        work = os.path.join(self.tmp, "work")
        os.mkdir(work)
        p = self.start_proc(cwd=work)
        st = wait_up(self.d, proc=p)
        self.assertEqual(st["cwd"], work)
        self.assertEqual(self.tool("ask", "SH:pwd", cwd="/").stdout.strip(),
                         "after tool: " + json.dumps({"exit_code": 0, "stdout": work + "\n", "stderr": ""}))
        r = self.tool("ask", 'TOOL:write {"path": "w.txt", "content": "x"}', cwd="/")
        self.assertIn("wrote 1 bytes to w.txt", r.stdout)
        self.assertEqual(slurp(os.path.join(work, "w.txt")), "x")
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "w.txt")))
        self.tool("ctl", "stop")
        self.assertEqual(p.wait(10), 0)
        for gone in (["--ws", self.tmp], ["--max-rounds", "3"]):               # both options are gone
            r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo"]
                               + gone, capture_output=True, text=True, env=ENV, timeout=10)
            self.assertEqual(r.returncode, 2, gone)
            self.assertIn("unrecognized arguments", r.stderr)
        for sub in ("core", "parts"):                 # the program is core/ and parts/ since round 7
            for f in sorted(os.listdir(os.path.join(HERE, sub))):
                if f.endswith(".py"):
                    self.assertNotIn("round_cap", slurp(os.path.join(HERE, sub, f)), f)

    # ---- 2. no limit on model calls per turn
    def test_no_cap_and_cancel_stops_an_endless_turn(self):
        script = [{"content": None, "tool_calls": [call("read", {"path": "nothing"}, "r%d" % i)]}
                  for i in range(60)] + [{"content": "done after 60"}]
        brain = agentd.FakeBrain(script)
        with InProc(self.d, brain):
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"}, timeout=60)[-1]["answer"], "done after 60")
            self.assertEqual(len(brain.calls), 61)
            self.assertEqual([r["msg"]["role"] for r in dump(self.d)], ["user"] + ["assistant", "tool"] * 60
                             + ["assistant"])
            self.assertIsNone(state(self.d)["rounds"])                          # idle: no turn, no count
        endless = Endless()
        d2 = os.path.join(self.tmp, "bob2")
        with InProc(d2, endless):
            res = {}
            th = threading.Thread(target=lambda: res.update(out=request(d2, {"op": "ask", "text": "x"},
                                                                            timeout=60)[-1]))
            th.start()
            wait_for(lambda: (state(d2)["rounds"] or 0) >= 100, 20, "100 rounds")   # past any old cap
            st = state(d2)
            self.assertEqual(st["current"], 1)
            c = ctl(d2, "cancel")[-1]
            th.join(10)
            self.assertEqual((c["status"], res["out"]["status"]), ("cancelled", "cancelled"))
            n = endless.calls
            time.sleep(0.3)
            self.assertEqual(endless.calls, n)                                  # it really stopped
            self.assertIsNone(state(d2)["rounds"])
            self.assertIn("Turn 1 ended without an answer: cancelled", dump(d2)[-1]["msg"]["content"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
