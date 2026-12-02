#!/usr/bin/env python3
"""Round 9: the third review's kinds of problem, looked for in the round 8 commands. A FIFO (or other non-regular
file) given to system set, history --keep, tools add FILE.json or --params does not stop the agent (it used to
hang the agent's only thread); a hook or tool program others can change is added with a warning."""
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402

PROG = "#!/bin/sh\necho ok\n"


class TestNoFifoHang(unittest.TestCase):
    def test_fifo_paths_are_refused(self):
        with helper.Running() as r:
            r.call("ask", "hello")
            for name in ("p", "p.json"):
                os.mkfifo(os.path.join(r.tmp, name))
            for args, word in ((("system", "set", "p"), "not a regular file"),
                               (("history", "rm", "--keep", "p", "1"), "nothing changed"),
                               (("tools", "add", "p.json"), "not a regular file"),
                               (("tools", "add", "--params", "p", "/bin/true"), "not a regular file")):
                res = r.tool(*args, timeout=10)
                self.assertEqual(res.returncode, 1, (args, res.stdout, res.stderr))
                self.assertIn(word, res.stderr, args)
                self.assertTrue(r.state()["ok"])                       # still answering
            self.assertEqual(r.state()["messages"], 2)                  # history rm changed nothing


class TestLooseProgramWarns(unittest.TestCase):
    def test_hook_and_tool_programs(self):
        with helper.Running() as r:
            prog = os.path.join(r.tmp, "prog.sh")
            with open(prog, "w") as f:
                f.write(PROG)
            os.chmod(prog, 0o755)
            res = r.tool("hook", "add", "--event", "idle", "./prog.sh")
            self.assertEqual((res.returncode, res.stderr), (0, ""))
            res = r.tool("tools", "add", "-n", "t1", "./prog.sh")
            self.assertEqual((res.returncode, res.stderr), (0, ""))
            os.chmod(prog, 0o777)
            for args in (("hook", "add", "--event", "idle", "-n", "h2", "./prog.sh"),
                         ("tools", "add", "-n", "t2", "./prog.sh")):
                res = r.tool(*args)
                self.assertEqual(res.returncode, 0, res.stderr)             # added, with a warning
                self.assertIn("is writable by group or others", res.stderr)
            os.chmod(prog, 0o755)
            os.chmod(r.tmp, 0o777)
            try:
                self.assertIn("writable by group or others", r.tool("tools", "add", "-n", "t3", "./prog.sh").stderr)
            finally:
                os.chmod(r.tmp, 0o700)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
