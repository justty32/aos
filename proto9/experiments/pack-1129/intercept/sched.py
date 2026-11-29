#!/usr/bin/env python3
"""sched: the scheduler, a live proc that keeps a layer folder (bound into a pack with --at /live/sched=DIR).

DIR gets .aos/ (description, interfaces/aos/layer, at), status (rewritten on every change and every beat), log (one
line per event, wall-clock time first) and sock (a path unix socket). Policy: at most --max jobs run at once, the
rest wait in FIFO order. Protocol (see gate.c): client "run NAME PID"; answers "wait POS" (at once when queued and
again every beat while waiting), "go", or "deny REASON"; client "done STATUS" or closing frees the slot. A client
that closes while waiting leaves the line.

--hang: accept connections but never read or answer (to show the launcher's timeout).
--deny NAME: answer "deny" to that name.
"""

import argparse
import collections
import os
import selectors
import signal
import socket
import struct
import sys
import time


def write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


class Job:
    __slots__ = ("sock", "buf", "name", "pid", "peer", "state", "t_arrive")

    def __init__(self, sock):
        self.sock, self.buf, self.name, self.pid, self.peer, self.state, self.t_arrive = sock, b"", "?", "?", 0, "new", 0


def main():
    ap = argparse.ArgumentParser(prog="sched.py")
    ap.add_argument("dir")
    ap.add_argument("--max", type=int, default=2)
    ap.add_argument("--beat", type=float, default=0.5, help="seconds between status rewrites and wait heartbeats")
    ap.add_argument("--hang", action="store_true")
    ap.add_argument("--deny", action="append", default=[])
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    os.makedirs(os.path.join(d, ".aos", "interfaces", "aos"), exist_ok=True)
    write(os.path.join(d, ".aos", "description"),
          "scheduler layer: at most %d jobs at once, FIFO; status, log, unix socket sock\n" % a.max)
    write(os.path.join(d, ".aos", "interfaces", "aos", "layer"), "")
    write(os.path.join(d, ".aos", "at"), "/live/sched\n")
    sp = os.path.join(d, "sock")
    try:
        os.unlink(sp)  # a stale one from a killed run
    except FileNotFoundError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(sp)
    os.chmod(sp, 0o666)
    srv.listen(64)
    srv.setblocking(False)
    logf = open(os.path.join(d, "log"), "a", buffering=1)
    sel = selectors.DefaultSelector()
    sel.register(srv, selectors.EVENT_READ, None)
    queue = collections.deque()
    running = []
    hung = []
    count = collections.Counter()
    stop = [False]
    mode = "hang" if a.hang else "normal"

    def log(ev, j):
        logf.write("%.6f %s %s %s %s\n" % (time.time(), ev, j.name, j.pid, j.peer))

    def status():
        lines = ["state running", "mode %s" % mode, "pid %d" % os.getpid(), "max %d" % a.max,
                 "running %d" % len(running), "queue %d" % len(queue), "served %d" % count["go"],
                 "denied %d" % count["deny"], "left_line %d" % count["gone"], "hung %d" % len(hung),
                 "time %.3f" % time.time(),
                 "running_jobs %s" % " ".join("%s:%s/%s" % (j.name, j.pid, j.peer) for j in running),
                 "waiting_jobs %s" % " ".join("%s:%s/%s" % (j.name, j.pid, j.peer) for j in queue)]
        write(os.path.join(d, "status"), "\n".join(lines) + "\n")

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
        if j.state == "new" and parts[:1] == ["run"] and len(parts) >= 2:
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
                if a.hang:
                    hung.append(c)  # keep it open, never read, never answer
                    status()
                    continue
                j = Job(c)
                try:
                    cred = c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
                    j.peer = struct.unpack("3i", cred)[0]  # the client's PID as seen from here (host)
                except OSError:
                    pass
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
            while b"\n" in j.buf and j.sock.fileno() >= 0:
                line, j.buf = j.buf.split(b"\n", 1)
                on_line(j, line.decode(errors="replace").strip())
        if time.monotonic() >= next_beat:
            next_beat = time.monotonic() + a.beat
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
