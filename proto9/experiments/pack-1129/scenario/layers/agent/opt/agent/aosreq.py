"""aosreq.py: the agent's side of the small init's request socket (/aosreq/sock): one JSON object per line, one
JSON line back. Used by agent.py (small-init mode), evil.py and peer.py."""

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

    def __init__(self, path=SOCK, timeout=30):
        self.path, self.timeout = path, timeout
        self.r = Req(path, timeout)
        self.reconnects = 0

    def ask(self, **req):
        """one request. The init closes a connection when it is idle (it says "idle ..." -- a line that comes
        before our request, so the request was not taken), when it is old ("closing": true on the last reply; or,
        if nothing was asked when the time came, just EOF), or when it shuts down. On "idle" or EOF the request was
        not handled: connect again and send it once more; after a "closing" reply: connect again before the next.
        Anything else going wrong (our own timeout, a reply that is not JSON): the connection is out of step (a late
        reply would be read as the next request's), so it is dropped and the error goes up; no resend (third review
        L-1: the init may have taken the request)"""
        for i in (0, 1):
            if self.r is None:
                self.r = Req(self.path, self.timeout)
                self.reconnects += 1
            try:
                rep = self.r(**req)
            except (BrokenPipeError, ConnectionResetError):
                rep = None
            except BaseException:
                self.r.close()
                self.r = None
                raise
            if rep is not None and rep.get("closing"):
                self.r.close()
                self.r = None
                return rep
            if rep is not None and not str(rep.get("error", "")).startswith("idle"):
                return rep
            self.r.close()
            self.r = None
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

    def wait(self, name, timeout=30, step=10):
        """until my proc `name` has ended (the init tells: it reads the daemon's events), or timeout seconds.
        Each request waits at most `step` s (the init allows up to 30, and never past a connection's age); returns
        the last reply: {"state": "dead", "exit": ..., "t_exit": ...} or {"state": "alive", "timed_out": true}"""
        end = time.monotonic() + timeout
        rep = None
        while True:
            left = end - time.monotonic()
            rep = self.ask(op="wait", name=name, timeout=round(max(0, min(step, left)), 3))
            if not rep or not rep.get("ok"):
                raise RuntimeError("wait %s: %s" % (name, rep))
            if rep.get("state") == "dead" or end - time.monotonic() <= 0:
                return rep

    def kill(self, name, sig="TERM"):
        rep = self.ask(op="kill", name=name, signal=sig)
        if not rep or not rep.get("ok"):
            raise RuntimeError("kill %s: %s" % (name, rep))

    def forget(self, name):
        rep = self.ask(op="forget", name=name)
        if not rep or not rep.get("ok"):
            raise RuntimeError("forget %s: %s" % (name, rep))
