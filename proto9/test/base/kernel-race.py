#!/usr/bin/env python3
"""kernel-race.py: helper of kernel-race.sh. `kernel-race.py <home> <root> <proc id> <tries> <delay s>`: for each try make
sure the proc runs, send `kernel kill <id>` from a thread, wait (spinning) until the old process is gone, sleep <delay>, send
`kernel start <id>`; after 1 s print "try N: kill=<rc> start=<rc> status=<status> live=<number of live pids of the proc>"."""
import os, sys, threading, time

home, root, pid_, tries, delay = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
sys.path.insert(0, os.path.join(home, 'lib', 'base'))
import aos_path  # noqa: E402,F401
from aos_req import capture  # noqa: E402

PIDS = os.path.join(root, 'kernel', 'procs', pid_, 'pids')


def kreq(*a):
    return capture(root, ['kernel', *a], b'', timeout=30)[0]


def alive(p):
    try:
        with open(f'/proc/{p}/stat') as f:
            return f.read().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError:
        return False


def pids():
    try:
        return [int(x) for x in open(PIDS).read().split()]
    except OSError:
        return []


def status():
    t = capture(root, ['kernel', 'ls', '-l'], b'', timeout=10)[1]
    return next((ln.split('\t')[1] for ln in t.splitlines() if ln.split('\t')[0] == pid_), '?')


for n in range(1, tries + 1):
    if status() != 'running':
        kreq('start', pid_)
    time.sleep(0.2)
    old = [p for p in pids() if alive(p)]
    res = {}
    th = threading.Thread(target=lambda: res.update(kill=kreq('kill', pid_)))
    th.start()
    while any(alive(p) for p in old):
        pass
    time.sleep(delay)
    res['start'] = kreq('start', pid_)
    th.join()
    time.sleep(1)
    live = [p for p in pids() if alive(p)]
    print(f'try {n}: kill={res["kill"]} start={res["start"]} status={status()} live={len(live)}', flush=True)
    if len(live) > 1 or (live and status() != 'running'):
        for p in live:       # never leave a stray one behind (they are ours: started by this try)
            try:
                os.kill(p, 9)
            except OSError:
                pass
