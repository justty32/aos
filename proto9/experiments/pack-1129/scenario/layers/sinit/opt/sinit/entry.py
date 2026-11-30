#!/usr/bin/python3
"""entry.py: the small init's entry, bound read-only at /.aos/exec in an agent's sky (pack build --exec): /.aos/exec CMD
[ARGS...] sends the same start request an agent sends on /aosreq/sock (pack $AOS_EXEC_PACK, a fresh name, argv, cwd),
waits for the proc with the wait op, prints its stdout and stderr, forgets it and exits with its code. Every check and
quota is the init's: this is only another way to send that request. Exit: the proc's code (128+N on signal N), 125 when
the init refuses or does not answer, 2 for a wrong call."""

import json
import os
import socket
import sys
import time

SOCK = os.environ.get("AOS_REQ", "/aosreq/sock")
PACK = os.environ.get("AOS_EXEC_PACK", "")


def die(code, msg):
    print("/.aos/exec: " + msg, file=sys.stderr)
    sys.exit(code)


class Conn:
    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.settimeout(40)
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


def ask(c, **req):
    """one request; the init closes an old or idle connection (then: connect again, ask once more)"""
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
            c[0] = Conn()
        except OSError as e:
            die(125, "no answer from the init at %s: %s" % (SOCK, e.strerror))
    return None


def main(argv):
    if not argv:
        die(2, "usage: /.aos/exec CMD [ARGS...] (CMD: an absolute path in the pack's sky; the pack is $AOS_EXEC_PACK)")
    if not PACK:
        die(2, "no pack: set AOS_EXEC_PACK to one of your packs")
    try:
        cwd = os.getcwd()
    except OSError:
        cwd = "/"
    if os.path.normpath(cwd) != cwd or cwd.startswith("//") or len(cwd) > 1024:
        cwd = "/"
    name = "x" + os.urandom(4).hex()
    try:
        c = [Conn()]
    except OSError as e:
        die(125, "no answer from the init at %s: %s" % (SOCK, e.strerror))
    rep = ask(c, op="start", pack=PACK, name=name, argv=argv, cwd=cwd)
    if not rep or not rep.get("ok"):
        err = str((rep or {}).get("error", "the init closed the connection"))
        die(125, err if err.startswith("refused") else "refused: " + err)
    outs = (rep.get("stdout"), rep.get("stderr"))
    while True:
        w = ask(c, op="wait", name=name, timeout=10)
        if not w or not w.get("ok"):
            die(125, "wait refused: %s" % (w or {}).get("error", "the init closed the connection"))
        if w.get("state") == "dead":
            break
        time.sleep(0)
    for path, stream in zip(outs, (sys.stdout, sys.stderr)):
        try:
            with open(path, "rb") as f:
                stream.buffer.write(f.read())
            stream.flush()
        except (OSError, TypeError):
            pass
    ask(c, op="forget", name=name)
    for path in outs:
        try:
            os.unlink(path)
        except (OSError, TypeError):
            pass
    ex = str(w.get("exit", ""))
    parts = ex.split()
    if len(parts) >= 2 and parts[0] == "code" and parts[1].isdigit():
        return int(parts[1])
    if len(parts) >= 2 and parts[0] == "signal" and parts[1].isdigit():
        return 128 + int(parts[1])
    die(125, "ended without an exit code: %r" % ex)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
