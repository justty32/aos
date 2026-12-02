#!/usr/bin/env python3
"""run.py - run everything for agent-sock-1202: unit tests, in-process latency bench, and (with --e2e) the aos-llm end-to-end run."""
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
S = os.path.expanduser("~/.aos/scratch/agent-sock-1202")
sys.path.insert(0, HERE)
import agentd  # noqa: E402


def bench(n):
    """ask / state round trips against an in-process agent with the fake brain (no model cost)."""
    agentd.log = lambda msg: None
    os.makedirs(S, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bench-", dir=S) as tmp:
        d = os.path.join(tmp, "bob")
        agent = agentd.Agent(d, agentd.FakeBrain(), ws=tmp)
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

        raw({"op": "state"})
        res = {
            "ask raw socket median ms (n=%d)" % n: [timed(lambda: raw({"op": "ask", "text": "q"})) for _ in range(n)],
            "ask tool median ms (n=%d)" % n: [timed(lambda: subprocess.run([os.path.join(d, "ask"), "q"],
                                                                           capture_output=True)) for _ in range(n)],
            "state raw socket median ms (n=%d)" % n: [timed(lambda: raw({"op": "state"})) for _ in range(n)],
            "state tool median ms (n=%d)" % n: [timed(lambda: subprocess.run([os.path.join(d, "state")],
                                                                             capture_output=True)) for _ in range(n)],
        }
        raw({"op": "stop"})
        th.join(10)
        for k, v in res.items():
            print("%-34s %.3f" % (k, statistics.median(v) * 1000))
        hist = sum(1 for _ in open(os.path.join(d, "history.jsonl")))
        print("%-34s %d (2 per turn: user, answer)" % ("history lines after bench", hist))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e2e", action="store_true", help="also run e2e.py (needs ~/.aos/scratch/agent-sock-1202/home)")
    ap.add_argument("--n", type=int, default=50)
    a = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, "test_agentd.py")], timeout=600)
    print("== bench (in-process fake brain)")
    bench(a.n)
    rc = r.returncode
    if a.e2e:
        print("== e2e (aos-llm + fake-brain llm kernel)")
        rc = rc or subprocess.run([sys.executable, os.path.join(HERE, "e2e.py")], timeout=900).returncode
    print("SUMMARY unit tests %s%s" % ("OK" if r.returncode == 0 else "FAILED", "" if not a.e2e else
                                       ", e2e %s" % ("OK" if rc == 0 else "FAILED")))
    return rc


if __name__ == "__main__":
    sys.exit(main())
