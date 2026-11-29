#!/usr/bin/env python3
"""liveproc: a running process that keeps a live layer folder: .aos/ (description, interfaces/aos/layer, at), a status file rewritten every 0.5 s, and a path unix socket sock that answers one line per connection."""

import os
import signal
import socket
import sys
import threading
import time


def write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def main():
    if len(sys.argv) != 2:
        print("usage: liveproc.py DIR   (keeps DIR until SIGTERM)", file=sys.stderr)
        return 2
    d = os.path.abspath(sys.argv[1])
    os.makedirs(os.path.join(d, ".aos", "interfaces", "aos"), exist_ok=True)
    write(os.path.join(d, ".aos", "description"), "liveproc layer: status rewritten every 0.5 s, a unix socket sock\n")
    write(os.path.join(d, ".aos", "interfaces", "aos", "layer"), "")
    write(os.path.join(d, ".aos", "at"), "/live/proc\n")
    sp = os.path.join(d, "sock")
    try:
        os.unlink(sp)
    except FileNotFoundError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(sp)
    os.chmod(sp, 0o666)
    srv.listen(16)
    stop = threading.Event()
    answered = [0]

    def serve():
        while not stop.is_set():
            try:
                c, _ = srv.accept()
            except OSError:
                return
            with c:
                answered[0] += 1
                try:
                    c.sendall(b"liveproc pid %d answer %d\n" % (os.getpid(), answered[0]))
                except OSError:
                    pass

    threading.Thread(target=serve, daemon=True).start()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    n = 0
    while not stop.is_set():
        n += 1
        write(os.path.join(d, "status"), "tick %d time %.3f pid %d\n" % (n, time.time(), os.getpid()))
        stop.wait(0.5)
    srv.close()
    for f in ("sock", "status"):
        try:
            os.unlink(os.path.join(d, f))
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
