#!/usr/bin/python3
"""watcher.py: the proc under the agent that looks into the basket every INTERVAL seconds and tells the agent about each new note (one JSON line on the agent's inbox socket), then renames the note to BASKET/<name>.told."""

import json
import os
import signal
import socket
import sys
import time

basket, inbox, interval = sys.argv[1], sys.argv[2], float(sys.argv[3])
stop = False


def on_term(*_):
    global stop
    stop = True


signal.signal(signal.SIGTERM, on_term)


def tell(msg):
    """one line to the agent; True when it answered ok"""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(2)
        s.connect(inbox)
        s.sendall((json.dumps(msg) + "\n").encode())
        ok = s.recv(16).startswith(b"ok")
        s.close()
        return ok
    except OSError as e:
        print("watcher: agent not reachable at %s: %s (will retry)" % (inbox, e), file=sys.stderr, flush=True)
        return False


tell({"kind": "hello", "pid": os.getpid(), "interval": interval, "t": time.monotonic()})
told = ticks = 0
while not stop:
    ticks += 1
    t_look = time.monotonic()
    try:
        names = sorted(n for n in os.listdir(basket) if n.endswith(".drop"))
    except OSError as e:
        names = []
        print("watcher: cannot list %s: %s" % (basket, e), file=sys.stderr, flush=True)
    for n in names:
        p = os.path.join(basket, n)
        try:
            note = json.loads(open(p).read())
        except (OSError, ValueError) as e:
            note = {"bad": str(e)}
        if tell({"kind": "drop", "file": n, "note": note, "t_seen": t_look, "t_sent": time.monotonic()}):
            # renamed in the same folder (BASKET/N.told): a move into a subfolder is EXDEV under the daemon's Landlock
            # domain (its ruleset does not handle LANDLOCK_ACCESS_FS_REFER, so every cross-folder rename is refused)
            os.replace(p, p + ".told")
            told += 1
    # sleep the rest of the interval (stop early on TERM)
    end = t_look + interval
    while not stop and time.monotonic() < end:
        time.sleep(min(0.05, max(0.0, end - time.monotonic())))
print("watcher: %d looks, %d notes told" % (ticks, told), flush=True)
