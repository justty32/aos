#!/usr/bin/env python3
"""run.py - run everything for agent-sock-1202: the 300-line check, the unit tests (test_agentd.py and every
tests/test_*.py), the in-process latency bench, and (with --e2e) the end-to-end run against fakellm.py."""
import argparse
import glob
import asyncio
import json
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.realpath(__file__))
S = os.environ.get("AGENTD_SCRATCH") or os.path.expanduser("~/.aos/scratch/agent-sock-1202/round7")
sys.dont_write_bytecode = True                        # no __pycache__ in the repo
sys.path.insert(0, HERE)
import core.text  # noqa: E402
from core.agent import Agent  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
MAX_LINES = 300
LONG_OK = {"test_agentd.py"}                          # split by someone else next (see 架構.md)


def bench(n):
    """ask / state round trips against an in-process agent with the fake brain (no model cost)."""
    core.text.quiet = True
    os.makedirs(S, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bench-", dir=S) as tmp:
        d = os.path.join(tmp, "bob")
        started = []                                  # when the brain was first called for a turn

        def stamp(messages, tools):
            started.append(time.monotonic())
            return {"content": "ok"}
        brain = FakeBrain()
        agent = Agent(d, brain, cwd=tmp)        # --dir mode: d is the per-process directory, tmp the work area
        agent.setup()
        th = threading.Thread(target=lambda: asyncio.run(agent.serve()), daemon=True)
        th.start()

        def raw(obj):
            for _ in range(200):
                try:
                    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
                        c.connect(os.path.join(d, "sock"))
                        c.sendall((json.dumps(obj) + "\n").encode())
                        return c.makefile("rb").read()
                except (FileNotFoundError, ConnectionRefusedError):
                    time.sleep(0.02)

        def timed(fn):
            t = time.monotonic()
            fn()
            return time.monotonic() - t

        def via_fifo():
            """echo-like write into say.in -> the turn's first brain call."""
            brain.script.append(stamp)
            k = len(started)
            t = time.monotonic()
            fd = os.open(os.path.join(d, "say.in"), os.O_WRONLY)
            os.write(fd, b"q\n")
            os.close(fd)
            while len(started) == k:
                time.sleep(0.0002)
            return started[k] - t

        state = {"op": "ctl", "cmd": "state"}
        raw(state)
        res = {
            "ask raw socket median ms (n=%d)" % n: [timed(lambda: raw({"op": "ask", "text": "q"})) for _ in range(n)],
            "ask tool median ms (n=%d)" % n: [timed(lambda: subprocess.run([os.path.join(d, "ask"), "q"],
                                                                           capture_output=True)) for _ in range(n)],
            "state raw socket median ms (n=%d)" % n: [timed(lambda: raw(state)) for _ in range(n)],
            "state.out tool median ms (n=%d)" % n: [timed(lambda: subprocess.run([os.path.join(d, "state.out")],
                                                                                 capture_output=True))
                                                    for _ in range(n)],
            "say.in write -> turn start ms (n=%d)" % n: [via_fifo() for _ in range(n)],
        }
        names = sorted(os.listdir(d))
        raw({"op": "ctl", "cmd": "stop"})
        th.join(10)
        for root, dirs, files in os.walk(tmp):        # the agent leaves its --dir directory read-only
            os.chmod(root, 0o700)
            for x in dirs:
                os.chmod(os.path.join(root, x), 0o700)
        for k, v in res.items():
            print("%-38s %.3f" % (k, statistics.median(v) * 1000))
        print("%-38s %s" % ("bob after bench (nothing saved)", " ".join(names)))


def too_long():
    """Every .py here over MAX_LINES lines (test_agentd.py excepted) -> [(path, lines)]; prints them all."""
    bad = []
    for root, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", "results", ".git")]
        for f in sorted(files):
            if f.endswith(".py"):
                p = os.path.join(root, f)
                with open(p, "rb") as fh:
                    n = fh.read().count(b"\n")
                rel = os.path.relpath(p, HERE)
                over = n > MAX_LINES and rel not in LONG_OK
                print("%-28s %5d%s" % (rel, n, "  OVER %d" % MAX_LINES if over else
                                       ("  (allowed for now)" if n > MAX_LINES else "")))
                if over:
                    bad.append((rel, n))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e2e", action="store_true", help="also run e2e.py (agent as its own process against fakellm.py)")
    ap.add_argument("--n", type=int, default=50)
    a = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    print("== .py files and their lines (at most %d each)" % MAX_LINES)
    long_files = too_long()
    failed = []
    for t in [os.path.join(HERE, "test_agentd.py")] + sorted(glob.glob(os.path.join(HERE, "tests", "test_*.py"))):
        print("== %s" % os.path.relpath(t, HERE))
        if subprocess.run([sys.executable, t], timeout=900, env=env).returncode != 0:
            failed.append(os.path.relpath(t, HERE))
    try:
        os.rmdir(os.environ.get("AGENTD_TEST_TMP") or os.path.join(tempfile.gettempdir(), "agentd-tests-%d"
                                                                    % os.getuid()))
    except OSError:
        pass                                          # not empty or not there
    print("== bench (in-process fake brain)")
    bench(a.n)
    e2e = 0
    if a.e2e:
        print("== e2e (agentd process + fakellm.py over HTTP)")
        e2e = subprocess.run([sys.executable, os.path.join(HERE, "e2e.py")], timeout=900, env=env).returncode
    print("SUMMARY files over %d lines %s, unit tests %s%s" % (
        MAX_LINES, ", ".join("%s (%d)" % x for x in long_files) or "none",
        "OK" if not failed else "FAILED: " + ", ".join(failed),
        "" if not a.e2e else ", e2e %s" % ("OK" if e2e == 0 else "FAILED")))
    return 1 if long_files or failed or e2e else 0


if __name__ == "__main__":
    sys.exit(main())
