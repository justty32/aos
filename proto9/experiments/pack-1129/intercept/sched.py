#!/usr/bin/env python3
"""sched: the scheduler, a live proc that keeps a layer folder (bound into a pack with --at /live/sched=DIR).

DIR gets .aos/ (interfaces/aos/description, interfaces/aos/layer, at), status (rewritten on every change and every beat), log (one
line per event, wall-clock time first) and sock (a path unix socket). Policy: at most --max jobs run at once, the
rest wait in FIFO order. Protocol (see gate.c): client "run NAME PID"; answers "wait POS" (at once when queued and
again every beat while waiting), "go", or "deny REASON"; client "done STATUS" or closing frees the slot. A client
that closes while waiting leaves the line.

--hang: accept connections but never read or answer (to show the launcher's timeout).
--deny NAME: answer "deny" to that name.

Limits against a misbehaving client (security review M4, 11-29): a line longer than 256 bytes closes the client;
NAME must be 1-64 of A-Z a-z 0-9 . _ + - and PID 1-10 digits (else "deny bad request"); at most --max-conns
connections at once (default 256) and --max-per-peer from one client PID (default 16, the PID from SO_PEERCRED),
the rest get "deny too many connections" and are closed at accept; a connection that sends no "run" line within
--idle seconds (default 5) is closed. A failed write of status or log is skipped, not fatal; status goes through a
fresh temp name (O_EXCL|O_NOFOLLOW) renamed over it, so a symlink planted in DIR is never written through.
"""

import argparse
import collections
import os
import re
import secrets
import selectors
import signal
import socket
import struct
import sys
import time


MAX_LINE = 256
NAME_RE = re.compile(r"[A-Za-z0-9._+-]{1,64}")
PID_RE = re.compile(r"[0-9]{1,10}")


def write(path, text):
    """path = text, through a fresh temp name in the same folder (never follows a symlink planted there)."""
    tmp = os.path.join(os.path.dirname(path), ".%s.%s" % (os.path.basename(path), secrets.token_hex(6)))
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class Job:
    __slots__ = ("sock", "buf", "name", "pid", "peer", "state", "t_arrive", "t_accept")

    def __init__(self, sock):
        self.sock, self.buf, self.name, self.pid, self.peer, self.state, self.t_arrive = sock, b"", "?", "?", 0, "new", 0
        self.t_accept = time.monotonic()


