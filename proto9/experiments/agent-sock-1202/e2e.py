#!/usr/bin/env python3
"""e2e.py - end-to-end run of agentd.py through a real aos-llm and a throwaway fake-brain llm kernel; counts file operations, idle CPU, latency."""
import argparse
import collections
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
S = os.path.expanduser("~/.aos/scratch/agent-sock-1202")
ap = argparse.ArgumentParser()
ap.add_argument("--home", default=os.path.join(S, "home"), help="AOS home copy with bin/aos-llm, bin/aos-daemon, py/tools")
ap.add_argument("--run", default=os.path.join(S, "e2e"), help="throwaway run directory (wiped first)")
ap.add_argument("--idle-s", type=float, default=30)
ap.add_argument("--n", type=int, default=10, help="asks for the latency median")
a = ap.parse_args()
R, H = os.path.abspath(a.run), os.path.abspath(a.home)
if os.path.exists(R):
    for root, dirs, files in os.walk(R):
        os.chmod(root, 0o755)
    shutil.rmtree(R)
os.makedirs(os.path.join(R, "stacks/llm"))
os.makedirs(os.path.join(R, "ws"))
BOB, KST = os.path.join(R, "bob"), os.path.join(R, "stacks/llm")
env = {k: v for k, v in os.environ.items() if not k.startswith("AOS_")}
env.update(AOS_HOME=H, PATH=os.pathsep.join([os.path.join(H, "bin"), env["PATH"]]))
script = [{"when": "NOTOOL", "content": "plain answer"},
          {"when": "RUNTOOL", "tool_calls": [{"name": "shell", "arguments": {"command": "echo tool-ran"}}]}]
with open(os.path.join(R, "kernel.json"), "w") as f:
    json.dump({"exec": os.path.join(H, "py/tools/base/llm_fake"), "endpoint": "turn",
               "endpoints": {"turn": {"script": script}}}, f)
with open(os.path.join(R, "kernel_daemon.json"), "w") as f:
    json.dump({"interval_ms": 300, "exec": {"argv": [os.path.join(H, "py/tools/aos/kernel_llm/_entry"),
                                                     os.path.join(R, "kernel.json")]}}, f)
procs, results = [], {}
err = open(os.path.join(R, "daemons.err"), "w")


def out(k, v):
    results[k] = v
    print("%-34s %s" % (k, json.dumps(v)), flush=True)


