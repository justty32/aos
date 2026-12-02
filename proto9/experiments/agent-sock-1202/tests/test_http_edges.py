#!/usr/bin/env python3
"""The HTTP brain against a raw TCP server: redirects, 100 Continue, odd bodies, IPv6.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import asyncio
import json
import os
import socket
import struct
import sys
import threading
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base  # noqa: E402
from helper_sock import agentd  # noqa: E402


class RawSrv:
    """A TCP server that answers each request with whatever behave(conn, request_bytes) does (for HTTP edge cases)."""

    def __init__(self, behave, host="127.0.0.1", family=socket.AF_INET):
        self.behave, self.requests = behave, []
        self.s = socket.socket(family, socket.SOCK_STREAM)
        self.s.bind((host, 0))
        self.s.listen(16)
        self.port = self.s.getsockname()[1]
        self.url = "http://%s:%d" % ("[%s]" % host if ":" in host else host, self.port)
        self.stop = threading.Event()
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        self.s.settimeout(0.1)
        while not self.stop.is_set():
            try:
                c, _ = self.s.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            threading.Thread(target=self._one, args=(c,), daemon=True).start()

    def _one(self, c):
        try:
            c.settimeout(30)
            buf = b""
            while b"\r\n\r\n" not in buf:
                d = c.recv(65536)
                if not d:
                    return
                buf += d
            head, _, body = buf.partition(b"\r\n\r\n")
            n = int([x for x in head.split(b"\r\n") if x.lower().startswith(b"content-length:")][0].split(b":")[1])
            while len(body) < n:
                body += c.recv(65536)
            self.requests.append(head.split(b"\r\n")[0].decode("latin-1"))
            self.behave(c, self)
        except OSError:
            pass
        finally:
            c.close()

    def close(self):
        self.stop.set()
        self.s.close()


OK_BODY = json.dumps({"choices": [{"message": {"role": "assistant", "content": "hi"}, "finish_reason": "stop"}]}
                     ).encode()


def http_reply(body=OK_BODY, status="200 OK", headers=(), length=True):
    head = ["HTTP/1.1 " + status, "Content-Type: application/json"] + list(headers)
    if length:
        head.append("Content-Length: %d" % len(body))
    return ("\r\n".join(head) + "\r\n\r\n").encode() + body


def brain_call(url, timeout=5.0, key=None):
    """One HttpBrain call -> ('ok', content) or ('error', message), with the seconds it took."""
    b = agentd.HttpBrain(url, "m", key, timeout)
    t0 = time.monotonic()
    try:
        r = asyncio.run(b([{"role": "user", "content": "x"}], None))
        return ("ok", r.get("content")), time.monotonic() - t0
    except agentd.BrainError as e:
        return ("error", str(e)), time.monotonic() - t0


class TestHttpEdges(Base):
    def edge(self, behave, path="/v1", timeout=5.0, host="127.0.0.1", family=socket.AF_INET):
        srv = RawSrv(behave, host, family)
        self.addCleanup(srv.close)
        return srv, brain_call(srv.url + path if host == "127.0.0.1" else
                               "http://localhost:%d%s" % (srv.port, path), timeout)

    def test_redirect_continue_and_target(self):
        _, ((kind, msg), _) = self.edge(lambda c, s: c.sendall(http_reply(
            b"", "301 Moved", ["Location: https://elsewhere.example/v1/chat/completions"])))
        self.assertEqual(kind, "error")
        self.assertIn("HTTP 301", msg)
        self.assertIn("redirected to https://elsewhere.example/v1/chat/completions", msg)
        _, (res, _) = self.edge(lambda c, s: c.sendall(b"HTTP/1.1 100 Continue\r\n\r\n" + http_reply()))
        self.assertEqual(res, ("ok", "hi"))
        srv, (res, _) = self.edge(lambda c, s: c.sendall(http_reply()), path="/v1/chat/completions/")
        self.assertEqual((res, srv.requests[-1]), (("ok", "hi"), "POST /v1/chat/completions HTTP/1.1"))
        srv, (res, _) = self.edge(lambda c, s: c.sendall(http_reply()), path="/my v1/ü?q=a b")
        self.assertEqual(srv.requests[-1], "POST /my%20v1/%C3%BC/chat/completions?q=a%20b HTTP/1.1")

    def test_body_ends(self):
        def keep_open(c, s):                    # no length, complete JSON, never closes
            c.sendall(http_reply(length=False))
            time.sleep(10)
        _, (res, secs) = self.edge(keep_open)
        self.assertEqual(res, ("ok", "hi"))
        self.assertLess(secs, 2)

        def until_close_too_big(c, s):
            c.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
            for _ in range(65):
                c.sendall(b"A" * (1 << 20))
        _, ((kind, msg), _) = self.edge(until_close_too_big, timeout=30)
        self.assertIn("reply larger than 67108864 bytes", msg)

        def reset_mid_body(c, s):
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\npartial")
            time.sleep(0.1)
            c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        _, ((kind, msg), _) = self.edge(reset_mid_body)
        self.assertEqual(kind, "error")
        self.assertTrue("reset" in msg or "closed the connection in the middle" in msg, msg)

        def drip(c, s):                         # one byte every 50 ms: the total timeout still holds
            for b in http_reply():
                c.sendall(bytes([b]))
                time.sleep(0.05)
        _, ((kind, msg), secs) = self.edge(drip, timeout=1.0)
        self.assertIn("no reply from", msg)
        self.assertLess(secs, 1.5)

    def test_localhost_falls_back_to_ipv6(self):
        try:
            srv = RawSrv(lambda c, s: c.sendall(http_reply()), "::1", socket.AF_INET6)
        except OSError:
            self.skipTest("no IPv6 loopback")
        self.addCleanup(srv.close)
        self.assertEqual(brain_call("http://localhost:%d/v1" % srv.port)[0], ("ok", "hi"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
