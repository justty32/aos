#!/usr/bin/env python3
"""The HTTP brain against fakellm.py: reply shapes, TLS, errors, cancel; the API key never leaks.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base, Round4  # noqa: E402
from helper_sock import agentd, request, ctl, state, dump, slurp, wait_for, wait_up, InProc, fakellm  # noqa: E402


class TestHttpBrain(Base):
    def test_reply_shapes(self):
        for chunked in (False, True):
            self.llm.chunked = chunked
            with InProc(self.d, self.http_brain(api_key="sk-test")):
                ask = lambda t: request(self.d, {"op": "ask", "text": t})[-1]     # noqa: E731
                self.assertEqual(ask("hello")["answer"], "fake: hello")
                self.assertEqual(ask("NOLEN body")["answer"], "fake: NOLEN body")
                self.assertEqual(ask("RUNTOOL")["answer"],
                                 'after tool: {"exit_code": 0, "stdout": "tool-ran\\n", "stderr": ""}')
                self.assertEqual(ask("ARGSDICT")["answer"],
                                 'after tool: {"exit_code": 0, "stdout": "dict-args\\n", "stderr": ""}')
                self.assertEqual(ask("LISTCONTENT")["answer"], "hello from a list")
                self.assertEqual(ask("SURR")["answer"], "half ��� emoji")
                for text, want in (("FAIL500", "HTTP 500 from http://127.0.0.1:%d/v1/chat/completions: fake failure"
                                    % self.llm.server_address[1]),
                                   ("GARBAGE", "is not a JSON object: this is not json"),
                                   ("NOCHOICES", "has no choices[0].message"),
                                   ("ERROR200", "has no choices[0].message: upstream failed"),
                                   ("CLOSE", "connection closed before a reply"),
                                   ("NOCONTENT", "neither text nor tool calls"),
                                   ("BADCALLS", "tool_calls[0] has no function name")):
                    out = ask(text)
                    self.assertEqual((out["ok"], out["status"]), (False, "brain_error"), text)
                    self.assertIn(want, out["msg"], text)
                ctl(self.d, "save")                                       # nothing unencodable got in
                st = state(self.d)
                self.assertEqual((st["brain"]["calls"], st["brain"]["errors"], st["brain"]["model"]),
                                 (15, 5, "fake-model"))     # endpoint errors only
                ctl(self.d, "stop")
            reqs = self.llm.requests
            self.assertEqual({(r["path"], r["auth"], r["content_type"]) for r in reqs},
                             {("/v1/chat/completions", "Bearer sk-test", "application/json")})
            self.assertEqual([t["function"]["name"] for t in reqs[0]["body"]["tools"]][:4],   # at least these
                             ["shell", "read", "write", "edit"])
            tool_turn = reqs[5]["body"]["messages"]                    # ARGSDICT: the id was made up, args a string
            self.assertEqual(tool_turn[-1]["role"], "tool")
            self.assertTrue(tool_turn[-2]["tool_calls"][0]["id"].startswith("call_"))
            self.assertIsInstance(tool_turn[-2]["tool_calls"][0]["function"]["arguments"], str)
            self.reset()
            self.llm.requests.clear()

    @unittest.skipUnless(shutil.which("openssl"), "needs openssl to make a test certificate")
    def test_https(self):
        key, crt = os.path.join(self.tmp, "k.pem"), os.path.join(self.tmp, "c.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", crt,
                        "-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"],
                       check=True, capture_output=True)
        srv = fakellm.FakeLLM()
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(crt, key)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        srv.start()
        try:
            url = "https://localhost:%d/v1" % srv.server_address[1]
            brain = agentd.HttpBrain(url, "m", timeout=5)
            with InProc(self.d, brain):
                out = request(self.d, {"op": "ask", "text": "over tls"})[-1]   # the default context refuses it
                self.assertEqual(out["status"], "brain_error")
                self.assertIn("TLS error", out["msg"])
                brain.ssl = ssl.create_default_context(cafile=crt)            # trust the test certificate
                self.assertEqual(request(self.d, {"op": "ask", "text": "over tls"})[-1]["answer"], "fake: over tls")
                self.assertEqual(request(self.d, {"op": "ask", "text": "CHUNKED tls"})[-1]["answer"],
                                 "fake: CHUNKED tls")
        finally:
            srv.stop()

    def test_unreachable_and_timeout(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()                                                       # nobody listens there
        with InProc(self.d, self.http_brain(url="http://localhost:%d/v1" % port)):
            out = request(self.d, {"op": "ask", "text": "x"})[-1]
            self.assertEqual(out["status"], "brain_error")
            self.assertIn("connection refused by localhost:%d" % port, out["msg"])
        self.reset()
        with InProc(self.d, self.http_brain(timeout=0.5)):
            t0 = time.monotonic()
            out = request(self.d, {"op": "ask", "text": "HANG"})[-1]
            self.assertLess(time.monotonic() - t0, 2)
            self.assertIn("no reply from http://127.0.0.1:%d/v1/chat/completions within 0.5 s"
                          % self.llm.server_address[1], out["msg"])
            self.assertEqual(request(self.d, {"op": "ask", "text": "ok now"})[-1]["answer"], "fake: ok now")

    def test_cancel_keeps_queue_and_work(self):
        with InProc(self.d, self.http_brain()):
            self.assertEqual(request(self.d, {"op": "ask", "text": "RUNTOOL first"})[-1]["ok"], True)
            a = self.ask_bg("HANG please")
            wait_for(lambda: state(self.d)["stage"] == "thinking", what="thinking")
            request(self.d, {"op": "say", "text": "queued after"})
            t0 = time.monotonic()
            r = self.tool("ctl", "cancel")
            self.assertLess(time.monotonic() - t0, 1.5)
            self.assertEqual((r.returncode, r.stdout), (0, "cancelled turn 2\n"))
            _, err = a.communicate(timeout=5)
            self.assertEqual(a.returncode, 1)
            self.assertIn("cancelled: the turn was cancelled", err)
            wait_for(lambda: state(self.d)["turns"] == 3, what="the queued message to run")
            msgs = [r["msg"] for r in dump(self.d)]
            self.assertEqual([m["content"] for m in msgs if m["role"] == "user"],
                             ["RUNTOOL first", "HANG please", "queued after"])
            note = [m for m in msgs if m["role"] == "assistant" and "[agentd]" in (m["content"] or "")]
            self.assertEqual(len(note), 1)
            self.assertIn("Turn 2 ended without an answer: cancelled", note[0]["content"])
            a = self.ask_bg("SH:sleep 30")                                 # cancel while a tool runs
            wait_for(lambda: state(self.d)["stage"] == "tool", what="tool")
            self.assertEqual(self.tool("ctl", "cancel").stdout, "cancelled turn 4\n")
            a.communicate(timeout=5)
            last = [r["msg"] for r in dump(self.d) if r["turn"] == 4]
            self.assertEqual([m["role"] for m in last], ["user", "assistant", "tool", "assistant"])
            self.assertIn("the turn ended before this call finished", last[2]["content"])
            self.assertEqual(last[2]["tool_call_id"], last[1]["tool_calls"][0]["id"])
            self.assertEqual(request(self.d, {"op": "ask", "text": "next"})[-1]["answer"], "fake: next")
            self.assertEqual(self.llm.requests[-1]["body"]["messages"][-5:-1], last)

    def test_surrogate_in_request_text(self):
        with InProc(self.d, agentd.FakeBrain(), autosave=3600):          # review probe p1
            out = request(self.d, None, raw=b'{"op": "ask", "text": "hi \\ud800 there"}\n')[-1]
            self.assertEqual(out["answer"], "echo: hi ��� there")
            self.assertEqual(len(dump(self.d)), 2)
            self.assertEqual(ctl(self.d, "save")[-1]["status"], "saved")
            self.assertEqual(self.tool("history.out").returncode, 0)
            self.assertEqual(ctl(self.d, "stop")[-1]["status"], "stopped")

    def test_jline_cannot_raise(self):
        self.assertEqual(json.loads(agentd.jline({"a": "\ud800"})), {"a": "\ud800"})
        self.assertTrue(agentd.jline({"x": object()}).endswith(b"\n"))
        loop = []
        loop.append(loop)
        self.assertIn(b"EncodeError", agentd.jline(loop))


class TestRound4(Round4):
    """The second review's findings (round 4): M1-M3 and the small ones."""

    # ---- M3
    def test_api_key_never_leaks(self):
        key = "sk-ROUND4-SECRET-0123456789"
        p = self.start_proc("--autosave", "3600", env={"OPENAI_API_KEY": key})
        st = wait_up(self.d, proc=p)
        r = self.tool("ask", "ECHOAUTH please")                         # the endpoint echoes the key back
        self.assertEqual(r.returncode, 1)
        self.assertIn("HTTP 401", r.stderr)
        self.assertIn("received Bearer ***", r.stderr)
        self.assertEqual(self.llm.requests[-1]["auth"], "Bearer " + key)  # it was sent
        self.tool("ask", "SH:env | grep -c OPENAI_API_KEY; echo key=$OPENAI_API_KEY; "
                         "tr '\\0' '\\n' < /proc/%d/environ | grep OPENAI_API_KEY" % st["aos_pid"])
        dumped = self.tool("ctl", "dump").stdout
        out = json.loads([json.loads(x) for x in dumped.splitlines()][-2]["msg"]["content"])["stdout"]
        self.assertEqual(out, "0\nkey=\nOPENAI_API_KEY=%s\n" % ("*" * len(key)))   # agent's block overwritten
        places = {"state": self.tool("ctl", "state").stdout, "dump": dumped}
        self.tool("ctl", "save")
        places["save"] = slurp(self.sf)
        self.tool("ask", "later")
        places["later request"] = json.dumps(self.llm.requests[-1]["body"])
        with open("/proc/%d/environ" % p.pid, "rb") as f:
            places["/proc/PID/environ"] = f.read().decode("latin-1")
        self.tool("ctl", "stop")
        p.wait(10)
        places["stderr"] = self.err()
        for where, text in places.items():
            self.assertNotIn(key, text, where)
        self.assertIn("***", places["state"])                           # last_error, redacted


if __name__ == "__main__":
    unittest.main(verbosity=2)