def tool(name, *args, timeout=60):
    t0 = time.monotonic()
    r = subprocess.run([os.path.join(BOB, name), *args], capture_output=True, text=True, timeout=timeout,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise SystemExit("%s failed (%d): %s" % (name, r.returncode, r.stderr))
    return r.stdout, time.monotonic() - t0


def cpu_ticks(pid):
    with open("/proc/%d/stat" % pid) as f:
        fields = f.read().rsplit(")", 1)[1].split()
    return int(fields[11]) + int(fields[12]), int(fields[17])        # utime+stime, num_threads


def run_ns(pid):
    with open("/proc/%d/schedstat" % pid) as f:                       # time on CPU, nanoseconds
        return int(f.read().split()[0])


def forks_total():
    with open("/proc/stat") as f:
        return next(int(line.split()[1]) for line in f if line.startswith("processes "))


def watch(seconds, stopfile, log):
    return subprocess.Popen([sys.executable, os.path.join(HERE, "inowatch.py"), "--mode", "write", "--seconds",
                             str(seconds), "--stop", stopfile, "--out", log, BOB, KST])


def count(log):
    """Logical write operations per place, same rules as fsm-writes-1202's ops.py, plus MODIFY (appends on a kept-open fd)."""
    ops, raw = collections.Counter(), collections.Counter()
    for line in open(log):
        if line.startswith("#"):
            continue
        t, wall, m, cookie, p = line.rstrip("\n").split("\t")
        where = "bob" if p.startswith(BOB) else "kernel"
        raw[where] += 1
        base, isdir = os.path.basename(p), "ISDIR" in m
        kind = None
        if "|" in m and not isdir:
            continue
        if m.startswith("MOVED_TO"):
            kind = "dir-rename-in" if isdir else "replace"
        elif m == "CLOSE_WRITE" and not base.startswith("."):
            kind = "inplace"
        elif m == "MODIFY":
            kind = "modify"
        elif m.startswith("DELETE") and not m.startswith("DELETE_SELF"):
            kind = "rmdir" if isdir else "unlink"
        elif m.startswith("CREATE") and isdir:
            kind = "mkdir"
        if kind:
            ops[(where, kind, os.path.relpath(p, R))] += 1
    return ops, raw


def summarize(prefix, ops, raw):
    for where in ("bob", "kernel"):
        items = {k: n for k, n in ops.items() if k[0] == where}
        out("%s %s raw inotify events" % (prefix, where), raw[where])
        out("%s %s ops (no MODIFY)" % (prefix, where), sum(n for k, n in items.items() if k[1] != "modify"))
        out("%s %s ops (with MODIFY)" % (prefix, where), sum(items.values()))
        with open(os.path.join(R, "%s-%s-ops.txt" % (prefix, where)), "w") as f:
            for (w, kind, p), n in sorted(items.items(), key=lambda kv: kv[0][2]):
                f.write("%4d  %-14s %s\n" % (n, kind, p))


try:
    procs.append(subprocess.Popen([os.path.join(H, "bin/aos-daemon"), os.path.join(R, "kernel_daemon.json")], cwd=R,
                                  env=dict(env, AOS_STACK=KST), stdout=subprocess.DEVNULL, stderr=err,
                                  start_new_session=True))
    agent = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", BOB, "--ws",
                              os.path.join(R, "ws"), "--aos-llm", os.path.join(H, "bin/aos-llm"), "--kernel", KST,
                              "--endpoint", "turn"], env=env, stderr=open(os.path.join(R, "agentd.err"), "w"))
    procs.append(agent)
    end = time.monotonic() + 20
    while not os.path.exists(os.path.join(BOB, "sock")) or not os.path.exists(os.path.join(KST, "state.json")):
        if time.monotonic() > end:
            raise SystemExit("agent or kernel did not come up; see %s/*.err" % R)
        time.sleep(0.1)
    time.sleep(0.5)
    answer, dt = tool("ask", "NOTOOL first question")
    out("ask without tool: answer", answer.strip())
    out("ask without tool: seconds", round(dt, 3))
    answer, dt = tool("ask", "RUNTOOL please")
    out("ask with tool call: answer", answer.strip())
    out("ask with tool call: seconds", round(dt, 3))

    def watched(name, fn, settle=1.0):
        """Run fn() under inowatch (bob + kernel dirs); return fn's result; print op counts and bob's raw events."""
        stop = os.path.join(R, name + ".stop")
        log = os.path.join(R, name + ".tsv")
        w = watch(300, stop, log)
        time.sleep(1)
        res = fn()
        time.sleep(settle)
        open(stop, "w").close()
        w.wait(30)
        summarize(name, *count(log))
        out("%s bob events" % name, [" ".join((x[2], os.path.relpath(x[4], BOB))) for x in
                                     (line.rstrip("\n").split("\t") for line in open(log) if not line.startswith("#"))
                                     if x[4].startswith(BOB)])
        return res

    def state():
        return json.loads(tool("state.out")[0])

    # one turn: 2 model calls + 1 tool call; nothing saved by default
    answer, dt = watched("turn", lambda: tool("ask", "RUNTOOL again"))
    out("turn: seconds", round(dt, 3))
    out("turn: save file exists", os.path.exists(os.path.join(BOB, "saved.jsonl")))

    # one save
    out("save: output", watched("save", lambda: tool("ctl", "save")[0].strip()))
    out("save: file bytes", os.path.getsize(os.path.join(BOB, "saved.jsonl")))

    # autosave on: one new turn -> exactly one write, then idle with nothing new
    tool("ctl", "autosave", "5")
    s0 = state()
    watched("autosave", lambda: (tool("ask", "NOTOOL for autosave"), time.sleep(7)))
    s1 = state()
    out("autosave: saves during 1 turn + 7 s", s1["autosaves"] - s0["autosaves"])
    out("autosave: dirty after", s1["dirty"])

    # idle with autosave on and nothing new: CPU, threads, spawned processes, file operations
    time.sleep(1)
    st0 = state()
    stop = os.path.join(R, "idle.stop")
    w = watch(a.idle_s + 30, stop, os.path.join(R, "idle.tsv"))
    time.sleep(1)
    c0, th0 = cpu_ticks(agent.pid)
    n0 = run_ns(agent.pid)
    f0, t0 = forks_total(), time.monotonic()
    time.sleep(a.idle_s)
    c1, th1 = cpu_ticks(agent.pid)
    n1 = run_ns(agent.pid)
    f1, t1 = forks_total(), time.monotonic()
    open(stop, "w").close()
    w.wait(30)
    st1 = state()
    hz = os.sysconf("SC_CLK_TCK")
    out("idle autosave setting", st1["autosave"])
    out("idle seconds", round(t1 - t0, 2))
    out("idle agent CPU seconds", (c1 - c0) / hz)
    out("idle agent CPU ns (schedstat)", n1 - n0)
    out("idle agent threads before/after", [th0, th1])
    out("idle processes spawned by agent", st1["spawned"] - st0["spawned"])
    out("idle saves", st1["saves"] - st0["saves"])
    out("idle forks on whole machine", f1 - f0)
    summarize("idle", *count(os.path.join(R, "idle.tsv")))
    tool("ctl", "autosave", "off")

    # say.in: write one line -> the turn starts (polled on the socket every ~1 ms)
    def raw_state():
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
            c.connect(os.path.join(BOB, "sock"))
            c.sendall(b'{"op": "ctl", "cmd": "state"}\n')
            return json.loads(c.makefile("rb").readline())

    def via_fifo(i):
        while raw_state()["stage"] != "idle":
            time.sleep(0.01)
        nid = raw_state()["next_id"]
        t = time.monotonic()
        fd = os.open(os.path.join(BOB, "say.in"), os.O_WRONLY)
        os.write(fd, b"NOTOOL via say.in %d\n" % i)
        os.close(fd)
        while raw_state()["current"] != nid:
            time.sleep(0.001)
        return time.monotonic() - t

    out("say.in one delivery -> turn start ms", round(watched("sayin", lambda: via_fifo(-1), settle=3) * 1000, 2))
    rtt = [via_fifo(i) for i in range(a.n)]
    out("say.in -> turn start median ms (n=%d)" % a.n, round(statistics.median(rtt) * 1000, 2))
    out("say.in -> turn start min/max ms", [round(min(rtt) * 1000, 2), round(max(rtt) * 1000, 2)])
    while raw_state()["stage"] != "idle":
        time.sleep(0.05)

    # latency
    rtt = [tool("ask", "NOTOOL latency %d" % i)[1] for i in range(a.n)]
    out("ask via aos-llm median s (n=%d)" % a.n, round(statistics.median(rtt), 4))
    out("ask via aos-llm min/max s", [round(min(rtt), 4), round(max(rtt), 4)])
    body = json.dumps({"endpoint": "turn", "request": {"messages": [{"role": "user", "content": "NOTOOL direct"}]}})
    rtt = []
    for i in range(a.n):                              # baseline: aos-llm ask alone, no agent
        t = time.monotonic()
        subprocess.run([os.path.join(H, "bin/aos-llm"), "ask"], input=body, capture_output=True, text=True,
                       env=dict(env, AOS_LLM_KERNEL=KST), timeout=60, check=True)
        rtt.append(time.monotonic() - t)
    out("aos-llm ask alone median s (n=%d)" % a.n, round(statistics.median(rtt), 4))
    rtt = [tool("state.out")[1] for i in range(50)]
    out("state.out tool median s (n=50)", round(statistics.median(rtt), 4))
    rtt = []
    for i in range(50):
        t = time.monotonic()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
            c.connect(os.path.join(BOB, "sock"))
            c.sendall(b'{"op": "ctl", "cmd": "state"}\n')
            c.makefile("rb").read()
        rtt.append(time.monotonic() - t)
    out("state raw socket median ms (n=50)", round(statistics.median(rtt) * 1000, 3))
    out("stop", tool("ctl", "stop")[0].strip())
    out("agent exit code", agent.wait(10))
    out("sock left behind", os.path.exists(os.path.join(BOB, "sock")))
    out("bob after stop", sorted(os.listdir(BOB)))
finally:
    for p in procs:
        if p.poll() is None:
            p.send_signal(signal.SIGTERM)
    for p in procs:
        try:
            p.wait(30)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait(5)
    err.close()
with open(os.path.join(R, "results.json"), "w") as f:
    json.dump(results, f, indent=1, ensure_ascii=False)
print("done; logs in", R)
