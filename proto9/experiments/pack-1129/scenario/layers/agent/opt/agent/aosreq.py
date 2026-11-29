"""aosreq.py: the agent's side of the small init's request socket (/aosreq/sock): one JSON object per line, one
JSON line back. Used by agent.py (small-init mode) and evil.py."""

import json
import os
import socket
import time

SOCK = os.environ.get("AOS_REQ", "/aosreq/sock")


class Req:
    def __init__(self, path=SOCK, timeout=30):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.settimeout(timeout)
        self.s.connect(path)
        self.buf = b""

    def raw(self, data):
        """send bytes as they are; return the next reply line (dict) or None if the init closed the connection"""
        if data:
            try:
                self.s.sendall(data)
            except (BrokenPipeError, ConnectionResetError):
                pass   # the init closed it (e.g. too long); its last reply may still be waiting to be read
        try:
            return self.line()
        except ConnectionResetError:
            return None

    def line(self):
        while b"\n" not in self.buf:
            b = self.s.recv(65536)
            if not b:
                return None
            self.buf += b
        l, self.buf = self.buf.split(b"\n", 1)
        return json.loads(l)

    def __call__(self, **req):
        return self.raw((json.dumps(req) + "\n").encode())

    def close(self):
        self.s.close()


class Procs:
    """start / state / exit / kill / forget through the init, shaped like agent.py's ctl helpers"""

    def __init__(self):
        self.r = Req()

    def ask(self, **req):
        """one request; reconnects once if the init closed an idle connection"""
        for i in (0, 1):
            try:
                rep = self.r(**req)
            except (BrokenPipeError, ConnectionResetError):
                rep = None
            if rep is not None and not str(rep.get("error", "")).startswith("idle"):
                return rep
            self.r.close()
            self.r = Req()
        return rep

    def start(self, name, pack, argv, cwd="/"):
        t = time.monotonic()
        rep = self.ask(op="start", pack=pack, name=name, argv=argv, cwd=cwd)
        ms = (time.monotonic() - t) * 1000
        if not rep or not rep.get("ok"):
            raise RuntimeError("start %s: %s" % (name, rep))
        rep["agent_ms"] = ms
        return rep

    def info(self, name):
        rep = self.ask(op="list", name=name)
        if not rep or not rep.get("ok"):
            return {"state": "?", "exit": "?", "error": rep}
        return rep["procs"][0]

    def kill(self, name, sig="TERM"):
        rep = self.ask(op="kill", name=name, signal=sig)
        if not rep or not rep.get("ok"):
            raise RuntimeError("kill %s: %s" % (name, rep))

    def forget(self, name):
        rep = self.ask(op="forget", name=name)
        if not rep or not rep.get("ok"):
            raise RuntimeError("forget %s: %s" % (name, rep))
