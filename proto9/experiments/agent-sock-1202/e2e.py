#!/usr/bin/env python3
"""e2e.py - end-to-end run of agentd.py as its own process against fakellm.py over HTTP; counts file operations, idle CPU, latency; asserts."""
import argparse
import collections
import http.client
import json
import os
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.realpath(__file__))
S = os.environ.get("AGENTD_SCRATCH") or os.path.expanduser("~/.aos/scratch/agent-sock-1202/round6")
ap = argparse.ArgumentParser()
ap.add_argument("--run", default=os.path.join(S, "e2e"), help="throwaway run directory (wiped first)")
ap.add_argument("--idle-s", type=float, default=30)
ap.add_argument("--n", type=int, default=10, help="asks for the latency medians")
a = ap.parse_args()
R = os.path.abspath(a.run)
if os.path.exists(R):
    for root, dirs, files in os.walk(R):
        os.chmod(root, 0o700)
        for d in dirs:
            os.chmod(os.path.join(root, d), 0o700)
    shutil.rmtree(R)
os.makedirs(os.path.join(R, "ws"))
os.makedirs(os.path.join(R, "logs"))
os.makedirs(os.path.join(R, "xdg"), 0o700)
# The agent starts in WS (its work area) without --dir: its per-process directory is XDG/aos/proc/PID (XDG is a
# test directory, not the real $XDG_RUNTIME_DIR); BOB is that directory, reached as WS/.aos/agent/use.
WS = os.path.join(R, "ws")
AD = os.path.join(WS, ".aos", "agent")
USE = os.path.join(AD, "use")
BOB = None
env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_BASE_URL", "OPENAI_API_KEY", "AOS_AGENT_MODEL")}
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["XDG_RUNTIME_DIR"] = os.path.join(R, "xdg")
procs, results, failures = [], {}, []


def out(k, v):
    results[k] = v
    print("%-44s %s" % (k, json.dumps(v)), flush=True)


def check(what, ok):
    print("%-44s %s" % ("CHECK " + what, "ok" if ok else "FAILED"), flush=True)
    if not ok:
        failures.append(what)


def tool(name, *args, timeout=60):
    t0 = time.monotonic()
    r = subprocess.run([os.path.join(USE, name), *args], capture_output=True, text=True, timeout=timeout,
                       stdin=subprocess.DEVNULL, env=env)
    if r.returncode != 0:
        raise SystemExit("%s failed (%d): %s" % (name, r.returncode, r.stderr))
    return r.stdout, time.monotonic() - t0


def proc_io(pid):
    with open("/proc/%d/io" % pid) as f:
        return {k: int(v) for k, v in (line.split(": ") for line in f)}


def cpu_ticks(pid):
    with open("/proc/%d/stat" % pid) as f:
        fields = f.read().rsplit(")", 1)[1].split()
    return int(fields[11]) + int(fields[12]), int(fields[17])        # utime+stime, num_threads


def run_ns(pid):
    with open("/proc/%d/schedstat" % pid) as f:                       # time on CPU, nanoseconds
        return int(f.read().split()[0])


def watch(seconds, stopfile, log):
    return subprocess.Popen([sys.executable, os.path.join(HERE, "inowatch.py"), "--mode", "write", "--seconds",
                             str(seconds), "--stop", stopfile, "--out", log, "--flat", "/tmp",
                             "--flat", os.path.expanduser("~"), R], env=env)


def place(p):
    if p.startswith(BOB + "/") or p == BOB:
        return "bob"                  # the per-process directory
    if p.startswith(AD + "/") or p == AD:
        return "agentdir"             # the work area's .aos/agent
    if p.startswith(os.path.join(R, "logs")):
        return "logs"                 # the watcher's own log and the stop file live here
    if p.startswith(R + "/"):
        return "run"                  # the workspace and the rest of the run directory
    return "outside"                  # /tmp and ~ (flat): any process on the machine, shown but not checked


