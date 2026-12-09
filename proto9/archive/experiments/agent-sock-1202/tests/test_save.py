#!/usr/bin/env python3
"""Saving: ctl save, kill and restart, broken save files, autosave (when, how often, on stop).

Moved from test_agentd.py (round 8); the tests are as they were there."""
import json
import os
import signal
import stat
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base, Round4  # noqa: E402
from helper_sock import (agentd, old_tools, HERE, ENV, request, ctl, state, dump, users_in_file, slurp, wait_for,  # noqa: E402
                         wait_up, Watch, InProc, message_problems)


class TestSave(Base):
    def test_save_kill_restart_restores(self):
        p = self.start_proc()
        wait_up(self.d, proc=p)
        self.tool("ask", "first")
        self.tool("ask", "RUNTOOL second")
        with Watch(self.ad, os.path.join(self.tmp, "save.tsv")) as w:
            r = self.tool("ctl", "save")
        size = os.path.getsize(self.sf)
        self.assertEqual((r.returncode, r.stdout), (0, "saved 2 turns to .aos/agent/saved.jsonl (%d bytes)\n" % size))
        events = w.events()
        self.assertIn("MOVED_TO " + self.sf, events)
        self.assertEqual({e.split()[1] for e in events},
                         {os.path.join(self.ad, ".saved.jsonl.%d.tmp" % p.pid), self.sf})
        saved = dump(self.d)
        st = state(self.d)
        self.assertEqual((st["dirty"], st["saves"]), (False, 1))
        self.tool("ask", "third, never saved")
        self.assertTrue(state(self.d)["dirty"])
        p.kill()
        p.wait()
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)
        self.assertTrue(os.path.exists(self.p("say.in")))      # SIGKILL leaves sock and pipes behind
        p = self.start_proc()                                   # ...in a read-only directory; restart copes
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["turns"], st["messages"], st["dirty"], st["next_id"]), (2, 6, False, 3))
        self.assertEqual(dump(self.d), saved)
        self.assertEqual(self.tool("ask", "fourth").stdout, "fake: fourth\n")
        last = self.llm.requests[-1]["body"]["messages"]
        self.assertEqual([m["role"] for m in last], ["system", "user", "assistant", "user", "assistant", "tool",
                                                     "assistant", "user"])
        self.assertEqual(request(self.d, {"op": "say", "text": "x"})[-1]["id"], 4)
        self.tool("ctl", "stop")
        p.wait(10)

    def test_no_save_restart_starts_empty(self):
        p = self.start_proc()
        wait_up(self.d, proc=p)
        self.tool("ask", "one")
        p.kill()
        p.wait()
        p = self.start_proc()
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 0)
        self.tool("ask", "two")
        self.assertEqual(self.tool("ctl", "stop").stdout, "stopped\n")      # clean stop, autosave off: no save
        p.wait(10)
        self.assertFalse(os.path.exists(self.sf))
        p = self.start_proc()
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 0)
        self.tool("ctl", "stop")
        p.wait(10)

    def test_half_written_broken_and_old_format_save_files(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.tool("ask", "one")
            ctl(self.d, "save")
        good = slurp(self.sf)
        with open(os.path.join(self.ad, ".saved.jsonl.tmp"), "w") as f:  # a save interrupted by a crash
            f.write('{"aos_agent_save": 1, "next_id": 9')
        os.chmod(self.d, 0o700)
        with open(self.p(".ask.new"), "w") as f:                # a tool install interrupted by a crash
            f.write("half")
        os.chmod(self.d, 0o500)
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(state(self.d)["turns"], 1)
            self.assertFalse(os.path.exists(os.path.join(self.ad, ".saved.jsonl.tmp")))
            self.assertFalse(os.path.exists(self.p(".ask.new")))
        os.chmod(self.sf, 0o600)
        with open(self.sf, "a") as f:
            f.write("not json\n")
        with self.assertRaises(agentd.SetupError) as cm:
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertIn("line 4", str(cm.exception))
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)       # restored after the refusal
        with open(self.sf, "wb") as f:
            f.write(good.encode() + b'{"turn": 2, "at": "x", "msg": {"role": "user", "content": "caf\xe9"}}\n')
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo"],
                           capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 1)
        self.assertIn("line 4 (not UTF-8)", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(os.listdir(self.ad), ["saved.jsonl"])                  # refused: no marker left behind
        # a save of the round-5 format (1) is refused with a clear message, at start and by ctl load
        head = json.loads(good.splitlines()[0])
        old = json.dumps({"aos_agent_save": 1, "name": "bob", "next_id": head["next_id"], "autosave": None})
        with open(self.sf, "w") as f:
            f.write(old + "\n" + "".join(x + "\n" for x in good.splitlines()[1:]))
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo"],
                           capture_output=True, text=True, env=ENV, timeout=10)
        self.assertEqual(r.returncode, 1)
        self.assertIn("is a save of format 1 (an older agentd); this agentd reads format 2 only; move it away to "
                      "start empty, or start with --no-load", r.stderr)
        with InProc(self.d, agentd.FakeBrain(), load=False):
            out = ctl(self.d, "load")[-1]
            self.assertEqual(out["status"], "load_failed")
            self.assertIn("format 1 (an older agentd)", out["msg"])
            self.assertIn("nothing changed", out["msg"])

    def test_autosave_only_when_dirty(self):
        sf = self.sf
        with InProc(self.d, agentd.FakeBrain(), autosave=1) as ip:
            a = ip.agent
            time.sleep(1.5)
            self.assertFalse(os.path.exists(sf))                       # nothing new: nothing written
            self.assertIsNone(a.parts["ctl_save"].handle)                        # and no timer armed
            self.tool("ask", "one")
            wait_for(lambda: os.path.exists(sf), 5, "first autosave")
            self.assertIsNone(a.parts["ctl_save"].handle)
            with Watch(self.d, os.path.join(self.tmp, "idle.tsv")) as w:
                time.sleep(2.5)                                         # more than two periods, clean
            self.assertEqual(w.events(), [])
            st = state(self.d)
            self.assertEqual((st["saves"], st["autosaves"], st["dirty"]), (1, 1, False))
            ctl(self.d, "autosave 5")                                   # three instant turns inside one period
            for i in range(3):
                request(self.d, {"op": "say", "text": "burst %d" % i})
            wait_for(lambda: state(self.d)["autosaves"] == 2, 10, "second autosave")
            time.sleep(1)
            self.assertEqual(state(self.d)["autosaves"], 2)             # one write for the burst
            self.assertEqual(len(slurp(sf).splitlines()), 1 + 8)
            self.assertEqual(self.tool("ctl", "autosave", "off").returncode, 0)
            self.tool("ask", "unsaved")
            time.sleep(1.5)
            st = state(self.d)
            self.assertEqual((st["autosaves"], st["dirty"], st["autosave"]), (2, True, None))
            self.assertIsNone(a.parts["ctl_save"].handle)
            ctl(self.d, "autosave 30")
            self.assertIsNotNone(a.parts["ctl_save"].handle)                     # dirty: one timer
            ctl(self.d, "save")
            self.assertIsNone(a.parts["ctl_save"].handle)                        # saved by hand: timer gone
            self.tool("ask", "last")
            out = ctl(self.d, "stop")[-1]                               # autosave on + dirty: saved on stop
            self.assertEqual((out["status"], out["saved"]), ("stopped", True))
        with InProc(self.d, agentd.FakeBrain()):                        # the setting comes back too
            st = state(self.d)
            self.assertEqual((st["turns"], st["autosave"]), (6, 30))

    def test_autosave_option_and_saved_on_every_clean_stop(self):
        p = self.start_proc("--autosave", "1")
        self.assertEqual(wait_up(self.d, proc=p)["autosave"], 1)
        self.tool("ask", "x")
        wait_for(lambda: os.path.exists(self.sf), 5, "autosave")
        p.kill()
        p.wait()
        p = self.start_proc("--autosave", "off")                      # the option wins over the saved setting
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["turns"], st["autosave"]), (1, None))
        self.tool("ctl", "stop")
        p.wait(10)
        for bad in ("-3", "0.5", "nan"):                              # under 1 s is refused
            r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--autosave", bad],
                               capture_output=True, text=True, env=ENV)
            self.assertEqual(r.returncode, 2, bad)
            self.assertIn("seconds >= 1", r.stderr)
        # autosave on + something new: SIGINT, SIGTERM, SIGHUP and ctl stop all save first
        for n, how in enumerate(("SIGINT", "SIGTERM", "SIGHUP", "ctl")):
            p = self.start_proc("--autosave", "3600")
            wait_up(self.d, proc=p)
            self.tool("ask", "before %s" % how)
            if how == "ctl":
                self.assertEqual(self.tool("ctl", "stop").stdout, "stopped (saved first)\n")
            else:
                p.send_signal(getattr(signal, how))
            self.assertEqual(p.wait(10), 0, how)
            self.assertEqual(users_in_file(self.sf)[-1], "before %s" % how)
            self.assertEqual(old_tools(os.listdir(self.d)), [".aos", "ask", "ctl", "history.out", "say",
                                                          "state.json.out", "state.out"], how)
            self.assertEqual(os.listdir(self.ad), ["saved.jsonl"], how)


