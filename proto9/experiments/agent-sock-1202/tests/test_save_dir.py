#!/usr/bin/env python3
"""save DIR / load DIR, relative directories, --save-dir, --load, --no-load.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import os
import stat
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Round5  # noqa: E402
from helper_sock import (agentd, HERE, ENV, request, ctl, state, dump, users, users_in_file, wait_for,  # noqa: E402
                         wait_up, InProc, put)


class TestRound5(Round5):
    """Round 5: no --ws (tools work in the cwd), no limit per turn, save and load take a directory."""

    # ---- 3. save to DIR, load from DIR
    def test_save_to_dir_and_load_round_trip(self):
        other = os.path.join(self.tmp, "other")
        with InProc(self.d, agentd.FakeBrain()) as ip:
            self.tool("ask", "one")
            self.tool("ask", "two")
            saved = dump(self.d)
            out = ctl(self.d, "save " + other)[-1]
            self.assertEqual((out["ok"], out["file"], out["dirty"]), (True, os.path.join(other, "saved.jsonl"), True))
            self.assertIn("a copy: the default save directory is unchanged", out["text"])
            self.assertEqual(oct(stat.S_IMODE(os.stat(other).st_mode)), "0o700")         # made owner-only
            self.assertEqual(oct(stat.S_IMODE(os.stat(os.path.join(other, "saved.jsonl")).st_mode)), "0o400")
            self.assertEqual(os.listdir(other), ["saved.jsonl"])
            self.assertFalse(os.path.exists(self.sf))                           # the default one untouched
            st = state(self.d)
            self.assertEqual((st["dirty"], st["saved_at"], st["saves"], st["last_save"]["file"], st["save_dir"]),
                             (True, None, 1, os.path.join(other, "saved.jsonl"), self.ad))
            self.tool("ask", "three, unsaved")
            r = self.tool("ctl", "load", other)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, "loaded 2 turns from %s/saved.jsonl; replaced the 3 turns that were in memory "
                                       "(unsaved ones discarded); autosave off; not in the default save directory "
                                       "yet (dirty)\n" % other)
            self.assertEqual(dump(self.d), saved)
            st = state(self.d)
            self.assertEqual((st["turns"], st["dirty"]), (2, True))
            self.assertEqual(request(self.d, {"op": "say", "text": "four"})[-1]["id"], 4)   # ids are not reused
            wait_for(lambda: state(self.d)["turns"] == 3, what="turn four")
            self.assertEqual(ctl(self.d, "save")[-1]["file"], ".aos/agent/saved.jsonl")    # default: clean
            self.assertFalse(state(self.d)["dirty"])
            self.assertEqual(self.save_users(other), ["one", "two"])           # the copy is not changed by it
            self.tool("ask", "five")
            out = ctl(self.d, "load")[-1]                                       # default directory: clean after
            self.assertEqual((out["status"], out["turns"], out["dirty"], out["discarded_unsaved"]),
                             ("loaded", 3, False, True))
            self.assertEqual(users(self.d), ["one", "two", "four"])
            # saving into the default directory by another name counts as the default one
            self.tool("ask", "six")
            out = ctl(self.d, "save " + os.path.join(self.ad, "."))[-1]
            self.assertEqual((out["file"], out["dirty"]), (".aos/agent/saved.jsonl", False))
            self.assertIsNone(ip.agent.parts["ctl_save"].handle)

    def test_load_refused_when_busy_and_bad_saves_change_nothing(self):
        other = os.path.join(self.tmp, "other")
        with InProc(self.d, agentd.FakeBrain(delay=2)):
            self.tool("ask", "kept")
            ctl(self.d, "save " + other)
            request(self.d, {"op": "say", "text": "slow"})
            request(self.d, {"op": "say", "text": "queued"})
            wait_for(lambda: state(self.d)["stage"] == "thinking", what="thinking")
            out = ctl(self.d, "load " + other)[-1]
            self.assertEqual((out["ok"], out["status"]), (False, "busy"))
            r = self.tool("ctl", "load", other)
            self.assertEqual(r.returncode, 1)
            self.assertIn("busy: a turn is running or messages are queued", r.stderr)
            put(self.p("ctl.in"), ("load %s\n" % other).encode())
            wait_for(lambda: "load: a turn is running" in (state(self.d)["pipes"]["last_problem"] or ""),
                     what="ctl.in load refused")
            wait_for(lambda: state(self.d)["turns"] == 3, 15, "3 turns")
            before = dump(self.d)
            bad = os.path.join(self.tmp, "bad")
            os.mkdir(bad, 0o700)
            with open(os.path.join(bad, "saved.jsonl"), "w") as f:
                f.write('{"aos_agent_save": 2, "next_id": 2}\nnot json\n')
            empty = os.path.join(self.tmp, "empty")
            os.mkdir(empty, 0o700)
            link = os.path.join(self.tmp, "link")
            os.symlink(other, link)
            open_dir = os.path.join(self.tmp, "open")
            os.mkdir(open_dir)
            os.chmod(open_dir, 0o777)
            for where, why in ((bad, "saved.jsonl line 2"), (empty, "there is no save in %s" % empty),
                               (os.path.join(self.tmp, "nowhere"), "nowhere does not exist"),
                               (link, "is a symbolic link"), (open_dir, "writable by group or others")):
                out = ctl(self.d, "load " + where)[-1]
                self.assertEqual((out["ok"], out["status"]), (False, "load_failed"), where)
                self.assertIn(why, out["msg"])
                self.assertIn("nothing changed", out["msg"])
                self.assertEqual(dump(self.d), before)
            for where, why in ((link, "is a symbolic link"), (open_dir, "writable by group or others"),
                               (os.path.join(self.tmp, "no", "parent"), "its parent directory does not exist")):
                out = ctl(self.d, "save " + where)[-1]
                self.assertEqual((out["ok"], out["status"]), (False, "save_failed"), where)
                self.assertIn(why, out["msg"])
            self.assertEqual(os.listdir(other), ["saved.jsonl"])                # not written through the link
            self.assertEqual(self.save_users(other), ["kept"])
            self.assertEqual(os.listdir(open_dir), [])
            st = state(self.d)
            self.assertEqual((st["turns"], st["save_errors"], st["dirty"]), (3, 3, True))

    def test_relative_dirs_tool_vs_socket_and_ctl_in(self):
        agent_cwd, caller = os.path.join(self.tmp, "agent-cwd"), os.path.join(self.tmp, "caller")
        os.mkdir(agent_cwd)
        os.mkdir(caller)
        with InProc(self.d, agentd.FakeBrain(), cwd=agent_cwd):
            self.tool("ask", "one")
            r = self.tool("ctl", "save", "rel", cwd=caller)                     # tool: from the caller's cwd
            self.assertEqual(r.stdout, "saved 1 turns to %s/rel/saved.jsonl (%d bytes); a copy: the default save "
                                       "directory is unchanged\n"
                             % (caller, os.path.getsize(os.path.join(caller, "rel", "saved.jsonl"))))
            self.assertFalse(os.path.exists(os.path.join(agent_cwd, "rel")))
            r = self.tool("ctl", "save", "sp  ace dir", cwd=caller)            # one argument with spaces
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(os.path.isfile(os.path.join(caller, "sp  ace dir", "saved.jsonl")))
            out = ctl(self.d, "save rel2")[-1]                                  # socket: from the agent's cwd
            self.assertEqual(out["file"], os.path.join(agent_cwd, "rel2", "saved.jsonl"))
            self.assertFalse(os.path.exists(os.path.join(caller, "rel2")))
            put(self.p("ctl.in"), b"save my dir\n")                             # ctl.in: rest of the line
            wait_for(lambda: os.path.exists(os.path.join(agent_cwd, "my dir", "saved.jsonl")), what="ctl.in save")
            self.tool("ask", "two")
            r = self.tool("ctl", "load", "rel", cwd=caller)
            self.assertEqual((r.returncode, users(self.d)), (0, ["one"]), r.stderr)
            self.tool("ask", "three")
            put(self.p("ctl.in"), b"load rel2\n")
            wait_for(lambda: users(self.d) == ["one"], what="ctl.in load")
            self.assertEqual(self.tool("ctl", "load", "", cwd=caller).returncode, 2)

    # ---- startup: --save-dir, --load, --no-load
    def test_save_dir_load_and_no_load_options(self):
        saves = os.path.join(self.tmp, "saves")
        p = self.start_proc("--save-dir", "saves")                              # relative: from the cwd (self.tmp)
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["save_dir"], st["last_save"]), (saves, None))
        self.assertEqual(sorted(os.listdir(self.ad)), ["proc", "running", "running.json", "use"])   # no save in .aos/agent
        self.assertEqual(oct(stat.S_IMODE(os.stat(saves).st_mode)), "0o700")
        self.tool("ask", "one")
        self.assertEqual(self.tool("ctl", "save").stdout.split(" (")[0],
                         "saved 1 turns to %s/saved.jsonl" % saves)
        self.tool("ctl", "stop")
        p.wait(10)
        p = self.start_proc("--save-dir", saves)
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["turns"], st["dirty"]), (1, False))
        self.tool("ctl", "stop")
        p.wait(10)
        p = self.start_proc("--save-dir", saves, "--no-load")                   # a save exists, but start empty
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 0)
        self.tool("ctl", "stop")
        p.wait(10)
        p = self.start_proc("--load", "saves", "--autosave", "1")              # the default dir has no save
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["turns"], st["dirty"], st["save_dir"]), (1, True, self.ad))
        self.assertEqual(users(self.d), ["one"])
        wait_for(lambda: os.path.exists(self.sf), 5, "autosave into the default dir")
        self.tool("ctl", "stop")
        p.wait(10)
        self.assertEqual(users_in_file(self.sf), ["one"])
        for args, code, why in ((["--load", "nowhere"], 1, "nowhere does not exist"),
                                (["--load", self.tmp], 1, "there is no save in %s" % self.tmp),
                                (["--load", saves, "--no-load"], 2, "not allowed with"),
                                (["--save-dir", self.d], 1, "cannot be the agent's directory itself")):
            r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo"]
                               + args, capture_output=True, text=True, env=ENV, timeout=10, cwd=self.tmp)
            self.assertEqual(r.returncode, code, args)
            self.assertIn(why, r.stderr)
            self.assertNotIn("Traceback", r.stderr)
        link = os.path.join(self.tmp, "link")
        os.symlink(saves, link)
        for opt in ("--save-dir", "--load"):
            r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo",
                                opt, link], capture_output=True, text=True, env=ENV, timeout=10)
            self.assertEqual(r.returncode, 1, opt)
            self.assertIn("is a symbolic link", r.stderr)
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)          # put back after each refusal

    def test_autosave_still_goes_to_the_default_dir(self):
        other = os.path.join(self.tmp, "other")
        with InProc(self.d, agentd.FakeBrain(), autosave=1):
            self.tool("ask", "one")
            out = ctl(self.d, "save " + other)[-1]
            self.assertTrue(out["ok"])
            self.assertTrue(state(self.d)["dirty"])
            wait_for(lambda: os.path.exists(self.sf), 5, "autosave")
            st = state(self.d)
            self.assertEqual((st["saves"], st["autosaves"], st["dirty"], st["last_save"]["file"]),
                             (2, 1, False, ".aos/agent/saved.jsonl"))
            self.tool("ask", "two")
            wait_for(lambda: state(self.d)["autosaves"] == 2, 5, "second autosave")
        self.assertEqual(self.save_users(other), ["one"])
        self.assertEqual(users_in_file(self.sf), ["one", "two"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
