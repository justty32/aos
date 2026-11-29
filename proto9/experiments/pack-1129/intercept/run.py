#!/usr/bin/env python3
"""run.py: end-to-end demo and test of "same path, small launcher" (interception on the execution path -> scheduling).

Builds the launcher (gate.c) into layers/gate, starts the scheduler (sched.py) on the host in a pk1129i- temp folder,
builds a pack (--base / + layers/gate, the scheduler folder at /live/sched, the host's /usr/bin at /real/usr-bin, this
folder at /demo), starts a private aos-daemon, and runs procs from that pack. Prints PASS/FAIL lines; writes
results/run.json. Leftover check (only what this script makes: pk1129i- temp folders, processes and mounts whose
command line / mount line has pk1129i-, the private daemon's cgroup) before and after.

  python3 run.py [--n-lat 200]
"""

import argparse
import glob
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
EXP = os.path.dirname(HERE)
PACK = os.path.join(EXP, "pack")
GATE_LAYER = os.path.join(HERE, "layers", "gate")
GATE_BIN = os.path.join(GATE_LAYER, "usr", "local", "libexec", "aos-gate", "gate")
MARK = "pk1129i-"

loader = importlib.machinery.SourceFileLoader("packtool", PACK)
spec = importlib.util.spec_from_loader("packtool", loader)
pk = importlib.util.module_from_spec(spec)
loader.exec_module(pk)

results = []


def check(name, ok, detail=""):
    results.append({"name": name, "ok": bool(ok), "detail": detail})
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, (": " + detail) if detail else ""), flush=True)
    return ok


def info(msg):
    print("     " + msg, flush=True)


# ------------------------------------------------------------------ leftovers (only ours)

def snapshot():
    me = {os.getpid(), os.getppid()}
    r = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", MARK], capture_output=True, text=True)
    procs = []
    for p in r.stdout.split():
        p = int(p)
        if p in me:
            continue
        try:
            cmd = open("/proc/%d/cmdline" % p, "rb").read().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            continue
        if "pgrep" not in cmd:
            procs.append("%d %s" % (p, cmd.strip()))
    mounts = [l.strip() for l in open("/proc/self/mountinfo") if MARK in l]
    tmps = sorted(glob.glob(os.path.join(tempfile.gettempdir(), MARK + "*")))
    return {"procs": procs, "mounts": mounts, "tmps": tmps}


# ------------------------------------------------------------------ scheduler on the host

class Sched:
    def __init__(self, d):
        self.d = d
        self.p = None

    def start(self, *extra):
        sock = os.path.join(self.d, "sock")
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, "sched.py"), self.d] + list(extra),
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        t = time.monotonic() + 5
        while time.monotonic() < t:
            st = self.status()
            if os.path.exists(sock) and st.get("pid") == str(self.p.pid) and st.get("state") == "running":
                return self
            time.sleep(0.01)
        raise RuntimeError("sched.py did not come up")

    def status(self):
        try:
            return dict(l.split(" ", 1) if " " in l else (l, "") for l in open(os.path.join(self.d, "status")).read().splitlines())
        except OSError:
            return {}

    def log(self):
        try:
            return [l.split() for l in open(os.path.join(self.d, "log")).read().splitlines()]
        except OSError:
            return []

    def stop(self, sig=signal.SIGTERM):
        if self.p is None:
            return
        if self.p.poll() is None:
            self.p.send_signal(signal.SIGCONT)
            self.p.send_signal(sig)
            try:
                self.p.wait(5)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait(5)
        self.p = None


# ------------------------------------------------------------------ helpers

def run(d, pj, argv, name, tmp, on_alive=None, timeout=60):
    r = pk.run_in(d, pj, argv, name, tmp=tmp, timeout=timeout, on_alive=on_alive)
    return r


def inproc(d, pj, tmp, name, args, env=(), on_alive=None):
    argv = ["/usr/bin/env"] + list(env) + ["python3", "/demo/inproc.py"] + args
    r = run(d, pj, argv, name, tmp, on_alive=on_alive)
    try:
        r["json"] = json.loads(r["out"])
    except ValueError:
        r["json"] = None
    return r


def stamps(job):
    s = re.search(r"^start \S+ ([\d.]+)$", job["out"], re.M)
    e = re.search(r"^end \S+ ([\d.]+)$", job["out"], re.M)
    return (float(s.group(1)) if s else None, float(e.group(1)) if e else None)


def max_overlap(spans):
    ev = []
    for s, e in spans:
        ev += [(s, 1), (e, -1)]
    ev.sort(key=lambda x: (x[0], x[1]))  # an end at the same instant counts before a start
    cur = top = 0
    for _, k in ev:
        cur += k
        top = max(top, cur)
    return top


def waited(job):
    m = re.search(r"go after ([\d.]+) s", job["err"])
    return float(m.group(1)) if m else None


