#!/usr/bin/env python3
"""gate.py: the same launcher as gate.c (same protocol, env and exit codes), in Python, to compare start-up cost.
The name it was started as (sys.argv[0]) picks /usr/local/libexec/aos-gate/real/<name>."""

import os
import select
import signal
import socket
import sys
import time

REAL_DIR = "/usr/local/libexec/aos-gate/real/"


def main():
    name = os.path.basename(sys.argv[0])
    real = REAL_DIR + name
    if not os.access(real, os.X_OK):
        print("gate: %s: no real program at %s" % (name, real), file=sys.stderr)
        return 127
    argv = [sys.argv[0]] + sys.argv[1:]
    if os.environ.get("AOS_GATE_HELD") == "1":
        os.execv(real, argv)
    sock = os.environ.get("AOS_GATE_SOCK") or "/live/sched/sock"
    try:
        tmo = float(os.environ.get("AOS_GATE_TIMEOUT") or 2) or 2.0
    except ValueError:
        tmo = 2.0
    t0 = time.monotonic()

    def refuse(why):
        print("gate: %s: scheduler not reachable at %s: %s; refusing to run (fail closed)" % (name, sock, why),
              file=sys.stderr)
        return 75

    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(tmo)
    try:
        s.connect(sock)
        s.sendall(b"run %s %d\n" % (name.encode(), os.getpid()))
    except socket.timeout:
        print("gate: %s: scheduler at %s did not accept in %.1f s; refusing to run (fail closed)" % (name, sock, tmo),
              file=sys.stderr)
        return 75
    except OSError as e:
        return refuse(e.strerror or str(e))
    s.setblocking(True)
    buf = b""
    pos = 0
    while True:
        if b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            line = line.decode(errors="replace")
            if line == "go":
                break
            if line.startswith("wait "):
                pos = int(line[5:] or 0)
                continue
            if line.startswith("deny"):
                print("gate: %s: denied by the scheduler: %s" % (name, line[5:] or "(no reason)"), file=sys.stderr)
                return 77
            print("gate: %s: unexpected answer from the scheduler: %s; refusing to run" % (name, line), file=sys.stderr)
            return 75
        r, _, _ = select.select([s], [], [], tmo)
        if not r:
            print("gate: %s: scheduler at %s did not answer in %.1f s; refusing to run (fail closed)" % (name, sock, tmo),
                  file=sys.stderr)
            return 75
        try:
            k = s.recv(512)
        except OSError as e:
            return refuse(e.strerror or str(e))
        if not k:
            return refuse("connection closed while waiting in line" if pos else "connection closed before an answer")
        buf += k
    if os.environ.get("AOS_GATE_VERBOSE") == "1":
        print("gate: %s: go after %.3f s (last place in line %d)" % (name, time.monotonic() - t0, pos), file=sys.stderr)
    env = dict(os.environ, AOS_GATE_HELD="1")
    pid = os.fork()
    if pid == 0:
        try:
            os.execve(real, argv, env)
        finally:
            os._exit(127)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGQUIT):
        signal.signal(sig, lambda n, _f: os.kill(pid, n))
    _, st = os.waitpid(pid, 0)
    try:
        s.sendall(b"done %d\n" % st)
    except OSError:
        pass
    s.close()
    if os.WIFEXITED(st):
        return os.WEXITSTATUS(st)
    if os.WIFSIGNALED(st):
        return 128 + os.WTERMSIG(st)
    return 75


if __name__ == "__main__":
    sys.exit(main())
