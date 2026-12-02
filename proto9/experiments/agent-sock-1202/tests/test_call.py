#!/usr/bin/env python3
"""The request {"op", "args", "stdin", "cwd"}, what a command gets (core/call.py), the reply lines, and client.py
doing only what they say; the older request forms still answer as before."""
import asyncio
import json
import os
import socket
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.call import Exit  # noqa: E402

GONE = []


async def probe(agent, call):
    """probe [CODE]: prints what it got; stdin only when asked; CODE as the exit code."""
    stdin = await call.read_stdin()
    call.out("args=%s cwd=%s path=%s piped=%s\n" % (json.dumps(call.args), call.cwd, call.path("x"), call.piped))
    call.send({"detail": 1})
    if stdin:
        call.err("stdin=%s\n" % stdin)
    code = int(call.args[0]) if call.args and call.args[0].isdigit() else 0
    if call.args[:1] == ["exit"]:
        raise Exit(int(call.args[1]), "asked to exit")
    return code


async def chat(agent, call):
    """two prompts; prints what came back."""
    got = []
    for p in ("first? ", "second? ", "third? "):
        line = await call.line(p)
        if line is None:
            break
        got.append(line)
    call.out("got %s\n" % json.dumps(got))
    return 0


async def follow(agent, call):
    call.out("waiting\n")
    await call.flush(over=0)
    await call.gone
    GONE.append(call.name)
    return 0


def part(agent):
    agent.reg.command("probe", probe, usage="usage: probe [CODE]")
    agent.reg.command("lines", chat, usage="usage: lines")
    agent.reg.command("follow", follow, usage="usage: follow")


