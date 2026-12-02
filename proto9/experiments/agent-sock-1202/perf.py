#!/usr/bin/env python3
"""perf.py - the numbers e2e.py does not take: how long agentd takes to start (program start -> the socket answers),
memory (RSS) right after the start and after 50 turns, ctl state through the tool and on the socket, ask through the
tool and on the socket, and how long loading the parts takes. The agent runs as its own process against fakellm.py."""
import argparse
import json
import os
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
S = os.environ.get("AGENTD_SCRATCH") or os.path.expanduser("~/.aos/scratch/agent-sock-1202/round8")
ap = argparse.ArgumentParser()
ap.add_argument("--run", default=os.path.join(S, "perf"), help="throwaway run directory (wiped first)")
ap.add_argument("--starts", type=int, default=5)
ap.add_argument("--turns", type=int, default=50)
ap.add_argument("--n", type=int, default=50)
a = ap.parse_args()
R = os.path.abspath(a.run)
if os.path.exists(R):
    for root, dirs, files in os.walk(R):
        os.chmod(root, 0o700)
    shutil.rmtree(R)
os.makedirs(R)
os.mkdir(os.path.join(R, "xdg"), 0o700)
env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_BASE_URL", "OPENAI_API_KEY", "AOS_AGENT_MODEL")}
env.update(PYTHONDONTWRITEBYTECODE="1", XDG_RUNTIME_DIR=os.path.join(R, "xdg"))
procs, results = [], {}


def out(k, v):
    results[k] = v
    print("%-52s %s" % (k, json.dumps(v)), flush=True)


def raw(ws, obj, timeout=30):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
        c.settimeout(timeout)
        c.connect(os.path.join(ws, ".aos", "agent", "use", "sock"))
        c.sendall((json.dumps(obj) + "\n").encode())
        return [json.loads(x) for x in c.makefile("rb")]


def tool(ws, name, *args):
    t = time.monotonic()
    r = subprocess.run([os.path.join(ws, ".aos", "agent", "use", name), *args], cwd=ws, env=env,
                       capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise SystemExit("%s %s failed: %s" % (name, args, r.stderr))
    return time.monotonic() - t


def rss_kib(pid):
    with open("/proc/%d/status" % pid) as f:
        return next(int(line.split()[1]) for line in f if line.startswith("VmRSS:"))


def start(ws, url):
    """-> (process, seconds from Popen to an answer on the socket)."""
    os.makedirs(ws, exist_ok=True)
    t = time.monotonic()
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), "--llm-url", url, "--model", "fake"],
                         env=env, cwd=ws, stdin=subprocess.DEVNULL, stderr=open(os.path.join(R, "agentd.err"), "a"))
    procs.append(p)
    while True:
        try:
            raw(ws, {"op": "ctl", "cmd": "state"}, 2)
            return p, time.monotonic() - t
        except (OSError, ValueError, IndexError):
            if p.poll() is not None or time.monotonic() - t > 20:
                raise SystemExit("agent did not start; see %s/agentd.err" % R)
            time.sleep(0.002)


def stop(ws, p):
    raw(ws, {"op": "ctl", "cmd": "stop"})
    p.wait(10)


def med_ms(xs, digits=2):
    return round(statistics.median(xs) * 1000, digits)


PARTS_PROBE = r"""
import json, os, sys, tempfile, time
sys.dont_write_bytecode = True
sys.path.insert(0, %r)
import core.text; core.text.quiet = True
from core import parts as P
from core.agent import Agent
from core.brain_fake import FakeBrain
took, real = [], P.load
def timed(*a, **k):
    t = time.perf_counter(); got = real(*a, **k); took.append(time.perf_counter() - t); return got
P.load = timed
for _ in range(2):
    a = Agent(None, FakeBrain(), cwd=tempfile.mkdtemp(dir=%r))
print(json.dumps({"parts": len(a.parts), "first": took[0], "again": took[1]}))
"""


try:
    llm = subprocess.Popen([sys.executable, os.path.join(HERE, "fakellm.py")], stdout=subprocess.PIPE, text=True,
                           env=env, stderr=subprocess.DEVNULL)
    procs.append(llm)
    url = llm.stdout.readline().strip()

    # loading the parts: in a fresh python (first: imports and attach; again: attach only)
    loads = []
    for i in range(5):
        r = subprocess.run([sys.executable, "-c", PARTS_PROBE % (HERE, R)], env=env, capture_output=True, text=True)
        loads.append(json.loads(r.stdout))
    out("parts loaded", loads[0]["parts"])
    out("parts load, first in a process (import+attach), median ms", med_ms([x["first"] for x in loads]))
    out("parts load, again (attach only), median ms", med_ms([x["again"] for x in loads], 3))

    # start: program start -> the socket answers; RSS right after
    took, rss = [], []
    for i in range(a.starts):
        ws = os.path.join(R, "ws%d" % i)
        p, dt = start(ws, url)
        took.append(dt)
        rss.append(rss_kib(p.pid))
        stop(ws, p)
    out("start -> socket answers, median ms (n=%d)" % a.starts, med_ms(took, 1))
    out("start -> socket answers, min/max ms", [round(min(took) * 1000, 1), round(max(took) * 1000, 1)])
    out("RSS right after start, median KiB", int(statistics.median(rss)))

    ws = os.path.join(R, "ws")
    p, _ = start(ws, url)
    out("RSS right after start (the long-running one) KiB", rss_kib(p.pid))
    for i in range(a.turns):                                      # every 5th turn runs the shell tool
        what = "RUNTOOL turn %d" % i if i % 5 == 4 else "NOTOOL turn %d with some words to keep" % i
        if not raw(ws, {"op": "ask", "text": what})[-1].get("ok"):
            raise SystemExit("turn %d failed" % i)
    st = raw(ws, {"op": "ctl", "cmd": "state"})[-1]
    out("after %d turns: turns / messages / conversation bytes" % a.turns,
        [st["turns"], st["messages"], st.get("context", {}).get("bytes")])
    out("RSS after %d turns KiB" % a.turns, rss_kib(p.pid))

    t = [tool(ws, "ctl", "state") for _ in range(a.n)]
    out("ctl state through the tool, median ms (n=%d)" % a.n, med_ms(t))
    t = []
    for _ in range(a.n):
        t0 = time.monotonic()
        raw(ws, {"op": "ctl", "cmd": "state"})
        t.append(time.monotonic() - t0)
    out("ctl state on the socket, median ms (n=%d)" % a.n, med_ms(t, 3))
    t = [tool(ws, "ask", "NOTOOL latency %d" % i) for i in range(a.n)]
    out("ask through the tool, fake model, median ms (n=%d)" % a.n, med_ms(t))
    t = []
    for i in range(a.n):
        t0 = time.monotonic()
        raw(ws, {"op": "ask", "text": "NOTOOL raw %d" % i})
        t.append(time.monotonic() - t0)
    out("ask on the socket, fake model, median ms (n=%d)" % a.n, med_ms(t, 3))
    out("RSS at the end KiB", rss_kib(p.pid))
    stop(ws, p)
finally:
    for p in procs:
        if p.poll() is None:
            p.send_signal(signal.SIGTERM)
    for p in procs:
        try:
            p.wait(30)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(5)
with open(os.path.join(R, "results.json"), "w") as f:
    json.dump(results, f, indent=1)
