#!/usr/bin/env python3
"""What the agent puts on disk: its directory, the modes, refusals; nothing written across turns.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import os
import stat
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base  # noqa: E402
from helper_sock import (agentd, old_tools, HERE, ENV, request, ctl, state, slurp, wait_for, wait_up, snapshot,  # noqa: E402
                         Watch, InProc, call, KIND)


class TestLayout(Base):
    def test_layout_and_permissions(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(old_tools(os.listdir(self.d)), [".aos", "ask", "ctl", "ctl.in", "history.out", "say",
                                                          "say.in", "sock", "state.json.out", "state.out"])

            def km(n):
                st = os.lstat(self.p(n))
                return KIND[stat.S_IFMT(st.st_mode)], oct(stat.S_IMODE(st.st_mode))
            self.assertEqual(km("."), ("dir", "0o500"))
            for t in agentd.TOOL_NAMES:                       # tools: owner read+execute, no write
                self.assertEqual(km(t), ("file", "0o500"), t)
                self.assertTrue(os.access(self.p(t), os.X_OK) and not os.access(self.p(t), os.W_OK), t)
                with open(self.p(t), "rb") as f:
                    self.assertEqual(f.readline(), b"#!%s -I\n" % sys.executable.encode())
            self.assertEqual(km("sock"), ("sock", "0o600"))
            for f in agentd.FIFO_NAMES:                       # write-only named pipes
                self.assertEqual(km(f), ("fifo", "0o200"), f)
                self.assertEqual([os.access(self.p(f), m) for m in (os.R_OK, os.W_OK, os.X_OK)],
                                 [False, True, False], f)
            for n in agentd.DECL_DIRS:
                self.assertEqual(km(n), ("dir", "0o500"), n)
            self.assertEqual(sorted(os.listdir(self.ad)), ["proc", "running", "running.json", "use"])   # no save yet
            self.assertEqual(oct(stat.S_IMODE(os.stat(self.ad).st_mode)), "0o700")
            self.assertEqual(km(agentd.MARKER), ("file", "0o400"))      # "set up by agentd"
            self.assertEqual(slurp(self.p(agentd.MARKER)).encode(), agentd.MARKER_TEXT)
            decl = ".aos/decl/aos/"
            for n in ("name", "description", "util/suffix/in", "util/suffix/out"):
                self.assertEqual(km(decl + n), ("file", "0o400"), n)
            self.assertEqual(slurp(self.p(decl + "name")), "bob\n")
            self.assertIn(".in is a write-only delivery target", slurp(self.p(decl + "util/suffix/in")))
            self.assertIn(".out is a tool that prints", slurp(self.p(decl + "util/suffix/out")))
            desc = slurp(self.p(decl + "description"))
            for word in ("say TEXT", "ask TEXT", "ctl CMD", "autosave SECONDS", "cancel", "history.out",
                         "state.out", "say.in", "ctl.in", "sock", '"op": "ctl"',
                         "Nothing is written to disk unless you ask", "the whole conversation is gone",
                         "save [DIR]", "load [DIR]", "(the work area's .aos/agent/ unless the agent was "
                         "started with --save-dir", "no limit", "(cwd in ctl state)", "proc_start", "use/ask",
                         "--agent-dir", '"aos_agent_save": 2', "never the API key", "4096 bytes", "more than\n  1 second", "not writable", "5 local"):
                self.assertIn(word, desc)
            self.assertNotIn(self.tmp, desc)                  # no absolute paths
            r = subprocess.run("echo x > %s" % self.p("new-file"), shell=True, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)              # nobody can create files in the directory
            ctl(self.d, "save")
            self.assertEqual(oct(stat.S_IMODE(os.stat(self.sf).st_mode)), "0o400")
        self.assertEqual(old_tools(os.listdir(self.d)),          # sock and pipes removed on a clean stop
                         [".aos", "ask", "ctl", "history.out", "say", "state.json.out", "state.out"])
        self.assertEqual(os.listdir(self.ad), ["saved.jsonl"])   # marker and links removed, the save stays
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)
        r = subprocess.run("echo hello > %s" % self.p("say.in"), shell=True, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)                  # fails loudly instead of creating a plain file
        self.assertIn("ermission denied", r.stderr)
        self.assertFalse(os.path.lexists(self.p("say.in")))

    def test_refuses_foreign_or_open_directory(self):
        os.makedirs(self.d)
        os.chmod(self.d, 0o770)
        with self.assertRaises(agentd.SetupError) as cm:
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertIn("writable by group or others", str(cm.exception))
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o770)          # left alone
        os.chmod(self.d, 0o755)
        with InProc(self.d, agentd.FakeBrain()):                # 0755 is fine; it becomes 0500
            self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", "/", "--brain", "echo"],
                           capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not by you", r.stderr)

    def test_config_needs_url_and_model(self):
        base = [sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d]
        r = subprocess.run(base, capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 1)
        self.assertIn("--llm-url URL or set OPENAI_BASE_URL", r.stderr)
        self.assertIn("--model NAME or set AOS_AGENT_MODEL", r.stderr)
        r = subprocess.run(base + ["--llm-url", "http://x/v1"], capture_output=True, text=True, env=ENV)
        self.assertNotIn("OPENAI_BASE_URL", r.stderr)
        self.assertIn("AOS_AGENT_MODEL", r.stderr)
        r = subprocess.run(base + ["--llm-url", "ftp://x", "--model", "m"], capture_output=True, text=True, env=ENV)
        self.assertIn("must look like http://", r.stderr)
        self.assertFalse(os.path.exists(self.d))               # nothing made when the config is wrong
        r = subprocess.run(base + ["--llm-timeout", "nan", "--brain", "echo"], capture_output=True, text=True,
                           env=ENV)
        self.assertEqual(r.returncode, 2)
        p = self.start_proc("--brain", "echo", env={"OPENAI_BASE_URL": self.llm.url, "AOS_AGENT_MODEL": "m"})
        wait_up(self.d, proc=p)
        self.tool("ctl", "stop")
        p.wait(10)
        # environment variables are used when the options are absent; the key becomes a Bearer header
        p = subprocess.Popen(base, env=dict(ENV, OPENAI_BASE_URL=self.llm.url, AOS_AGENT_MODEL="env-model",
                                            OPENAI_API_KEY="k-1"), stderr=subprocess.DEVNULL, cwd=self.tmp)
        self.procs.append(p)
        wait_up(self.d, proc=p)
        self.assertEqual(self.tool("ask", "hi").stdout, "fake: hi\n")
        req = self.llm.requests[-1]
        self.assertEqual((req["path"], req["auth"], req["body"]["model"], req["body"]["stream"]),
                         ("/v1/chat/completions", "Bearer k-1", "env-model", False))
        self.tool("ctl", "stop")
        p.wait(10)
        p = self.start_proc("--model", "opt-model", env={"AOS_AGENT_MODEL": "env-model"})   # options win
        wait_up(self.d, proc=p)
        self.tool("ask", "hi")
        self.assertEqual((self.llm.requests[-1]["body"]["model"], self.llm.requests[-1]["auth"]), ("opt-model", None))
        self.tool("ctl", "stop")
        p.wait(10)


class TestNoWrites(Base):
    def test_zero_file_ops_across_turns(self):
        ws = os.path.join(self.tmp, "ws")
        os.mkdir(ws)
        turn = [{"content": None, "tool_calls": [call("shell", {"command": "echo hi"}, "s"),
                                                 call("write", {"path": "a.txt", "content": "x"}, "w")]},
                {"content": "done"}]
        brain = agentd.FakeBrain(turn * 3)
        ad = os.path.join(ws, ".aos", "agent")
        with InProc(self.d, brain, cwd=ws):
            time.sleep(0.2)
            before = snapshot(self.d), snapshot(ad)
            with Watch(self.d, os.path.join(self.tmp, "watch.tsv")) as w, \
                    Watch(ad, os.path.join(self.tmp, "watch-ad.tsv")) as w2:
                for i in range(3):                    # 3 turns, each 2 model calls + 2 tool calls
                    self.assertEqual(self.tool("ask", "turn %d" % i).stdout, "done\n")
                for i in range(3):
                    request(self.d, {"op": "ask", "text": "plain %d" % i})
                self.tool("say", "queued")
                wait_for(lambda: state(self.d)["turns"] == 7, what="7 turns")
                for t in (("ctl", "state"), ("ctl", "dump"), ("history.out",), ("state.out",),
                          ("ctl", "autosave", "off"), ("ctl", "cancel")):
                    self.tool(*t)
            self.assertEqual((w.events(), w2.events()), ([], []))
            self.assertEqual((snapshot(self.d), snapshot(ad)), before)
            self.assertEqual(len(brain.calls), 10)
        self.assertEqual(sorted(os.listdir(ws)), [".aos", "a.txt"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