class TestRound4(Round4):
    """The second review's findings (round 4): M1-M3 and the small ones."""

    def test_stop_during_tool_with_autosave_then_restart(self):
        p = self.start_proc("--autosave", "3600")
        wait_up(self.d, proc=p)
        a = self.ask_bg("SH:sleep 30")
        wait_for(lambda: state(self.d)["stage"] == "tool", 5, "tool")
        self.assertEqual(self.tool("ctl", "stop").stdout, "stopped (saved first)\n")
        self.assertEqual(p.wait(10), 0)
        a.communicate(timeout=10)
        p = self.start_proc()
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 1)
        msgs = [r["msg"] for r in dump(self.d)]
        self.assertEqual([m["role"] for m in msgs], ["user", "assistant", "tool", "assistant"])
        self.assertIn("Turn 1 ended without an answer: stopped", msgs[-1]["content"])
        self.assertEqual(self.tool("ask", "next").stdout, "fake: next\n")
        self.assertEqual(message_problems(self.llm.requests[-1]["body"]["messages"]), [])
        self.tool("ctl", "stop")
        p.wait(10)

    def test_autosave_backs_off_after_failures(self):
        with InProc(self.d, agentd.FakeBrain(), autosave=1):
            os.chmod(self.ad, 0o500)                              # saving fails from now on
            self.addCleanup(lambda: os.path.exists(self.ad) and os.chmod(self.ad, 0o700))
            self.tool("ask", "x")
            time.sleep(5)                                         # tries at about 1 s and 3 s, the next at 7 s
            self.assertEqual(state(self.d)["save_errors"], 2)
            os.chmod(self.ad, 0o700)
            wait_for(lambda: state(self.d)["autosaves"] == 1, 10, "the save once it works again")
        self.assertRaises(ValueError, agentd.parse_autosave, "0.5")


if __name__ == "__main__":
    unittest.main(verbosity=2)