def events(log):
    rows = []
    for line in open(log):
        if line.startswith("#"):
            continue
        t, wall, m, cookie, p = line.rstrip("\n").split("\t")
        if place(p) != "logs":
            rows.append((place(p), m, p))
    return rows


def ops(rows):
    """Logical write operations, same rules as fsm-writes-1202's ops.py, plus MODIFY."""
    n = collections.Counter()
    for where, m, p in rows:
        base, isdir = os.path.basename(p), "ISDIR" in m
        if "|" in m and not isdir:
            continue
        kind = None
        if m.startswith("MOVED_TO"):
            kind = "replace"
        elif m == "CLOSE_WRITE" and not base.startswith("."):
            kind = "inplace"
        elif m == "MODIFY":
            kind = "modify"
        elif m.startswith("DELETE") and not m.startswith("DELETE_SELF"):
            kind = "unlink"
        elif m.startswith("CREATE") and isdir:
            kind = "mkdir"
        if kind:
            n[(where, kind)] += 1
    return n


def watched(name, fn, settle=1.0):
    """Run fn() under inowatch (R recursive, /tmp and ~ flat); return fn's result and the event rows."""
    stop = os.path.join(R, "logs", name + ".stop")
    log = os.path.join(R, "logs", name + ".tsv")
    w = watch(300, stop, log)
    time.sleep(1)
    io0 = proc_io(agent.pid)
    res = fn()
    time.sleep(settle)
    io1 = proc_io(agent.pid)
    open(stop, "w").close()
    w.wait(30)
    rows = events(log)
    o = ops(rows)
    for where in ("bob", "agentdir", "run", "outside"):
        out("%s: %s inotify events" % (name, where), sum(1 for r in rows if r[0] == where))
        out("%s: %s ops (no MODIFY)" % (name, where), sum(v for (w_, k), v in o.items() if w_ == where and
                                                          k != "modify"))
    out("%s: bob events" % name, [" ".join((m, os.path.relpath(p, BOB))) for w_, m, p in rows if w_ == "bob"])
    out("%s: agent dir events" % name, [" ".join((m, os.path.relpath(p, AD))) for w_, m, p in rows
                                         if w_ == "agentdir"])
    out("%s: run dir events" % name, [" ".join((m, os.path.relpath(p, R))) for w_, m, p in rows if w_ == "run"][:10])
    out("%s: /tmp and ~ events (any process)" % name, [" ".join((m, p)) for w_, m, p in rows if w_ == "outside"][:10])
    io = [io1["write_bytes"] - io0["write_bytes"], io1["syscw"] - io0["syscw"]]
    out("%s: agent write_bytes / write syscalls" % name, io)
    return res, rows, o, io


