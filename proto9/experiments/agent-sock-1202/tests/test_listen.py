#!/usr/bin/env python3
"""parts/listen.py: listen (newest / latest), --id, --last, --follow, --timeout-s, --json, the pause note,
failed / cancelled / unknown turns, usage errors."""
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
from core.errors import BrainError  # noqa: E402


def popen(r, *args):
    return subprocess.Popen([os.path.join(r.agent.dir, "listen"), *args], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=r.tmp, env=helper.ENV)


def listeners(r, event):
    return len(r.agent.bus._on[event])


class TestListen(unittest.TestCase):
    def test_newest_latest_and_id(self):
        with helper.Running(FakeBrain(delay=0.3)) as r:
            res = r.tool("listen")
            self.assertEqual(res.returncode, 1)
            self.assertIn("listen: error: no answers yet", res.stderr)
            r.tool("say", "one")
            r.tool("say", "two")
            res = r.tool("listen")                     # waits for #2, the newest
            self.assertEqual((res.returncode, res.stdout), (0, "echo: two\n"))
            self.assertEqual(r.tool("listen").stdout, "echo: two\n")   # nothing queued: the latest
            self.assertEqual(r.tool("listen", "--id", "1").stdout, "echo: one\n")
            self.assertEqual(r.tool("listen", "--id=2").stdout, "echo: two\n")
            r.tool("say", "three")
            self.assertEqual(r.tool("listen", "--id", "3").stdout, "echo: three\n")
            res = r.tool("listen", "--id", "99")
            self.assertEqual(res.returncode, 1)
            self.assertIn("no message #99", res.stderr)
            res = r.tool("listen", "--json", "--id", "1")              # --json is listen's own option
            self.assertEqual((res.returncode, [json.loads(x) for x in res.stdout.splitlines()]),
                             (0, [{"id": 1, "status": "done", "text": "one", "answer": "echo: one"}]))

    def test_failed_and_cancelled(self):
        with helper.Running(FakeBrain([BrainError("model down"), {"content": "fine"}])) as r:
            r.tool("say", "a")
            res = r.tool("listen", "--id", "1")
            self.assertEqual(res.returncode, 1)
            self.assertIn("listen: error: brain_error: model down", res.stderr)
            self.assertEqual(r.tool("listen", "--id", "1").returncode, 1)   # ended: same answer at once
        with helper.Running(FakeBrain(delay=3)) as r:
            r.tool("say", "slow")
            p = popen(r, "--id", "1")
            r.wait(lambda: r.state()["stage"] == "thinking")
            r.call("ctl", "cancel")
            out, err = p.communicate(timeout=10)
            self.assertEqual(p.returncode, 1)
            self.assertIn("cancelled", err)

    def test_last_blocks(self):
        with helper.Running() as r:
            r.call("ask", "first")
            r.call("ask", "line one\nline two")
            r.call("ask", "third")
            res = r.tool("listen", "--last", "2")
            self.assertEqual(res.stdout, "== #2\n> line one\n> line two\necho: line one\nline two\n"
                                         "== #3\n> third\necho: third\n")
            self.assertEqual(r.tool("listen", "--last", "10").stdout.count("== #"), 3)
            lines = [json.loads(x) for x in r.tool("listen", "--json", "--last", "1").stdout.splitlines()]
            self.assertEqual({k: lines[0][k] for k in ("id", "status", "text", "answer")},
                             {"id": 3, "status": "done", "text": "third", "answer": "echo: third"})
            self.assertEqual(len(lines), 1)

    def test_usage_errors(self):
        with helper.Running() as r:
            for args in (["--id"], ["--id", "x"], ["--last", "0"], ["--id", "1", "--follow"], ["--bogus"],
                         ["word"], ["--timeout-s", "-1"]):
                res = r.tool("listen", *args)
                self.assertEqual(res.returncode, 2, args)
                self.assertIn("usage: listen", res.stderr, args)
            res = r.tool("listen", "-h")
            self.assertEqual(res.returncode, 0)
            self.assertTrue(res.stdout.startswith("usage: listen"))
            self.assertEqual([r.agent.reg.find("listen").away_for(a) for a in ([], ["--last", "1"])], [None, "read"])

    def test_timeout_and_pause_note(self):
        with helper.Running() as r:
            r.call("ctl", "pause")
            r.tool("say", "wait")
            t = time.monotonic()
            res = r.tool("listen", "--timeout-s", "0.6")
            self.assertGreater(time.monotonic() - t, 0.5)
            self.assertEqual(res.returncode, 1)
            self.assertIn("listen: note: the agent is paused", res.stderr)
            self.assertIn("no answer yet to #1 after 0.6 s", res.stderr)
            p = popen(r)
            self.assertIn("paused", p.stderr.readline())
            r.call("ctl", "resume")
            out, _ = p.communicate(timeout=10)
            self.assertEqual((p.returncode, out), (0, "echo: wait\n"))

    def test_follow(self):
        with helper.Running(FakeBrain(delay=0.2)) as r:
            r.call("ask", "old")
            base = listeners(r, "turn_end")
            p = popen(r, "--last", "1", "--follow")
            self.assertEqual(p.stdout.readline(), "== #1\n")
            r.wait(lambda: listeners(r, "turn_end") == base + 1, what="follow listening")
            r.tool("say", "new one")
            r.tool("say", "new two")
            got = [p.stdout.readline() for _ in range(5)]
            self.assertEqual(got, ["> old\n", "echo: old\n", "== #2\n", "> new one\n", "echo: new one\n"])
            self.assertEqual([p.stdout.readline() for _ in range(3)], ["== #3\n", "> new two\n", "echo: new two\n"])
            p.kill()                                   # the caller goes away: the listener is taken off
            p.communicate()
            r.wait(lambda: listeners(r, "turn_end") == base, what="listener removed")
            res = r.tool("listen", "--follow", "--timeout-s", "0.3")
            self.assertEqual((res.returncode, res.stdout), (0, ""))
            p = popen(r, "--follow")                   # ends when the agent stops
            r.wait(lambda: listeners(r, "turn_end") == base + 1, what="follow listening")
            r.request({"op": "ctl", "cmd": "stop"})
            out, _ = p.communicate(timeout=15)
            self.assertEqual((p.returncode, out), (0, ""))


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
