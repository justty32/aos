#!/usr/bin/env python3
"""Review 3 fixes around the directories: L1 (--agent-dir at someone else's files; --agent-dir ""), L2 and L10
(a per-process directory is renamed .PID.dead before it is removed), L3 (taking over removes the old links), L4
(the agent directory itself is locked), L6 (a live agent's .PID.new is not locked by another's clean-up)."""
import os
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fixhelp  # noqa: E402
import helper  # noqa: E402
from core import place_proc  # noqa: E402


def listing(d):
    return sorted("%s -> %s" % (n, os.readlink(os.path.join(d, n))) if os.path.islink(os.path.join(d, n)) else n
                  for n in os.listdir(d))


class TestAgentDir(unittest.TestCase):
    def test_someone_elses_files_are_not_touched(self):
        with fixhelp.Proc() as p:
            mine = os.path.join(p.ws, "notes")
            os.mkdir(mine)
            with open(os.path.join(mine, "running"), "w") as f:
                f.write("my running log: 5 km on monday\n")
            before = listing(mine)
            r = p.run("--brain", "echo", "--agent-dir", "notes")
            self.assertEqual(r.returncode, 1)
            self.assertIn("not an agentd marker", r.stderr)
            self.assertEqual(listing(mine), before)
            os.unlink(os.path.join(mine, "running"))                 # a link agentd would not make: refused too
            os.symlink("../tools", os.path.join(mine, "use"))
            r = p.run("--brain", "echo", "--agent-dir", "notes")
            self.assertEqual(r.returncode, 1)
            self.assertIn("a link agentd did not make", r.stderr)
            r = p.run("--brain", "echo", "--agent-dir", "")
            self.assertEqual(r.returncode, 1)
            self.assertIn("--agent-dir: empty directory name", r.stderr)
            self.assertEqual(sorted(os.listdir(p.ws)), ["notes"])

    def test_takeover_removes_old_links_even_if_the_start_fails(self):
        with fixhelp.Proc() as p:
            ad = os.path.join(p.ws, ".aos", "agent")
            p.start("--brain", "echo")
            p.up()
            p.procs[-1].kill()
            p.procs[-1].wait()
            self.assertIn("proc", os.listdir(ad))
            r = p.run("--llm-url", "ftp://nowhere", "--model", "m")    # takes over, then fails
            self.assertEqual(r.returncode, 1)
            self.assertEqual([n for n in os.listdir(ad) if n in ("proc", "use", "running")], [])

    def test_removed_running_does_not_let_a_second_one_in(self):
        with fixhelp.Proc() as p:
            p.start("--brain", "echo", "--name", "first")
            st = p.up()
            os.unlink(os.path.join(p.ws, ".aos", "agent", "running"))
            r = p.run("--brain", "echo", "--name", "second", "--no-load")
            self.assertEqual(r.returncode, 1)
            self.assertIn("an agent is already working in", r.stderr)
            self.assertEqual(p.ctl("state")["aos_pid"], st["aos_pid"])
            p.stop()


class TestPerProcessDir(unittest.TestCase):
    def setUp(self):
        os.makedirs(helper.SCRATCH, exist_ok=True)
        self.base = os.path.join(helper.SCRATCH, "pp-%d" % os.getpid())
        os.mkdir(self.base, 0o700)
        self.fd = os.open(self.base, os.O_RDONLY | os.O_DIRECTORY)

    def tearDown(self):
        os.close(self.fd)
        helper.wipe(self.base)

    def make(self, name, marker=True, extra=("say.in", "sock")):
        d = os.path.join(self.base, name)
        os.makedirs(os.path.join(d, ".aos"))
        if marker:
            open(os.path.join(d, place_proc.MARKER), "w").close()
        for n in extra:
            open(os.path.join(d, n), "w").close()
        return d

    def test_removal_cut_short_is_finished_later(self):
        gone = subprocess.Popen(["true"])
        gone.wait()
        self.make(str(gone.pid))
        real, calls = place_proc.remove_tree, []

        def dies_half_way(parent_fd, name):                   # removes the marker first, then "is killed"
            calls.append(name)
            fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY, dir_fd=parent_fd)
            os.unlink(place_proc.MARKER, dir_fd=fd)
            os.close(fd)
            raise KeyboardInterrupt
        place_proc.remove_tree = dies_half_way
        try:
            with self.assertRaises(KeyboardInterrupt):
                place_proc.remove_dir(self.fd, str(gone.pid))
        finally:
            place_proc.remove_tree = real
        self.assertEqual(os.listdir(self.base), [".%d.dead" % gone.pid])   # the PID name is free at once
        place_proc.clean_stale(self.fd, self.base)                         # no marker, not empty: still goes
        self.assertEqual(os.listdir(self.base), [])

    def test_live_new_dir_is_not_locked(self):
        alive = subprocess.Popen(["sleep", "60"])
        try:
            self.make(".%d.new" % alive.pid)
            locked, real = [], place_proc.fcntl.flock

            def flock(fd, op):
                locked.append(os.readlink("/proc/self/fd/%d" % fd))
                return real(fd, op)
            place_proc.fcntl.flock = flock
            try:
                place_proc.clean_stale(self.fd, self.base)
            finally:
                place_proc.fcntl.flock = real
            self.assertEqual(locked, [])
            self.assertEqual(os.listdir(self.base), [".%d.new" % alive.pid])
        finally:
            alive.kill()
            alive.wait()


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
