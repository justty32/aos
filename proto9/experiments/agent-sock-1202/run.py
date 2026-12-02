#!/usr/bin/env python3
"""run.py - run everything for agent-sock-1202: unit tests, in-process latency bench, and (with --e2e) the end-to-end run against fakellm.py."""
import argparse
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
S = os.environ.get("AGENTD_SCRATCH") or os.path.expanduser("~/.aos/scratch/agent-sock-1202/round6")
sys.dont_write_bytecode = True                        # no __pycache__ in the repo
sys.path.insert(0, HERE)
import agentd  # noqa: E402


def bench(n):
    """ask / state round trips against an in-process agent with the fake brain (no model cost)."""
    agentd.log = lambda msg: None
    os.makedirs(S, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bench-", dir=S) as tmp:
        d = os.path.join(tmp, "bob")
        started = []                                  # when the brain was first called for a turn

        def stamp(messages, tools):
            started.append(time.monotonic())
            return {"content": "ok"}
        brain = agentd.FakeBrain()
        agent = agentd.Agent(d, brain, cwd=tmp)        # --dir mode: d is the per-process directory, tmp the work area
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e2e", action="store_true", help="also run e2e.py (agent as its own process against fakellm.py)")
    ap.add_argument("--n", type=int, default=50)
    a = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, os.path.join(HERE, "test_agentd.py")], timeout=900, env=env)
    print("== bench (in-process fake brain)")
    bench(a.n)
    rc = r.returncode
    if a.e2e:
        print("== e2e (agentd process + fakellm.py over HTTP)")
        rc = rc or subprocess.run([sys.executable, os.path.join(HERE, "e2e.py")], timeout=900, env=env).returncode
    print("SUMMARY unit tests %s%s" % ("OK" if r.returncode == 0 else "FAILED", "" if not a.e2e else
                                       ", e2e %s" % ("OK" if rc == 0 else "FAILED")))
    return rc


if __name__ == "__main__":
    sys.exit(main())
