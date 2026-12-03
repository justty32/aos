#!/usr/bin/env python3
"""The tools in the agent's directory (say, ask, ctl, *.out) and requests on its socket.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import json
import os
import socket
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base  # noqa: E402
from helper_sock import agentd, ENV, request, state, dump, users, slurp, wait_for, InProc  # noqa: E402


class TestTools(Base):
    def test_say_ask_ctl_tools(self):
        with InProc(self.d, agentd.FakeBrain()):
            r = self.tool("say", "hello")
            self.assertEqual((r.returncode, r.stdout), (0, "1\n"))
            r = self.tool("ask", "how", "are", "you")
            self.assertEqual((r.returncode, r.stdout), (0, "echo: how are you\n"))
            st = json.loads(self.tool("ctl", "state", "--json").stdout)
            self.assertEqual((st["stage"], st["queue"], st["turns"], st["autosave"], st["dirty"]),
                             ("idle", 0, 2, None, True))
            r = subprocess.run([self.p("ask")], input="from stdin", capture_output=True, text=True, env=ENV)
            self.assertEqual(r.stdout, "echo: from stdin\n")
            lines = [json.loads(x) for x in self.tool("ctl", "dump").stdout.splitlines()]
            self.assertEqual([(x["turn"], x["msg"]["role"]) for x in lines],
                             [(1, "user"), (1, "assistant"), (2, "user"), (2, "assistant"),
                              (3, "user"), (3, "assistant")])
            self.assertEqual(self.tool("ctl").returncode, 2)                     # no command
            r = self.tool("ctl", "dance")
            self.assertEqual(r.returncode, 1)
            self.assertIn("save [DIR], load [DIR], dump, state [--json], cancel, stop, autosave", r.stderr)
            for bad in (["autosave"], ["autosave", "-1"], ["autosave", "0.5"], ["autosave", "soon"], ["dump", "now"]):
                self.assertEqual(self.tool("ctl", *bad).returncode, 1, bad)
            self.assertEqual(self.tool("ctl", "autosave", "30").stdout,
                             "autosave every 30 s (only when there is something new)\n")
            self.assertEqual(self.tool("ctl", "autosave", "off").stdout, "autosave off\n")
            self.assertEqual(self.tool("ctl", "cancel").stdout, "no turn in progress; nothing cancelled\n")
            self.assertEqual(self.tool("state.out", "x").returncode, 2)
            r = self.tool("ctl", "stop")
            self.assertEqual((r.returncode, r.stdout), (0, "stopped\n"))
        self.assertFalse(os.path.exists(self.p("sock")))
        self.assertFalse(os.path.exists(self.sf))        # stop without autosave: no save

    def test_tool_arguments_and_input(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(self.tool("say", "what", "does", "-h", "mean").stdout, "1\n")
            self.assertEqual(self.tool("say", "grep", "-v", "foo").stdout, "2\n")
            self.assertEqual(self.tool("ask", "--", "-v").stdout, "echo: -v\n")
            r = self.tool("ask", "-v", "--", "-h")
            self.assertEqual(r.stdout, "echo: -h\n")
            self.assertIn('"event": "started"', r.stderr)
            self.assertEqual(self.tool("ask", "--help me please").returncode, 2)     # unknown option
            self.assertIn("usage: ask", self.tool("ask", "-h", "ignored").stdout)
            self.assertEqual(self.tool("ctl", "--", "state").returncode, 0)
            self.assertEqual(self.tool("ctl", "-v", "save").returncode, 2)          # -v is for say/ask
            wait_for(lambda: state(self.d)["turns"] == 4, what="4 turns")
            self.assertEqual(users(self.d), ["what does -h mean", "grep -v foo", "-v", "-h"])
            r = subprocess.run([self.p("say"), b"caf\xe9"], capture_output=True, env=ENV)
            self.assertEqual((r.returncode, r.stderr), (2, b"say: error: an argument is not valid UTF-8 text\n"))
            r = subprocess.run([self.p("say")], input=b"caf\xe9", capture_output=True, env=ENV)
            self.assertEqual((r.returncode, r.stderr), (2, b"say: error: stdin is not valid UTF-8 text\n"))
            r = subprocess.run([self.p("say")], input=b"x" * 3000000, capture_output=True, env=ENV, timeout=20)
            self.assertEqual(r.returncode, 1)                                       # the agent's own BadRequest
            self.assertIn(b"say: error: BadRequest: request line longer than 1048576 bytes", r.stderr)
            self.assertEqual(len(users(self.d)), 4)

    def test_tools_from_odd_places(self):
        with InProc(self.d, agentd.FakeBrain()):
            r = subprocess.run([self.p("ask"), "x"], cwd="/", capture_output=True, text=True, env=ENV)
            self.assertEqual(r.stdout, "echo: x\n")
            rel = os.path.relpath(self.p("state.out"), self.tmp)
            r = subprocess.run(["./" + rel], cwd=self.tmp, capture_output=True, text=True, env=ENV)
            self.assertEqual(r.returncode, 0)
            link = os.path.join(self.tmp, "bob-ask")
            os.symlink(self.p("ask"), link)
            r = subprocess.run([link, "via link"], cwd="/", capture_output=True, text=True, env=ENV)
            self.assertEqual(r.stdout, "echo: via link\n")
            unread = os.path.join(self.tmp, "unreadable")
            os.mkdir(unread, 0o111)
            r = subprocess.run([self.p("state.out")], cwd=unread, capture_output=True, text=True, env=ENV)
            self.assertEqual((r.returncode, r.stderr), (0, ""))
            gone = os.path.join(self.tmp, "gone")
            os.mkdir(gone)
            r = subprocess.run("cd %s && rmdir %s && %s" % (gone, gone, self.p("state.out")), shell=True,
                               capture_output=True, text=True, env=ENV)
            self.assertEqual(r.returncode, 0, r.stderr)
            # a json.py dropped next to the tools is never imported (python3 -I, and sys.path[0] removed)
            os.chmod(self.d, 0o700)
            with open(self.p("json.py"), "w") as f:
                f.write("raise SystemExit('planted json.py was imported')\n")
            for argv in ([self.p("ask"), "isolated"], [sys.executable, self.p("ask"), "isolated"]):
                r = subprocess.run(argv, capture_output=True, text=True, env=ENV)
                self.assertEqual((r.returncode, r.stdout), (0, "echo: isolated\n"), r.stderr)
            os.unlink(self.p("json.py"))
            os.chmod(self.d, 0o500)
        r = self.tool("state.out")
        self.assertEqual(r.returncode, 3)
        self.assertIn("not running", r.stderr)
        self.assertEqual(self.tool("say").returncode, 3)    # round 7: usage is the agent's to check

    def test_out_tools_and_closed_stdout(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.tool("ask", "one")
            self.tool("ask", "two")
            out = os.path.join(self.tmp, "history.jsonl")
            for _ in range(2):                                # bob/history.out >> history.jsonl, from /
                subprocess.run("%s >> %s" % (self.p("history.out"), out), shell=True, cwd="/", check=True, env=ENV)
            lines = [json.loads(x) for x in slurp(out).splitlines()]
            self.assertEqual(len(lines), 8)
            self.assertEqual(lines[:4], lines[4:])
            self.assertEqual([x["msg"]["content"] for x in lines[:4]], ["one", "echo: one", "two", "echo: two"])
            self.assertEqual(lines[:4], dump(self.d))
            r = subprocess.run([self.p("state.json.out")], cwd="/", capture_output=True, text=True, env=ENV)
            self.assertEqual(json.loads(r.stdout)["turns"], 2)
            for i in range(4):                                # a long history: ~4.8 MB of dump
                request(self.d, {"op": "say", "text": ("%d" % i) * 600000})
            wait_for(lambda: state(self.d)["turns"] == 6, what="long turns")
            for reader in ("head -c 10", "true", "head -n 1"):
                r = subprocess.run("%s | %s >/dev/null; echo rc=${PIPESTATUS[0]}" % (self.p("history.out"), reader),
                                   shell=True, executable="/bin/bash", capture_output=True, text=True, env=ENV)
                self.assertEqual((r.stdout, r.stderr), ("rc=0\n", ""), reader)

    def test_reply_on_same_connection(self):
        with InProc(self.d, agentd.FakeBrain()):
            out = request(self.d, {"op": "ask", "text": "hi"})
            self.assertEqual(out[0], {"event": "queued", "id": 1, "position": 0})
            self.assertEqual(out[1]["event"], "started")
            self.assertEqual(out[-1], {"ok": True, "status": "done", "id": 1, "answer": "echo: hi"})
            out = request(self.d, {"op": "say", "text": "yo"})
            self.assertEqual(out, [{"ok": True, "status": "queued", "id": 2, "position": 0}])

    def test_three_concurrent_asks_in_order(self):
        brain = agentd.FakeBrain(delay=2.0)          # the first turn is still thinking when the state is asked
        with InProc(self.d, brain):
            socks = []
            for i in range(3):
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.settimeout(20)
                s.connect(self.p("sock"))
                s.sendall((json.dumps({"op": "ask", "text": "q%d" % i}) + "\n").encode())
                f = s.makefile("rb")
                self.assertEqual(json.loads(f.readline())["event"], "queued")   # queued before the next is sent
                socks.append((s, f))
            st = state(self.d)
            self.assertEqual((st["stage"], st["queue"], st["waiting"]), ("thinking", 2, 3))
            finals = []
            for s, f in socks:
                finals.append([json.loads(x) for x in f][-1])
                f.close()
                s.close()
            self.assertEqual([f["answer"] for f in finals], ["echo: q0", "echo: q1", "echo: q2"])
            self.assertEqual([f["id"] for f in finals], [1, 2, 3])
            self.assertEqual([m["content"] for m in brain.calls[2] if m["role"] == "user"], ["q0", "q1", "q2"])

    def test_state_answers_during_slow_model_call(self):
        with InProc(self.d, agentd.FakeBrain(delay=4)):
            request(self.d, {"op": "say", "text": "slow"})
            wait_for(lambda: state(self.d)["stage"] == "thinking", what="thinking")
            t0 = time.monotonic()
            st = state(self.d)
            self.assertLess(time.monotonic() - t0, 1.5)              # not held up by the 4 s model call
            self.assertEqual((st["stage"], st["current"]), ("thinking", 1))
            self.assertEqual(dump(self.d), [])            # the turn in progress is not in the dump

    def test_malformed_requests_and_idle_connections(self):
        with InProc(self.d, agentd.FakeBrain(), conn_idle=0.5):
            for raw in [b"garbage\n", b"[1,2]\n", b'{"op": "dance"}\n', b'{"op": "say"}\n',
                        b'{"op": "ask", "text": "  "}\n', b"\n", b'{"op": "say", "text": 5}\n',
                        b"\xff\xfe\n", b'{"op": "state"}\n', b'{"op": "ctl"}\n', b'{"op": "ctl", "cmd": 3}\n',
                        b'{"op": "ctl", "cmd": "autosave 0"}\n', b"[" * 200000 + b"\n"]:
                out = request(self.d, None, raw=raw)
                self.assertEqual(len(out), 1, raw[:40])
                self.assertEqual((out[0]["ok"], out[0]["error"]), (False, "BadRequest"), raw[:40])
            out = request(self.d, None, raw=b"x" * (agentd.MAX_LINE + 10))
            self.assertEqual(out[0]["error"], "BadRequest")
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)     # connect and hang up without a line
            s.connect(self.p("sock"))
            s.close()
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)     # connect and say nothing: closed
            s.settimeout(5)
            s.connect(self.p("sock"))
            t0 = time.monotonic()
            out = [json.loads(x) for x in s.makefile("rb")]
            self.assertLess(time.monotonic() - t0, 2)
            self.assertIn("no request line within 0.5 s", out[0]["msg"])
            s.close()
            self.assertEqual(request(self.d, {"op": "ask", "text": "still ok"})[-1]["answer"], "echo: still ok")


if __name__ == "__main__":
    unittest.main(verbosity=2)