try:
    llm = subprocess.Popen([sys.executable, os.path.join(HERE, "fakellm.py")], stdout=subprocess.PIPE, text=True,
                           env=env, stderr=open(os.path.join(R, "logs", "fakellm.err"), "w"))
    procs.append(llm)
    URL = llm.stdout.readline().strip()
    out("fake endpoint", URL)
    agent = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"),
                              "--llm-url", URL, "--model", "fake-model"], env=env, cwd=WS,
                             stderr=open(os.path.join(R, "logs", "agentd.err"), "w"))
    procs.append(agent)
    end = time.monotonic() + 20
    while not os.path.exists(os.path.join(USE, "sock")):
        if agent.poll() is not None or time.monotonic() > end:
            raise SystemExit("agent did not come up; see %s/logs/agentd.err" % R)
        time.sleep(0.05)
    time.sleep(0.3)
    BOB = os.path.realpath(USE)
    out("per-process dir", os.path.relpath(BOB, R))
    out("agent dir after start", sorted(os.listdir(AD)))

    def state():
        return json.loads(tool("state.out")[0])

    answer, dt = tool("ask", "NOTOOL first question")
    out("ask without tool: answer", answer.strip())
    answer, dt = tool("ask", "RUNTOOL please")
    out("ask with tool call: answer", answer.strip())

    # one turn: 2 model calls + 1 tool call; nothing saved by default
    s0 = state()
    (answer, dt), rows, o, turn_io = watched("turn", lambda: tool("ask", "RUNTOOL again"))
    s1 = state()
    out("turn: seconds", round(dt, 3))
    out("turn: model calls / processes started", [s1["brain"]["calls"] - s0["brain"]["calls"],
                                                  s1["spawned"] - s0["spawned"]])
    check("one turn = 2 model calls + 1 shell", (s1["brain"]["calls"] - s0["brain"]["calls"],
                                                 s1["spawned"] - s0["spawned"]) == (2, 1))
    check("one turn: 0 events in bob", not [r for r in rows if r[0] == "bob"])
    check("one turn: 0 events in .aos/agent", not [r for r in rows if r[0] == "agentdir"])
    check("one turn: 0 events in the rest of the run dir", not [r for r in rows if r[0] == "run"])
    check("one turn: agent write_bytes 0", turn_io[0] == 0)
    check("one turn: no save file", not os.path.exists(os.path.join(AD, "saved.jsonl")))

    # one save
    (txt, _), rows, o, _ = watched("save", lambda: tool("ctl", "save"))
    out("save: output", txt.strip())
    out("save: file bytes", os.path.getsize(os.path.join(AD, "saved.jsonl")))
    check("one save = 1 replace in .aos/agent, nothing else",
          collections.Counter({k: v for k, v in o.items() if k[0] != "outside"})   # outside: other processes
          == collections.Counter({("agentdir", "replace"): 1, ("agentdir", "modify"): o[("agentdir", "modify")]})
          and not [r for r in rows if r[0] in ("bob", "run")])

    # autosave on: one new turn -> exactly one write, then idle with nothing new
    tool("ctl", "autosave", "5")
    s0 = state()
    watched("autosave", lambda: (tool("ask", "NOTOOL for autosave"), time.sleep(7)))
    s1 = state()
    out("autosave: saves during 1 turn + 7 s", s1["autosaves"] - s0["autosaves"])
    check("autosave: one write for one turn", s1["autosaves"] - s0["autosaves"] == 1 and not s1["dirty"])

    # idle with autosave on and nothing new: CPU, threads, processes, file operations
    time.sleep(1)
    st0 = state()
    stop = os.path.join(R, "logs", "idle.stop")
    w = watch(a.idle_s + 30, stop, os.path.join(R, "logs", "idle.tsv"))
    time.sleep(1)
    c0, th0 = cpu_ticks(agent.pid)
    n0, t0 = run_ns(agent.pid), time.monotonic()
    time.sleep(a.idle_s)
    c1, th1 = cpu_ticks(agent.pid)
    n1, t1 = run_ns(agent.pid), time.monotonic()
    open(stop, "w").close()
    w.wait(30)
    st1 = state()
    rows = events(os.path.join(R, "logs", "idle.tsv"))
    out("idle autosave setting", st1["autosave"])
    out("idle seconds", round(t1 - t0, 2))
    out("idle agent CPU ns (schedstat)", n1 - n0)
    out("idle agent threads before/after", [th0, th1])
    out("idle processes started / saves / model calls", [st1["spawned"] - st0["spawned"], st1["saves"] - st0["saves"],
                                                         st1["brain"]["calls"] - st0["brain"]["calls"]])
    out("idle: bob / .aos/agent / run dir / (/tmp and ~, any process) events",
        [sum(1 for r in rows if r[0] == w_) for w_ in ("bob", "agentdir", "run", "outside")])
    check("idle: 0 events in bob", not [r for r in rows if r[0] == "bob"])
    check("idle: 0 events in .aos/agent", not [r for r in rows if r[0] == "agentdir"])
    check("idle: 0 events in the rest of the run dir", not [r for r in rows if r[0] == "run"])
    check("idle: one thread, nothing started, nothing saved",
          (th0, th1, st1["spawned"] - st0["spawned"], st1["saves"] - st0["saves"]) == (1, 1, 0, 0))
    check("idle: CPU under 1 ms in %g s" % a.idle_s, n1 - n0 < 1_000_000)
    tool("ctl", "autosave", "off")

    # say.in: write one line -> the turn starts (polled on the socket every ~1 ms)
    def raw(obj):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
            c.connect(os.path.join(USE, "sock"))
            c.sendall((json.dumps(obj) + "\n").encode())
            return [json.loads(x) for x in c.makefile("rb")]

    def raw_state():
        return raw({"op": "ctl", "cmd": "state"})[-1]

    def via_fifo(i):
        while raw_state()["stage"] != "idle":
            time.sleep(0.01)
        nid = raw_state()["next_id"]
        t = time.monotonic()
        fd = os.open(os.path.join(USE, "say.in"), os.O_WRONLY)
        os.write(fd, b"NOTOOL via say.in %d\n" % i)
        os.close(fd)
        while raw_state()["current"] != nid and raw_state()["turns"] < nid:
            time.sleep(0.001)
        return time.monotonic() - t

    (dt, _), rows, o, _ = watched("sayin", lambda: (via_fifo(-1), None), settle=2)
    out("say.in one delivery -> turn start ms", round(dt * 1000, 2))
    rtt = [via_fifo(i) for i in range(a.n)]
    out("say.in -> turn start median ms (n=%d)" % a.n, round(statistics.median(rtt) * 1000, 2))
    out("say.in -> turn start min/max ms", [round(min(rtt) * 1000, 2), round(max(rtt) * 1000, 2)])
    while raw_state()["stage"] != "idle":
        time.sleep(0.05)

    # latency
    rtt = [tool("ask", "NOTOOL latency %d" % i)[1] for i in range(a.n)]
    out("ask tool, HTTP fake model, median ms (n=%d)" % a.n, round(statistics.median(rtt) * 1000, 2))
    rtt = []
    for i in range(50):
        t = time.monotonic()
        raw({"op": "ask", "text": "NOTOOL raw %d" % i})
        rtt.append(time.monotonic() - t)
    out("ask raw socket, HTTP fake model, median ms (n=50)", round(statistics.median(rtt) * 1000, 3))
    u = urllib.parse.urlsplit(URL)
    body = json.dumps({"model": "x", "messages": [{"role": "user", "content": "NOTOOL direct"}]})
    rtt = []
    for i in range(50):                               # baseline: the same HTTP call without the agent
        t = time.monotonic()
        c = http.client.HTTPConnection(u.hostname, u.port, timeout=10)
        c.request("POST", u.path + "/chat/completions", body, {"Content-Type": "application/json"})
        c.getresponse().read()
        c.close()
        rtt.append(time.monotonic() - t)
    out("HTTP call alone, no agent, median ms (n=50)", round(statistics.median(rtt) * 1000, 3))
    rtt = [tool("state.out")[1] for i in range(50)]
    out("state.out tool median ms (n=50)", round(statistics.median(rtt) * 1000, 2))
    rtt = []
    for i in range(50):
        t = time.monotonic()
        raw_state()
        rtt.append(time.monotonic() - t)
    out("state raw socket median ms (n=50)", round(statistics.median(rtt) * 1000, 3))
    out("agent threads at the end", cpu_ticks(agent.pid)[1])
    check("agent stays one thread", cpu_ticks(agent.pid)[1] == 1)
    out("stop", tool("ctl", "stop")[0].strip())
    out("agent exit code", agent.wait(10))
    check("clean exit", agent.returncode == 0)
    out("per-process dir after stop", os.path.lexists(BOB))
    out("agent dir after stop", sorted(os.listdir(AD)))
    check("per-process dir removed", not os.path.lexists(BOB))
    check("marker and links removed, save kept", sorted(os.listdir(AD)) == ["saved.jsonl"])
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
    json.dump(results, f, indent=1, ensure_ascii=False)
print("e2e %s; logs in %s" % ("OK" if not failures else "FAILED: " + "; ".join(failures),
                              R.replace(os.path.expanduser("~"), "~")))
sys.exit(1 if failures else 0)