def main():
    ap = argparse.ArgumentParser(prog="sched.py")
    ap.add_argument("dir")
    ap.add_argument("--max", type=int, default=2)
    ap.add_argument("--beat", type=float, default=0.5, help="seconds between status rewrites and wait heartbeats")
    ap.add_argument("--hang", action="store_true")
    ap.add_argument("--deny", action="append", default=[])
    ap.add_argument("--max-conns", type=int, default=256, help="connections at once, all clients")
    ap.add_argument("--max-per-peer", type=int, default=16, help="connections at once from one client PID")
    ap.add_argument("--idle", type=float, default=5.0, help="seconds a new connection has to send its run line")
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    os.makedirs(os.path.join(d, ".aos", "interfaces", "aos"), exist_ok=True)
    write(os.path.join(d, ".aos", "interfaces", "aos", "description"),
          "scheduler layer: at most %d jobs at once, FIFO; status, log, unix socket sock\n" % a.max)
    write(os.path.join(d, ".aos", "interfaces", "aos", "layer"), "")
    write(os.path.join(d, ".aos", "at"), "/live/sched\n")
    sp = os.path.join(d, "sock")
    try:
        os.unlink(sp)  # a stale one from a killed run
    except FileNotFoundError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old_mask = os.umask(0o111)  # the socket is made 0666 by bind itself (no chmod by path afterwards)
    try:
        srv.bind(sp)
    finally:
        os.umask(old_mask)
    srv.listen(64)
    srv.setblocking(False)
    logf = os.fdopen(os.open(os.path.join(d, "log"), os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC,
                             0o644), "a", buffering=1)
    sel = selectors.DefaultSelector()
    sel.register(srv, selectors.EVENT_READ, None)
    queue = collections.deque()
    running = []
    hung = []
    conns = []  # every open client connection (Job), for the caps and the idle check
    per_peer = collections.Counter()
    count = collections.Counter()
    stop = [False]
    mode = "hang" if a.hang else "normal"

    def log(ev, j):
        try:
            logf.write("%.6f %s %s %s %s\n" % (time.time(), ev, j.name, j.pid, j.peer))
        except (OSError, ValueError):
            pass  # disk full, folder gone: keep scheduling

    def status():
        lines = ["state running", "mode %s" % mode, "pid %d" % os.getpid(), "max %d" % a.max,
                 "running %d" % len(running), "queue %d" % len(queue), "served %d" % count["go"],
                 "denied %d" % count["deny"], "left_line %d" % count["gone"], "hung %d" % len(hung),
                 "refused %d" % count["refused"], "connections %d" % (len(conns) + len(hung)),
                 "time %.3f" % time.time(),
                 "running_jobs %s" % " ".join("%s:%s/%s" % (j.name, j.pid, j.peer) for j in running),
                 "waiting_jobs %s" % " ".join("%s:%s/%s" % (j.name, j.pid, j.peer) for j in queue)]
        try:
            write(os.path.join(d, "status"), "\n".join(lines) + "\n")
        except OSError:
            pass  # cannot write it now (folder read-only, disk full): the next beat tries again

    def send(j, line):
        try:
            j.sock.send(line.encode(), socket.MSG_NOSIGNAL | socket.MSG_DONTWAIT)
            return True
        except OSError:
            return False

    def close(j, ev):
        if j in running:
            running.remove(j)
        if j in queue:
            queue.remove(j)
        try:
            sel.unregister(j.sock)
        except (KeyError, ValueError):
            pass
        j.sock.close()
        if j in conns:
            conns.remove(j)
            per_peer[j.peer] -= 1
            if per_peer[j.peer] <= 0:
                del per_peer[j.peer]
        count[ev] += 1
        log(ev, j)

    def dispatch():
        while queue and len(running) < a.max:
            j = queue.popleft()
            if send(j, "go\n"):
                j.state = "running"
                running.append(j)
                count["go"] += 1
                log("go", j)
            else:
                close(j, "gone")
        status()

    def heartbeat():
        for i, j in enumerate(list(queue)):
            if not send(j, "wait %d\n" % (i + 1)):
                close(j, "gone")

    def on_line(j, line):
        parts = line.split()
        if j.state == "new" and parts[:1] == ["run"] and len(parts) in (2, 3) and NAME_RE.fullmatch(parts[1]) \
                and (len(parts) == 2 or PID_RE.fullmatch(parts[2])):
            j.name = parts[1]
            j.pid = parts[2] if len(parts) > 2 else "?"
            j.t_arrive = time.time()
            log("arrive", j)
            if j.name in a.deny:
                send(j, "deny %s is not allowed by this scheduler\n" % j.name)
                close(j, "deny")
                status()
                return
            j.state = "waiting"
            queue.append(j)
            if len(running) >= a.max:
                send(j, "wait %d\n" % len(queue))
            dispatch()
        elif j.state == "running" and parts[:1] == ["done"]:
            close(j, "done")
            dispatch()
        elif j.state == "new" and parts[:1] == ["run"]:
            send(j, "deny bad request (want: run NAME PID; NAME 1-64 of A-Za-z0-9._+-, PID digits)\n")
            close(j, "bad")
            dispatch()
        else:
            send(j, "deny protocol error\n")
            close(j, "bad")
            dispatch()

    wake_r, wake_w = socket.socketpair()  # a signal wakes the select at once
    wake_r.setblocking(False)
    wake_w.setblocking(False)
    signal.set_wakeup_fd(wake_w.fileno())
    sel.register(wake_r, selectors.EVENT_READ, "wake")
    signal.signal(signal.SIGTERM, lambda *_: stop.__setitem__(0, True))
    signal.signal(signal.SIGINT, lambda *_: stop.__setitem__(0, True))
    status()
    next_beat = time.monotonic() + a.beat
    while not stop[0]:
        for key, _ in sel.select(timeout=max(0.0, next_beat - time.monotonic())):
            if key.data == "wake":
                try:
                    wake_r.recv(64)
                except OSError:
                    pass
                continue
            if key.data is None:
                try:
                    c, _ = srv.accept()
                except OSError:
                    continue
                peer = 0
                try:
                    cred = c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
                    peer = struct.unpack("3i", cred)[0]  # the client's PID as seen from here (host)
                except OSError:
                    pass
                if len(conns) + len(hung) >= a.max_conns or per_peer[peer] >= a.max_per_peer:
                    try:
                        c.send(b"deny too many connections\n", socket.MSG_NOSIGNAL | socket.MSG_DONTWAIT)
                    except OSError:
                        pass
                    c.close()
                    count["refused"] += 1
                    continue
                if a.hang:
                    hung.append(c)  # keep it open, never read, never answer
                    status()
                    continue
                j = Job(c)
                j.peer = peer
                conns.append(j)
                per_peer[peer] += 1
                c.setblocking(False)
                sel.register(c, selectors.EVENT_READ, j)
                continue
            j = key.data
            try:
                data = j.sock.recv(4096)
            except BlockingIOError:
                continue
            except OSError:
                data = b""
            if not data:
                close(j, "done" if j.state == "running" else "gone")
                dispatch()
                continue
            j.buf += data
            too_long = False
            while b"\n" in j.buf and j.sock.fileno() >= 0:
                line, j.buf = j.buf.split(b"\n", 1)
                if len(line) > MAX_LINE:
                    too_long = True
                    break
                on_line(j, line.decode(errors="replace").strip())
            if j.sock.fileno() >= 0 and (too_long or len(j.buf) > MAX_LINE):
                send(j, "deny line too long\n")
                close(j, "bad")
                dispatch()
        if time.monotonic() >= next_beat:
            next_beat = time.monotonic() + a.beat
            for j in [j for j in conns if j.state == "new" and time.monotonic() - j.t_accept > a.idle]:
                close(j, "idle")
            heartbeat()
            status()
    srv.close()
    try:
        os.unlink(sp)
    except OSError:
        pass
    for j in list(running) + list(queue):
        j.sock.close()
    for c in hung:
        c.close()
    try:
        write(os.path.join(d, "status"), "state stopped\npid %d\nserved %d\ntime %.3f\n" % (os.getpid(), count["go"], time.time()))
    except OSError:
        pass  # the folder may be gone already
    return 0


if __name__ == "__main__":
    sys.exit(main())
