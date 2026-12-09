#!/usr/bin/env python3
"""Review 3 fixes around the save: M4 (a save this agent did not read is kept as saved.jsonl.prev, not
overwritten), L7 (an empty system prompt file is refused), L9 (the temp file of a save carries the PID; only
ones of gone processes are removed at start)."""
import json
import os
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fixhelp  # noqa: E402
import helper  # noqa: E402


def owner(path):
    with open(path) as f:
        rows = [json.loads(x) for x in f]
    return rows[0]["def"]["name"], [r["msg"]["content"] for r in rows[1:] if r["msg"]["role"] == "user"]


class TestOtherSaveIsKept(unittest.TestCase):
    def make_two(self, p):
        """alice's save in p.ws, bob's (autosave on) in p.tmp/B -> (A's save file, B's agent dir)."""
        p.start("--brain", "echo", "--name", "alice")
        p.up()
        p.ask("A's first")
        p.ctl("save")
        p.stop()
        b = os.path.join(p.tmp, "B")
        os.mkdir(b)
        p.start("--brain", "echo", "--name", "bob", "--autosave", "30", cwd=b)
        bsock = p.sock(ws=b)
        p.up(sock=bsock)
        p.ask("B's only", sock=bsock)
        p.stop(sock=bsock)
        return os.path.join(p.ws, ".aos", "agent", "saved.jsonl"), os.path.join(b, ".aos", "agent")

    def test_load_elsewhere_then_stop(self):
        with fixhelp.Proc() as p:
            save, bdir = self.make_two(p)
            p.start("--brain", "echo", "--load", bdir)
            st = p.up()
            self.assertEqual((st["aos_name"], st["dirty"]), ("bob", True))
            self.assertTrue(p.request({"op": "ctl", "cmd": "stop"})[-1]["saved"])
            p.procs[-1].wait(10)
            self.assertEqual(owner(save), ("bob", ["B's only"]))
            self.assertEqual(owner(save + ".prev"), ("alice", ["A's first"]))      # kept, not lost
            self.assertIn("kept it as .aos/agent/saved.jsonl.prev", p.stderr())
            p.start("--brain", "echo")                                             # bob's own save now: no .prev
            p.up()
            os.unlink(save + ".prev")
            p.ask("more")
            r = p.ctl("save")
            self.assertNotIn("kept", r)
            self.assertFalse(os.path.exists(save + ".prev"))
            p.stop()

    def test_def_over_a_save(self):
        with fixhelp.Proc() as p:
            save, _ = self.make_two(p)
            deff = os.path.join(p.tmp, "def.json")
            with open(deff, "w") as f:
                json.dump({"name": "carol"}, f)
            with open(save + ".prev", "w") as f:                                   # an older .prev is replaced
                f.write("old\n")
            p.start("--brain", "echo", "--def", deff)
            p.up()
            p.ask("C's")
            r = p.ctl("save")
            self.assertEqual(r["kept"], ".aos/agent/saved.jsonl.prev")
            self.assertIn("is kept as .aos/agent/saved.jsonl.prev", r["text"])
            self.assertEqual(owner(save + ".prev"), ("alice", ["A's first"]))
            self.assertEqual(owner(save), ("carol", ["C's"]))
            p.stop()


class TestEmptySystemPrompt(unittest.TestCase):
    def test_refused(self):
        with fixhelp.Proc() as p:
            empty = os.path.join(p.tmp, "sys.txt")
            open(empty, "w").close()
            r = p.run("--brain", "echo", "--system", empty)
            self.assertEqual(r.returncode, 1)
            self.assertIn("is empty", r.stderr)
            deff = os.path.join(p.tmp, "def.json")
            with open(deff, "w") as f:
                json.dump({"system_file": "sys.txt"}, f)
            r = p.run("--brain", "echo", "--def", deff)
            self.assertEqual(r.returncode, 1)
            self.assertIn("is empty", r.stderr)
            self.assertFalse(os.path.exists(os.path.join(p.ws, ".aos", "agent", "saved.jsonl")))


class TestTempFileCarriesPid(unittest.TestCase):
    def test_only_stale_ones_removed(self):
        alive = subprocess.Popen(["sleep", "60"])
        gone = subprocess.Popen(["true"])
        gone.wait()
        try:
            with fixhelp.Proc() as p:
                ad = os.path.join(p.ws, ".aos", "agent")
                os.makedirs(ad)
                names = {".saved.jsonl.%d.tmp" % alive.pid: "live", ".saved.jsonl.%d.tmp" % gone.pid: "dead",
                         ".saved.jsonl.tmp": "old"}
                for n in names:
                    with open(os.path.join(ad, n), "w") as f:
                        f.write("half")
                p.start("--brain", "echo")
                p.up()
                left = sorted(n for n in os.listdir(ad) if n.endswith(".tmp"))
                self.assertEqual(left, [".saved.jsonl.%d.tmp" % alive.pid])      # its writer may be saving now
                p.stop()
        finally:
            alive.kill()
            alive.wait()


    def test_write_uses_a_pid_name(self):
        from core import savefile
        seen, real = [], os.rename
        d = os.path.join(helper.SCRATCH, "w-%d" % os.getpid())
        os.makedirs(d, mode=0o700)
        fd = os.open(d, os.O_RDONLY)
        try:
            savefile.os.rename = lambda src, dst, **kw: (seen.append(src), real(src, dst, **kw))
            savefile.write_save(fd, {"aos_agent_save": 2}, [])
        finally:
            savefile.os.rename = real
            os.close(fd)
            helper.wipe(d)
        self.assertEqual(seen, [".saved.jsonl.%d.tmp" % os.getpid()])


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