def poll_status(sched, until, limit=10.0, every=0.01):
    """host side: read sched status until until(st) or limit; returns (samples, last)."""
    samples = []
    t0 = time.monotonic()
    st = {}
    while time.monotonic() - t0 < limit:
        st = sched.status()
        samples.append((round(time.monotonic() - t0, 3), st.get("running"), st.get("queue")))
        if until(st):
            break
        time.sleep(every)
    return samples, st


# ------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-lat", type=int, default=200)
    a = ap.parse_args()
    before = snapshot()
    print("leftovers before: procs %d, mounts %d, tmps %d" % (len(before["procs"]), len(before["mounts"]), len(before["tmps"])))
    out = {"before": before}
    tmp = tempfile.mkdtemp(prefix=MARK)
    sd = os.path.join(tmp, "sched")
    os.mkdir(sd)
    sched = Sched(sd)
    d = None
    cg = None
    try:
        r = subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-o", GATE_BIN, os.path.join(HERE, "gate.c")],
                           capture_output=True, text=True)
        check("gate.c compiles", r.returncode == 0 and not r.stderr.strip(), r.stderr.strip())
        sched.start("--max", "2", "--deny", "nope")
        pdir = os.path.join(tmp, "p")
        r = subprocess.run([PACK, "build", "-o", pdir, "--base", "/", GATE_LAYER, "--at", "/live/sched=" + sd,
                            "--at", "/real/usr-bin=/usr/bin", "--at", "/demo=" + HERE], capture_output=True, text=True)
        out["build"] = r.stdout + r.stderr
        check("pack build: /usr/bin/git from the gate layer wins over the host's",
              r.returncode == 0 and "/usr/bin/git: gate wins over host" in r.stdout, r.stdout.splitlines()[0] if r.stdout else r.stderr)
        pj = pk.load_pack(pdir)
        os.mkdir(os.path.join(tmp, "daemon"))
        d = pk.Daemon(tmp=os.path.join(tmp, "daemon"))
        cg = d.cgroup_dir()

        # ---- wiring
        n0 = len(sched.log())
        r = run(d, pj, ["/bin/sh", "-c", "readlink /usr/bin/git; command -v git; git --version; /real/usr-bin/git --version; "
                        "cat /.aos/pack/winners"], "wiring", tmp)
        lines = r["out"].splitlines()
        ev = [x[1] + ":" + x[2] for x in sched.log()[n0:]]
        check("wiring: /usr/bin/git is the launcher, real git at /real/usr-bin/git, the call went through the scheduler",
              r["code"] == 0 and lines[:2] == ["../local/libexec/aos-gate/gate", "/usr/bin/git"]
              and lines[2] == lines[3] and lines[2].startswith("git version") and ev == ["arrive:git", "go:git", "done:git"],
              "%s; log %s" % (" | ".join(lines), " ".join(ev)))
        out["wiring"] = r["out"]

        # ---- deny
        r = run(d, pj, ["/bin/sh", "-c", "nope; echo exit=$?"], "deny", tmp)
        check("deny: scheduler answers deny -> launcher exits 77, real program not run",
              "exit=77" in r["out"] and "denied by the scheduler: nope is not allowed" in r["err"], r["err"].strip())

        # ---- (a) queueing
        n0 = len(sched.log())
        host = {}

        def watch(_d, _n):
            s, _ = poll_status(sched, lambda st: st.get("served") and int(st["served"]) >= base_served + 6
                               and st.get("running") == "0", limit=8)
            host["samples"] = s

        base_served = int(sched.status().get("served", 0))
        r = inproc(d, pj, tmp, "queue", ["burst", "6", "work"], env=["WORK_SLEEP=0.3"], on_alive=watch)
        j = r["json"] or {"jobs": [], "samples": [], "wall": 0}
        spans = [stamps(x) for x in j["jobs"]]
        ok_all = len(j["jobs"]) == 6 and all(x["code"] == 0 for x in j["jobs"]) and all(s and e for s, e in spans)
        top = max_overlap(spans) if ok_all else None
        lg = sched.log()[n0:]
        arrive = [x[3] for x in lg if x[1] == "arrive"]
        go = [x[3] for x in lg if x[1] == "go"]
        ws = sorted(w for w in (waited(x) for x in j["jobs"]) if w is not None)
        hq = max((int(q) for _, _, q in host.get("samples", []) if q and q.isdigit()), default=-1)
        hr = max((int(rn) for _, rn, _ in host.get("samples", []) if rn and rn.isdigit()), default=-1)
        iq = max((int(s["queue"]) for s in j["samples"] if s.get("queue") and s["queue"].isdigit()), default=-1)
        check("(a) 6 jobs all ran (exit 0, start and end lines)", ok_all)
        check("(a) never more than 2 at once (from the jobs' own start/end times)", top == 2, "max overlap %s" % top)
        check("(a) total time about 3 rounds of 0.3 s", 0.85 <= j["wall"] <= 1.3, "%.3f s" % j["wall"])
        check("(a) FIFO: go order = arrival order", arrive == go and len(go) == 6, "arrive %s go %s" % (arrive, go))
        check("(a) status shows the queue (host side max queue 4, max running 2; inside the proc max queue >= 3)",
              hq == 4 and hr == 2 and iq >= 3, "host max queue %d running %d; in-proc max queue %d" % (hq, hr, iq))
        check("(a) waiting time is the cost when the queue is the bottleneck: about 0, 0, 0.3, 0.3, 0.6, 0.6 s",
              len(ws) == 6 and all(abs(w - e) < 0.08 for w, e in zip(ws, [0, 0, 0.3, 0.3, 0.6, 0.6])),
              " ".join("%.3f" % w for w in ws))
        out["queue"] = {"wall": j["wall"], "max_overlap": top, "waits": ws, "arrive": arrive, "go": go,
                        "in_proc_samples": j["samples"], "host_samples": host.get("samples"),
                        "jobs": j["jobs"], "status_after": j.get("status_after")}
        for s in j["samples"][:4]:
            info("in-proc status at %.1f s: running %s queue %s served %s" % (s["t"], s["running"], s["queue"], s["served"]))

        # ---- long wait is not a hang (heartbeats)
        r = inproc(d, pj, tmp, "longwait", ["burst", "6", "work"], env=["WORK_SLEEP=0.7", "AOS_GATE_TIMEOUT=1"])
        j = r["json"] or {"jobs": []}
        ws = sorted(w for w in (waited(x) for x in j["jobs"]) if w is not None)
        check("waiting longer than AOS_GATE_TIMEOUT is fine while the scheduler sends 'wait' every 0.5 s",
              len(j["jobs"]) == 6 and all(x["code"] == 0 for x in j["jobs"]) and ws and ws[-1] > 1.0,
              "timeout 1 s, longest wait %.3f s" % (ws[-1] if ws else -1))

        # ---- latency
        r = inproc(d, pj, tmp, "lat", ["lat", str(a.n_lat)])
        lat = r["json"] or {}
        ok = lat and "error" not in lat
        check("latency measured (N=%d each, interleaved, inside the pack proc, idle scheduler)" % a.n_lat, ok,
              lat.get("error", "") if lat else r["err"][-300:])
        out["latency"] = lat
        if ok:
            for k, v in lat.items():
                if isinstance(v, dict) and "median_ms" in v:
                    info("%-42s median %.3f ms  p90 %.3f ms  min %.3f ms" % (k, v["median_ms"], v["p90_ms"], v["min_ms"]))
            dn, gn = lat["noop direct (/usr/bin/true)"], lat["noop via gate (C)"]
            pn = lat["noop via gate.py (Python)"]
            dg, gg = lat["git --version direct (/real/usr-bin/git)"], lat["git --version via gate (/usr/bin/git)"]
            info("added by the C launcher: median %+.3f ms (noop), %+.3f ms (git); Python launcher %+.3f ms (noop)"
                 % (gn["median_ms"] - dn["median_ms"], gg["median_ms"] - dg["median_ms"], pn["median_ms"] - dn["median_ms"]))

        # ---- (b1) scheduler killed while jobs wait
        n0 = len(sched.log())
        kill = {}

        def killer(_d, _n):
            s, st = poll_status(sched, lambda st: st.get("running") == "2" and st.get("queue") == "4", limit=8)
            kill["t"] = time.time()
            kill["status"] = st
            sched.p.send_signal(signal.SIGKILL)
            sched.p.wait(5)

        r = inproc(d, pj, tmp, "killed", ["burst", "6", "work"], env=["WORK_SLEEP=1.0"], on_alive=killer)
        sched.p = None
        j = r["json"] or {"jobs": []}
        ran = [x for x in j["jobs"] if x["code"] == 0 and stamps(x)[1]]
        refused = [x for x in j["jobs"] if x["code"] == 75 and "connection closed while waiting in line" in x["err"]
                   and "start" not in x["out"]]
        check("(b1) scheduler SIGKILLed with 2 running, 4 waiting: the 2 running finish, the 4 waiting refuse (exit 75, "
              "real program not run)", len(ran) == 2 and len(refused) == 4 and kill.get("status", {}).get("queue") == "4",
              "ran %d, refused %d" % (len(ran), len(refused)))
        if refused:
            info("waiting job's message: " + refused[0]["err"].strip().splitlines()[-1])
        out["killed"] = {"jobs": j["jobs"], "kill_time": kill.get("t"), "status_at_kill": kill.get("status")}

        # ---- (b1) scheduler dead: stale socket (killed) and no socket (stopped)
        r = inproc(d, pj, tmp, "stale", ["one", "work", "x"])
        o = r["json"] or {}
        check("(b1) scheduler dead, socket file left behind -> refused at once: 'scheduler not reachable ... Connection "
              "refused', exit 75, real program not run", o.get("code") == 75 and "scheduler not reachable" in o.get("err", "")
              and "Connection refused" in o.get("err", "") and "start" not in o.get("out", "x"),
              "%.1f ms: %s" % (o.get("seconds", 0) * 1000, o.get("err", "").strip()))
        sched.start("--max", "2")
        r = inproc(d, pj, tmp, "restart", ["one", "work", "x"])
        o = r["json"] or {}
        check("scheduler started again in the same folder: the same pack works again (no rebuild)",
              o.get("code") == 0 and "end x" in o.get("out", ""))
        sched.stop()
        r = inproc(d, pj, tmp, "stopped", ["one", "work", "x"])
        o = r["json"] or {}
        check("(b1) scheduler stopped (socket removed) -> refused: 'No such file or directory', exit 75",
              o.get("code") == 75 and "scheduler not reachable" in o.get("err", "") and "No such file" in o.get("err", ""),
              o.get("err", "").strip())
        out["dead"] = o

        # ---- (b2) scheduler alive, not answering
        sched.start("--hang")
        r = inproc(d, pj, tmp, "hang", ["one", "work", "x"])
        o = r["json"] or {}
        check("(b2) scheduler hangs -> refused after the default 2 s: 'did not answer in 2.0 s', exit 75",
              o.get("code") == 75 and "did not answer in 2.0 s" in o.get("err", "") and 1.95 <= o.get("seconds", 0) <= 2.5
              and "start" not in o.get("out", "x"), "%.3f s: %s" % (o.get("seconds", 0), o.get("err", "").strip()))
        out["hang"] = o
        r = inproc(d, pj, tmp, "hang05", ["one", "work", "x"], env=["AOS_GATE_TIMEOUT=0.5"])
        o = r["json"] or {}
        check("(b2) AOS_GATE_TIMEOUT=0.5 -> refused after 0.5 s", o.get("code") == 75 and 0.48 <= o.get("seconds", 0) <= 0.9,
              "%.3f s" % o.get("seconds", 0))
        r = inproc(d, pj, tmp, "hangpy", ["one", "noop-py"], env=["AOS_GATE_TIMEOUT=0.5"])
        o = r["json"] or {}
        check("(b2) Python launcher behaves the same", o.get("code") == 75 and "did not answer in 0.5 s" in o.get("err", ""),
              "%.3f s" % o.get("seconds", 0))
        sched.stop()
        sched.start("--max", "2")
        sched.p.send_signal(signal.SIGSTOP)
        r = inproc(d, pj, tmp, "stopped-sig", ["one", "work", "x"], env=["AOS_GATE_TIMEOUT=1"])
        o = r["json"] or {}
        sched.p.send_signal(signal.SIGCONT)
        time.sleep(0.2)
        st = sched.status()
        check("(b2) scheduler frozen with SIGSTOP -> refused after 1 s; after SIGCONT it sees the closed connection "
              "and frees it", o.get("code") == 75 and 0.98 <= o.get("seconds", 0) <= 1.5 and st.get("running") == "0"
              and st.get("queue") == "0", "%.3f s; status after SIGCONT running %s queue %s" % (o.get("seconds", 0),
                                                                                              st.get("running"), st.get("queue")))
        r = inproc(d, pj, tmp, "after-cont", ["one", "work", "x"])
        o = r["json"] or {}
        check("after SIGCONT the next job runs", o.get("code") == 0)
        sched.stop()
    except Exception as e:  # noqa: BLE001
        check("no exception", False, "%s: %s" % (type(e).__name__, e))
        raise
    finally:
        if d is not None:
            d.stop()
        sched.stop()
        shutil.rmtree(tmp, ignore_errors=True)
    time.sleep(0.3)
    after = snapshot()
    out["after"] = after
    new = {k: [x for x in after[k] if x not in before[k]] for k in after}
    cg_left = bool(cg and os.path.exists(cg))
    check("leftovers: no new pk1129i- processes, mounts, temp folders; the private daemon's cgroup is gone",
          not any(new.values()) and not cg_left,
          "after: procs %d, mounts %d, tmps %d, cgroup %s" % (len(after["procs"]), len(after["mounts"]), len(after["tmps"]),
                                                              "left" if cg_left else "gone"))
    out["results"] = results
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", "run.json"), "w") as f:
        json.dump(out, f, indent=1)
    bad = [x for x in results if not x["ok"]]
    print("%d passed, %d failed" % (len(results) - len(bad), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
