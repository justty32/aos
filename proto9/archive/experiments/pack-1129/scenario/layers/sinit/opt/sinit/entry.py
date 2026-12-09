#!/usr/bin/python3
"""entry.py: the small init's entry, bound read-only at /.aos/kernel/exec in an agent's sky (pack build --exec): /.aos/kernel/exec CMD
[ARGS...] sends the same start request an agent sends on /aosreq/sock (pack $AOS_EXEC_PACK, a fresh name, argv, cwd),
waits for the proc with the wait op (short waits: its stdout and stderr are copied out as they grow), forgets it and
exits with its code. Every check and quota is the init's: this is only another way to send that request. SIGINT,
SIGTERM, SIGHUP: the proc is killed and forgotten, its output files removed, exit 128+N. No stdin is passed (the
init's start has none). Exit: the proc's code (128+N on signal N), 125 when the init refuses or does not answer, 2 for
a wrong call."""

import json
import os
import signal
import socket
import sys
import time

SOCK = os.environ.get("AOS_REQ", "/aosreq/sock")
PACK = os.environ.get("AOS_EXEC_PACK", "")


def die(code, msg):
    print("/.aos/kernel/exec: " + msg, file=sys.stderr)
    sys.exit(code)


class Conn:
    def __init__(self, timeout=40):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.settimeout(timeout)
        self.s.connect(SOCK)
        self.buf = b""

    def ask(self, **req):
        self.s.sendall((json.dumps(req) + "\n").encode())
        while b"\n" not in self.buf:
            b = self.s.recv(65536)
            if not b:
                return None
            self.buf += b
        line, self.buf = self.buf.split(b"\n", 1)
        return json.loads(line)


def ask(c, quiet=False, **req):
    """one request; the init closes an old or idle connection (then: connect again, ask once more). quiet: no answer
    is None (not exit 125)"""
    for _ in (0, 1):
        try:
            rep = c[0].ask(**req) if c[0] else None
        except OSError:
            rep = None
        if rep is not None and not str(rep.get("error", "")).startswith("idle"):
            if rep.get("closing"):
                c[0] = None
            return rep
        try:
            c[0] = Conn(5 if quiet else 40)
        except OSError as e:
            if quiet:
                return None
            die(125, "no answer from the init at %s: %s" % (SOCK, e.strerror))
    return None


class Interrupted(Exception):
    """SIGINT, SIGTERM or SIGHUP came (T4 review L4): raised from the handler, so a blocking recv stops too"""


def on_signal(signum, frame):
    raise Interrupted(signum)


class Out:
    """the proc's stdout or stderr file (a path in this sky, from the init's reply), copied here as it grows"""

    def __init__(self, path, stream):
        self.path, self.stream, self.f = path, stream, None

    def pump(self):
        if self.f is None:
            try:
                self.f = open(self.path, "rb")
            except (OSError, TypeError):
                return
        while True:
            b = self.f.read(65536)
            if not b:
                break
            self.stream.buffer.write(b)
        self.stream.flush()

    def remove(self):
        if self.f is not None:
            self.f.close()
        try:
            os.unlink(self.path)
        except (OSError, TypeError):
            pass


def stop(name, outs, signum):
    """T4 review L4: on SIGINT, SIGTERM, SIGHUP: kill the proc this entry started (through the same socket, on a new
    connection: the old one may be in the middle of a request), wait until it is dead (a few seconds at most), forget
    it, remove its output files, exit 128+N. More of those signals meanwhile are ignored; nothing waits forever."""
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, signal.SIG_IGN)
    c = [None]
    end = time.monotonic() + 5
    try:
        while time.monotonic() < end:
            ask(c, op="kill", name=name, signal="KILL", quiet=True)   # refused when not running: fine
            w = ask(c, op="wait", name=name, timeout=1, quiet=True)
            if not w or not w.get("ok") or w.get("state") == "dead":
                break   # dead, or nothing of that name (the start never got through)
        ask(c, op="forget", name=name, quiet=True)
    except Exception:  # noqa: BLE001 -- the files go and the exit code comes whatever the init says
        pass
    for o in outs:
        o.remove()
    print("/.aos/kernel/exec: stopped by signal %d (the proc %s was killed)" % (signum, name), file=sys.stderr)
    return 128 + signum


def main(argv):
    if not argv:
        die(2, "usage: /.aos/kernel/exec CMD [ARGS...] (CMD: an absolute path in the pack's sky; the pack is $AOS_EXEC_PACK)")
    if not PACK:
        die(2, "no pack: set AOS_EXEC_PACK to one of your packs")
    try:
        cwd = os.getcwd()
    except OSError:
        cwd = "/"
    if os.path.normpath(cwd) != cwd or cwd.startswith("//") or len(cwd) > 1024:
        cwd = "/"
    name = "x" + os.urandom(4).hex()
    # the init names the output files /tmp/<name>.out|.err in this sky; its reply says so (used when it comes)
    outs = [Out("/tmp/%s.out" % name, sys.stdout), Out("/tmp/%s.err" % name, sys.stderr)]
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, on_signal)
    try:
        try:
            c = [Conn()]
        except OSError as e:
            die(125, "no answer from the init at %s: %s" % (SOCK, e.strerror))
        rep = ask(c, op="start", pack=PACK, name=name, argv=argv, cwd=cwd)
        if not rep or not rep.get("ok"):
            err = str((rep or {}).get("error", "the init closed the connection"))
            die(125, err if err.startswith("refused") else "refused: " + err)
        outs = [Out(rep.get("stdout"), sys.stdout), Out(rep.get("stderr"), sys.stderr)]
        while True:   # short waits: the output is copied out as it comes (not only at the end)
            w = ask(c, op="wait", name=name, timeout=0.5)
            if not w or not w.get("ok"):
                die(125, "wait refused: %s" % (w or {}).get("error", "the init closed the connection"))
            for o in outs:
                o.pump()
            if w.get("state") == "dead":
                break
        ask(c, op="forget", name=name)
    except Interrupted as e:
        return stop(name, outs, e.args[0])
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, signal.SIG_DFL)
    for o in outs:
        o.pump()
        o.remove()
    ex = str(w.get("exit", ""))
    parts = ex.split()
    if len(parts) >= 2 and parts[0] == "code" and parts[1].isdigit():
        return int(parts[1])
    if len(parts) >= 2 and parts[0] == "signal" and parts[1].isdigit():
        return 128 + int(parts[1])
    die(125, "ended without an exit code: %r" % ex)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
