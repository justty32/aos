#!/usr/bin/env python3
"""parts/chat.py: lines on stdin and on a terminal (pty), empty lines, a failed message, -v, the pause note,
a program on the socket answering prompts, callers that cannot answer prompts, usage errors."""
import json
import os
import pty
import select
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from core.errors import BrainError  # noqa: E402


def read_until(fd, want, secs=10):
    got, end = b"", time.monotonic() + secs
    while want not in got and time.monotonic() < end:
        if select.select([fd], [], [], 0.2)[0]:
            try:
                got += os.read(fd, 4096)
            except OSError:
                break
    return got.decode("utf-8", "replace")


class TestChat(unittest.TestCase):
    def test_lines_on_stdin(self):
        with helper.Running() as r:
            res = r.tool("chat", input="hello\n\n   \nworld")
            self.assertEqual((res.returncode, res.stdout, res.stderr), (0, "echo: hello\necho: world\n", ""))
            self.assertEqual(r.state()["turns"], 2)
            res = r.tool("chat", input="")
            self.assertEqual((res.returncode, res.stdout), (0, ""))
            last = json.loads(r.tool("chat", "--raw", input="hi\n").stdout.splitlines()[-1])
            self.assertEqual({k: last[k] for k in ("ok", "sent", "failed", "exit")},
                             {"ok": True, "sent": 1, "failed": 0, "exit": 0})

    def test_failed_message_goes_on(self):
        with helper.Running(FakeBrain([BrainError("model down")])) as r:
            res = r.tool("chat", input="a\nb\n")
            self.assertEqual(res.returncode, 1)
            self.assertEqual(res.stdout, "echo: b\n")
            self.assertIn("chat: error: #1 brain_error: model down", res.stderr)
            self.assertIn("chat: error: 1 of 2 messages failed", res.stderr)

    def test_verbose(self):
        tool = {"content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
            "name": "read", "arguments": json.dumps({"path": "nothing-here"})}}]}
        with helper.Running(FakeBrain([tool, {"content": "done"}])) as r:
            res = r.tool("chat", "-v", input="look\n")
            self.assertEqual((res.returncode, res.stdout), (0, "done\n"))
            self.assertEqual(res.stderr, "chat: #1 queued (position 0)\nchat: #1 started\nchat: #1 tool read\n")

    def test_pause_note(self):
        with helper.Running() as r:
            r.call("ctl", "pause")
            p = subprocess.Popen([os.path.join(r.agent.dir, "chat")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True, cwd=r.tmp, env=helper.ENV)
            p.stdin.write("wait\n")
            p.stdin.flush()
            self.assertIn("chat: note: the agent is paused", p.stderr.readline())
            r.call("ctl", "resume")
            out, _ = p.communicate("", timeout=10)
            self.assertEqual((p.returncode, out), (0, "echo: wait\n"))

    def test_terminal(self):
        with helper.Running() as r:
            fd, tty = pty.openpty()
            p = subprocess.Popen([os.path.join(r.agent.dir, "chat")], stdin=tty, stdout=tty, stderr=tty,
                                 cwd=r.tmp, env=helper.ENV, start_new_session=True)
            os.close(tty)
            try:
                self.assertIn("> ", read_until(fd, b"> "))
                os.write(fd, b"hi there\n")
                self.assertIn("echo: hi there", read_until(fd, b"echo: hi there"))
                read_until(fd, b"> ")
                os.write(fd, b"\x04")                  # Ctrl-D: end
                self.assertEqual(p.wait(10), 0)
            finally:
                if p.poll() is None:
                    p.kill()
                    p.wait()
                os.close(fd)

    def test_socket_program_and_refusals(self):
        with helper.Running() as r:
            lines = iter(["one", "", "two"])

            def answer(obj):
                if "prompt" in obj:
                    line = next(lines, None)
                    return {"eof": True} if line is None else {"line": line}
            got = r.call("chat", answer=answer)
            self.assertEqual([x["answer"] for x in got if "answer" in x], ["echo: one", "echo: two"])
            self.assertEqual((got[-1]["ok"], got[-1]["sent"]), (True, 2))
            last = r.request({"op": "chat", "text": "hi"})[-1]   # the older form cannot answer prompts
            self.assertEqual((last["ok"], last["error"]), (False, "BadRequest"))
            self.assertIn("answers prompts", last["msg"])
            res = r.tool("chat", "hello")
            self.assertEqual(res.returncode, 2)
            self.assertIn("chat takes no text", res.stderr)
            self.assertEqual(r.tool("chat", "-x").returncode, 2)
            self.assertTrue(r.tool("chat", "-h").stdout.startswith("usage: chat"))
            self.assertIsNone(r.agent.reg.find("chat").away)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