class TestCall(unittest.TestCase):
    def setUp(self):
        self.r = helper.Running(parts=[helper.part("probe", part)]).__enter__()
        self.addCleanup(self.r.__exit__, None, None, None)

    def test_generic_request_lines(self):
        r = self.r
        sub = os.path.join(r.tmp, "sub")
        os.mkdir(sub)
        out = r.call("probe", "a b", "c", cwd=sub)
        self.assertEqual(out[0], {"out": 'args=["a b", "c"] cwd=%s path=%s/x piped=False\n' % (sub, sub)})
        self.assertEqual(out[1], {"detail": 1})
        self.assertEqual(out[-1], {"ok": True, "status": "ok", "exit": 0})
        self.assertEqual(r.call("probe", "7")[-1], {"ok": False, "status": "error", "exit": 7})
        last = r.call("probe", "exit", "3")
        self.assertEqual(last[-2], {"err": "probe: error: asked to exit\n"})
        self.assertEqual(last[-1]["exit"], 3)
        out = r.request({"op": "probe", "args": [], "stdin": "given"})     # no cwd: the agent's
        self.assertIn("cwd=%s path=%s/x" % (r.tmp, r.tmp), out[0]["out"])
        self.assertEqual(out[2], {"err": "stdin=given\n"})
        out = r.request({"op": "probe", "args": ["exit", "x"], "cwd": None})  # cwd unknown + relative path: 5
        self.assertEqual((out[-1]["exit"], out[-2]["err"]),
                         (5, "probe: error: cannot find the current directory to resolve x\n"))
        for bad in ({"op": "probe", "args": "x"}, {"op": "probe", "args": [1]}, {"op": "probe", "args": [],
                    "stdin": 3}, {"op": "probe", "args": [], "cwd": "rel"}, {"op": "nope", "args": []}):
            self.assertEqual(r.request(bad)[-1]["error"], "BadRequest", bad)

    def test_lazy_stdin_and_prompt_over_the_socket(self):
        r = self.r

        def answer(obj):
            if obj.get("read_stdin"):
                return {"stdin": "piped text"}
            if "prompt" in obj:
                return {"line": obj["prompt"].upper()} if obj["prompt"] != "third? " else {"eof": True}
        out = r.request({"op": "probe", "args": [], "lazy_stdin": True}, answer=answer)
        self.assertEqual(out[0], {"read_stdin": True})
        self.assertIn({"err": "stdin=piped text\n"}, out)
        out = r.request({"op": "lines", "args": []}, answer=answer)
        self.assertEqual([o.get("prompt") for o in out if "prompt" in o], ["first? ", "second? ", "third? "])
        self.assertEqual(out[-2], {"out": 'got ["FIRST? ", "SECOND? "]\n'})
        out = r.request({"op": "lines", "cmd": "x"})                       # older form: no prompts
        self.assertEqual(out, [{"ok": True, "status": "ok"}])

    def test_client_does_what_the_lines_say(self):
        r = self.r
        res = r.tool("probe", "1")
        self.assertEqual((res.returncode, res.stderr), (1, ""))
        self.assertEqual(res.stdout, 'args=["1"] cwd=%s path=%s/x piped=False\n' % (r.tmp, r.tmp))
        res = r.tool("probe", input="from stdin")
        self.assertEqual((res.returncode, res.stderr), (0, "stdin=from stdin\n"))
        res = r.tool("probe", "exit", "9")
        self.assertEqual((res.returncode, res.stderr), (9, "probe: error: asked to exit\n"))
        res = r.tool("lines", input="one\ntwo\n")
        self.assertEqual(res.stdout, 'got ["one", "two"]\n')
        res = subprocess.run([os.path.join(r.agent.dir, "probe"), "--raw", "5"], capture_output=True, text=True,
                             env=helper.ENV, stdin=subprocess.DEVNULL)
        lines = [json.loads(x) for x in res.stdout.splitlines()]
        self.assertEqual((res.returncode, lines[-1]), (5, {"ok": False, "status": "error", "exit": 5}))
        self.assertEqual(lines[:1] + lines[2:3], [{"read_stdin": True}, {"detail": 1}])
        res = subprocess.run([os.path.join(r.agent.dir, "probe"), b"\xff"], capture_output=True, env=helper.ENV)
        self.assertEqual((res.returncode, res.stderr), (2, b"probe: error: an argument is not valid UTF-8 text\n"))
        res = subprocess.run([os.path.join(r.agent.dir, "probe")], input=b"\xfe", capture_output=True, env=helper.ENV)
        self.assertEqual((res.returncode, res.stderr), (2, b"probe: error: stdin is not valid UTF-8 text\n"))

    def test_gone_when_the_caller_hangs_up(self):
        r = self.r
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(r.sock)
        s.sendall(b'{"op": "follow", "args": []}\n')
        self.assertEqual(json.loads(s.makefile("rb").readline()), {"out": "waiting\n"})
        self.assertEqual(GONE, [])
        s.close()
        r.wait(lambda: GONE == ["follow"], what="gone")

    def test_older_forms_answer_as_before(self):
        r = self.r
        self.assertEqual(r.request({"op": "say", "text": "yo"}), [{"ok": True, "status": "queued", "id": 1,
                                                                    "position": 0}])
        out = r.request({"op": "ask", "text": "hi"})
        self.assertEqual(out[-1], {"ok": True, "status": "done", "id": 2, "answer": "echo: hi"})
        self.assertNotIn("out", json.dumps(out))
        self.assertEqual(r.request({"op": "ctl", "cmd": "autosave 0"})[-1]["error"], "BadRequest")
        st = r.request({"op": "ctl", "cmd": "state"})
        self.assertEqual(len(st), 1)
        self.assertNotIn("exit", st[0])
        new = r.call("say", "again")                                       # the same command, generic
        self.assertEqual(new, [{"out": "3\n"}, {"ok": True, "status": "queued", "id": 3, "position": 0, "exit": 0}])
        new = r.call("ctl", "save", "copy")                                # relative to the caller's cwd
        self.assertEqual(new[-1]["file"], os.path.join(r.tmp, "copy", "saved.jsonl"))
        self.assertEqual(r.call("ctl", "save", "  ")[-1]["exit"], 2)
        self.assertEqual(r.call("ctl")[-1]["exit"], 2)
        out = r.call("ask", "-v", "--", "-x")
        self.assertIn({"event": "started", "id": 4, "err": '{"event": "started", "id": 4}\n'}, out)

    def test_pipe_calls(self):
        r = self.r
        with open(os.path.join(r.agent.dir, "ctl.in"), "w") as f:
            f.write("nonsense\nsave\n")
        r.wait(lambda: r.state()["saves"] == 1, what="save via ctl.in")
        st = r.state()["pipes"]
        self.assertEqual((st["ctl.in"], st["bad"]), (2, 1))
        self.assertIn("'nonsense': ctl command must be one of", st["last_problem"])


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
        asyncio.set_event_loop_policy(None)
