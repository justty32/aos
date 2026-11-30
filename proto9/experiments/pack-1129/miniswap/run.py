#!/usr/bin/env python3
"""miniswap/run.py: take two things mini-sandbox has today and swap them into packs, end to end.

Part 1, aos/base as a pack: the same probe runs under `mini.py --kernels aos/base` and under a pack built with
`--base /`, --cpu/--mem/--pids, a writable /work (HOME, cwd), mini's llm kernel (the fake brain, same config as
aos/llm/fake) started on the machine and bound into the pack at its own path, AOS_ENV pointing there; the two
answers side by side.
Part 2, the llm kernel as a live folder: mini's llm_kernel.py (unchanged) runs on the machine around a `sleep`, its
folder gets .aos/interfaces/aos/description and .aos/interfaces/aos/layer, `pack build --at /llm=<folder>`; from inside the pack one
good request (200), a model not allowed (403), then until the budget is used up (429); the budget file read after each;
the kernel's state folder (budget, ledger) checked not to be there. The same under mini.
Numbers: startup and request round trip, pack vs mini (median), memory and processes.

Everything temporary is under /tmp/pk1129m-*; llm kernels run in systemd scopes pk1129m-llm-*.scope; mini runs with
--name pk1129m (scope mini-pk1129m-*.scope). A leftover check runs before and after. Output: PASS/FAIL lines, the
table, results/run.json and results/run.txt.

  python3 run.py [--quick] [--keep]     --quick: N=5 instead of 20; --keep: leave the temp folder
"""

import glob
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
EXP = os.path.dirname(HERE)
REPO = os.path.normpath(os.path.join(EXP, "..", "..", ".."))
MINI_DIR = os.path.join(REPO, "proto9", "mini-sandbox")
MINI = os.path.join(MINI_DIR, "mini.py")
LLMK = os.path.join(MINI_DIR, "llm_kernel.py")
KERNELS = os.path.join(REPO, "proto8", "kernels")
PACK = os.path.join(EXP, "pack")
TOOLS = os.path.join(HERE, "layers", "mstools")
LIB_IN = "/usr/local/lib/miniswap"  # where the tools layer puts its programs (in the pack)
LIB_HOST = TOOLS + LIB_IN  # the same programs on the machine (mini lets the agent see the repo)
MARK = "pk1129m"
UID = os.getuid()
CG_ROOT = "/sys/fs/cgroup"
USER_CG = "/sys/fs/cgroup/user.slice/user-%d.slice/user@%d.service" % (UID, UID)
RESULTS = os.path.join(HERE, "results")


def load_pack():
    loader = importlib.machinery.SourceFileLoader("packtool", PACK)
    spec = importlib.util.spec_from_loader("packtool", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


pk = load_pack()

OUT = io.StringIO()
CHECKS = []


def say(s=""):
    print(s, flush=True)
    OUT.write(s + "\n")


def check(name, ok, detail=""):
    CHECKS.append({"name": name, "ok": bool(ok), "detail": detail})
    say("%s %s%s" % ("PASS" if ok else "FAIL", name, (": " + detail) if detail else ""))


def sh(argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True, **kw)


def med(xs):
    return round(statistics.median(xs), 3) if xs else None


# ------------------------------------------------------------------ leftovers

def ancestors():
    out, p = set(), os.getpid()
    while p > 1:
        out.add(p)
        try:
            p = int(re.search(r"^PPid:\s+(\d+)", open("/proc/%d/status" % p).read(), re.M).group(1))
        except (OSError, AttributeError):
            break
    return out


def snapshot():
    me = ancestors()
    r = sh(["pgrep", "-u", str(UID), "-f", MARK])
    procs = []
    for p in r.stdout.split():
        p = int(p)
        if p in me:
            continue
        try:
            cmd = open("/proc/%d/cmdline" % p, "rb").read().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            continue
        if "pgrep" in cmd:
            continue
        procs.append(p)
    return {
        "procs": sorted(procs),
        "mounts": [l.strip() for l in open("/proc/self/mountinfo") if MARK in l],
        "scopes": sorted(glob.glob(os.path.join(USER_CG, "*", MARK + "-*.scope")) +
                         glob.glob(os.path.join(USER_CG, "*", "mini-" + MARK + "-*.scope"))),
        "tmps": sorted(glob.glob("/tmp/" + MARK + "*")),
        # informational only: other people's daemons and minis show up here too
        "info_daemon_scopes": sorted(glob.glob(os.path.join(USER_CG, "*", "aos-daemon-*.scope"))),
        "info_mini_runs": sorted(glob.glob("/tmp/aos-mini-*")),
    }


def leftover_diff(before, after):
    return {k: [x for x in after[k] if x not in before[k]] for k in before if
            [x for x in after[k] if x not in before[k]]}


# ------------------------------------------------------------------ cgroups, memory

def scope_of(pid):
    try:
        line = next(l for l in open("/proc/%d/cgroup" % pid) if l.startswith("0::"))
    except (OSError, StopIteration):
        return None
    parts = line[3:].strip().split("/")
    for i, p in enumerate(parts):
        if p.endswith(".scope"):
            return CG_ROOT + "/".join(parts[:i + 1])
    return None


def procs_under(cg):
    pids = []
    for dp, _, fns in os.walk(cg):
        if "cgroup.procs" in fns:
            try:
                pids += [int(x) for x in open(os.path.join(dp, "cgroup.procs")).read().split()]
            except OSError:
                pass
    return pids


def rss_kb(pid):
    try:
        return int(re.search(r"VmRSS:\s+(\d+)", open("/proc/%d/status" % pid).read()).group(1))
    except (OSError, AttributeError):
        return 0


def comm(pid):
    try:
        cmd = open("/proc/%d/cmdline" % pid, "rb").read().split(b"\0")
        c = [x.decode(errors="replace") for x in cmd if x]
    except OSError:
        return "?"
    if not c:
        return "?"
    name = os.path.basename(c[0])
    if name.startswith("python") and len(c) > 1:
        arg = next((x for x in c[1:] if x not in ("-I",)), "")
        if arg == "-c":
            return name + " -c (leaf.py)"
        return name + " " + os.path.basename(arg)
    return name + (" " + c[1] if len(c) > 1 and len(c[1]) < 20 else "")


def cg_usage(scopes):
    rows, total_rss, mem = [], 0, 0
    for s in scopes:
        try:
            mem += int(open(os.path.join(s, "memory.current")).read())
        except (OSError, ValueError):
            pass
        for p in procs_under(s):
            kb = rss_kb(p)
            total_rss += kb
            rows.append({"pid": p, "what": comm(p), "rss_kb": kb, "scope": os.path.basename(s)})
    return {"procs": rows, "n": len(rows), "rss_mb": round(total_rss / 1024, 1), "memory_current_mb": round(mem / 2**20, 1)}


# ------------------------------------------------------------------ mini's llm kernel on the machine

class LLM:
    """mini's llm_kernel.py, unchanged, started on the machine around a long sleep (it only runs as a wrapper around a
    next layer; it needs $AOS_ENV: a fresh run folder with an empty 0-root/.aos/kernels, as mini.py would make). It
    runs in its own systemd scope (Delegate=yes): llm_kernel moves every process of the cgroup it finds itself in into
    a k-llm child, so it must not start in ours."""

    def __init__(self, tmp, tag, cfg):
        self.tag, self.cfg = tag, cfg
        self.run = os.path.join(tmp, "llm-" + tag)
        self.root = os.path.join(self.run, "0-root")
        os.makedirs(os.path.join(self.root, ".aos"))
        open(os.path.join(self.root, ".aos", "kernels"), "w").close()
        self.unit = "%s-llm-%s-%d.scope" % (MARK, tag, os.getpid())
        self.p = None
        self.dir = None
        self.added = []

    def start(self):
        self.err = os.path.join(self.run, "kernel.err")
        argv = ["systemd-run", "--user", "--scope", "--quiet", "--collect", "--unit", self.unit, "-p", "Delegate=yes",
                "--", sys.executable, "-I", LLMK, "--name", "%s-llm-%s" % (MARK, self.tag), "--json",
                json.dumps(self.cfg), "--", "sleep", "86400"]
        t0 = time.monotonic()
        with open(self.err, "w") as e:
            self.p = subprocess.Popen(argv, env=dict(os.environ, AOS_ENV=self.root), stdin=subprocess.DEVNULL,
                                      stdout=e, stderr=e, cwd=self.run, start_new_session=True)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            socks = glob.glob(os.path.join(self.run, "1-llm-*", "sock"))
            if socks and os.path.exists(os.path.join(os.path.dirname(socks[0]), ".aos", "interfaces", "aos", "llm",
                                                     "relay")):
                self.dir = os.path.dirname(socks[0])
                break
            if self.p.poll() is not None:
                raise RuntimeError("llm kernel %s exited: %s" % (self.tag, open(self.err).read()))
            time.sleep(0.002)
        else:
            raise RuntimeError("llm kernel %s: no socket in 15 s" % self.tag)
        self.start_ms = (time.monotonic() - t0) * 1000
        self.state = self.dir + ".state"
        self.sock = os.path.join(self.dir, "sock")
        self.status = os.path.join(self.dir, "status")
        # what the pack's layer interface asks for, added to the kernel's own folder (it is ours to write on the machine)
        for rel, text in ((".aos/interfaces/aos/description", "mini llm kernel %s (llm_kernel.py, upstream %s): HTTP/1.1 on ./sock, "
                           "budget in ./status\n" % (self.tag, self.cfg.get("upstream"))),
                          (".aos/interfaces/aos/layer", "")):
            p = os.path.join(self.dir, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write(text)
            self.added.append(rel)
        return self

    def aos_files(self):
        top = os.path.join(self.dir, ".aos")
        return sorted(os.path.relpath(os.path.join(dp, f), self.dir) for dp, _, fns in os.walk(top) for f in fns)

    def ledger(self):
        try:
            return [json.loads(l) for l in open(os.path.join(self.state, "ledger.jsonl"))]
        except OSError:
            return []

    def stop(self):
        if self.p is None:
            return None
        if self.p.poll() is None:
            self.p.send_signal(signal.SIGTERM)  # stage1 hands it to the inner sleep, prints its summary, removes sock
            try:
                self.p.wait(10)
            except subprocess.TimeoutExpired:
                sh(["systemctl", "--user", "kill", "--signal=KILL", self.unit])
                self.p.wait(5)
        self.p = None
        for _ in range(100):
            if sh(["systemctl", "--user", "is-active", self.unit]).stdout.strip() not in ("active", "deactivating"):
                break
            time.sleep(0.05)
        try:
            return open(self.err).read().strip().splitlines()[-1]
        except (OSError, IndexError):
            return None


# ------------------------------------------------------------------ mini and pack runs

def mini_env(tmp):
    env = {k: v for k, v in os.environ.items() if k not in ("AOS_HOME", "AOS_ENV", "MINI_UNIT")}
    env["MINI_KERNELS_PATH"] = os.path.join(tmp, "kernels")
    return env


def run_mini(tmp, kernels, argv, cwd, timeout=60):
    line = [sys.executable, MINI, "--name", MARK, "--cwd", cwd, "--kernels", kernels, "--"] + argv
    t0 = time.monotonic()
    r = subprocess.run(line, capture_output=True, text=True, env=mini_env(tmp), timeout=timeout)
    return {"code": r.returncode, "out": r.stdout, "err": r.stderr, "ms": (time.monotonic() - t0) * 1000}


def pack_build(out, args):
    line = [sys.executable, PACK, "build", "-o", out] + args
    r = sh(line)
    if r.returncode:
        raise RuntimeError("pack build failed: " + r.stderr)
    return r.stdout


RUN_N = [0]


def run_pack(d, tmp, out, argv, cwd="/", on_alive=None):
    RUN_N[0] += 1
    runs = os.path.join(tmp, "runs")
    os.makedirs(runs, exist_ok=True)
    pj = pk.load_pack(out)
    r = pk.run_in(d, pj, argv, "ms%d" % RUN_N[0], cwd=cwd, tmp=runs, timeout=60, on_alive=on_alive)
    return {"code": r["code"], "out": r["out"], "err": r["err"], "ms": r["seconds"] * 1000, "extra": r["extra"]}


def jlines(s):
    out = []
    for l in s.splitlines():
        l = l.strip()
        if l.startswith("{"):
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    return out


def short(v, n=70):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    s = s.replace("\n", " | ")
    return s if len(s) <= n else s[:n - 3] + "..."


# ------------------------------------------------------------------ main

T0 = time.monotonic()


def main(argv):
    quick = "--quick" in argv
    keep = "--keep" in argv
    n = 5 if quick else 20
    os.makedirs(RESULTS, exist_ok=True)
    say("miniswap: swap mini's aos/base and llm kernel into packs (%s, N=%d)" % (time.strftime("%Y-%m-%d %H:%M"), n))
    before = snapshot()
    say("leftovers before: procs %d, mounts %d, scopes %d, tmps %d (info: aos-daemon scopes %d, aos-mini runs %d)" % (
        len(before["procs"]), len(before["mounts"]), len(before["scopes"]), len(before["tmps"]),
        len(before["info_daemon_scopes"]), len(before["info_mini_runs"])))
    tmp = tempfile.mkdtemp(prefix=MARK + "-")
    tempfile.tempdir = tmp  # anything the pack module makes on its own lands in here too
    res = {"n": n, "tmp": tmp}
    llms, d = [], None
    try:
        d, res = body(tmp, n, res, llms)
    except Exception as e:  # report, then clean up
        import traceback
        check("run finished without an exception", False, "%s: %s" % (type(e).__name__, e))
        traceback.print_exc()
        OUT.write(traceback.format_exc())
    finally:
        for l in llms:
            line = l.stop()
            if line:
                res.setdefault("llm_summaries", []).append(line)
        if res.get("daemon") is not None:
            res["daemon"].cleanup()
            res.pop("daemon")
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)
    # a daemon's or mini's scope goes away a little after its process: wait (up to 5 s) for the new ones to go
    deadline = time.monotonic() + 5
    while True:
        after = snapshot()
        new = leftover_diff(before, after)
        if not (new.get("scopes") or new.get("info_daemon_scopes")) or time.monotonic() > deadline:
            break
        time.sleep(0.1)
    left = leftover_diff(before, after)
    mine = {k: v for k, v in left.items() if not k.startswith("info_")}
    say("leftovers after: procs %d, mounts %d, scopes %d, tmps %d (info: aos-daemon scopes %d, aos-mini runs %d)" % (
        len(after["procs"]), len(after["mounts"]), len(after["scopes"]), len(after["tmps"]),
        len(after["info_daemon_scopes"]), len(after["info_mini_runs"])))
    if keep:
        mine.pop("tmps", None)
    check("leftovers: nothing of ours left (pk1129m processes, mounts, scopes, temp folders)", not mine, json.dumps(mine))
    if left.get("info_daemon_scopes") or left.get("info_mini_runs"):
        say("info: new aos-daemon scopes or aos-mini run folders since the start (may be other people's): %s" %
            json.dumps({k: v for k, v in left.items() if k.startswith("info_")}))
    res["leftovers_before"], res["leftovers_after"], res["leftovers_new"] = before, after, left
    res["checks"] = CHECKS
    fails = [c for c in CHECKS if not c["ok"]]
    say("%d checks, %d failed (%.0f s)" % (len(CHECKS), len(fails), time.monotonic() - T0))
    with open(os.path.join(RESULTS, "run.json"), "w") as f:
        json.dump(res, f, indent=1, default=str, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(RESULTS, "run.txt"), "w") as f:
        f.write(OUT.getvalue())
    return 1 if fails else 0


def body(tmp, n, res, llms):
    # mini's kernel files, copied (nothing in the repo is edited); t/llm3 = aos/llm/fake with a budget of 3
    kd = os.path.join(tmp, "kernels")
    shutil.copytree(os.path.join(KERNELS, "aos", "base"), os.path.join(kd, "aos", "base"))
    os.makedirs(os.path.join(kd, "aos", "llm"))
    os.makedirs(os.path.join(kd, "aos", "mask"))
    os.makedirs(os.path.join(kd, "t"))
    shutil.copy(os.path.join(KERNELS, "aos", "llm", "fake.json"), os.path.join(kd, "aos", "llm"))
    shutil.copy(os.path.join(KERNELS, "aos", "mask", "run-user.json"), os.path.join(kd, "aos", "mask"))
    fake = json.load(open(os.path.join(KERNELS, "aos", "llm", "fake.json")))
    small = json.loads(json.dumps(fake))
    small["description"] = "aos/llm/fake with a budget of 3 (miniswap)"
    small["config"]["limit"] = 3
    json.dump(small, open(os.path.join(kd, "t", "llm3.json"), "w"))
    os.makedirs(os.path.join(kd, "t", "base-nollm"))
    json.dump({"description": "aos/base without its llm kernel (miniswap, for the startup numbers)",
               "chain": [{"use": "aos/base", "without": ["aos/llm/fake"]}]},
              open(os.path.join(kd, "t", "base-nollm", "_chain.json"), "w"))
    cg = json.load(open(os.path.join(KERNELS, "aos", "base", "cg.json")))["config"]
    res["aos_base"] = {"chain": json.load(open(os.path.join(KERNELS, "aos", "base", "_chain.json")))["chain"],
                       "cg": cg, "mask": json.load(open(os.path.join(KERNELS, "aos", "base", "mask.json")))["config"],
                       "llm": fake["config"]}
    marker = os.path.join(tmp, "host-marker")
    open(marker, "w").close()
    minicwd = os.path.join(tmp, "minicwd")
    work = os.path.join(tmp, "work")
    os.makedirs(minicwd)
    os.makedirs(work)
    probe_args = ["--repo", REPO, "--marker", marker, "--uid", str(UID), "--limits"]

    # ---------------------------------------------------------------- part 1
    say("")
    say("== part 1: aos/base as a pack")
    llm1 = LLM(tmp, "base", fake["config"]).start()
    llms.append(llm1)
    say("llm kernel for the pack (aos/llm/fake's config) on the machine: %s (socket up in %.0f ms)" % (
        llm1.dir, llm1.start_ms))
    p1 = os.path.join(tmp, "pack-base")
    build_args = ["--base", "/", TOOLS, "--at", "%s=%s" % (llm1.dir, llm1.dir), "--rw", "/work=" + work,
                  "--cpu", cg["cpu"], "--mem", cg["mem"], "--pids", str(cg["pids"]),
                  "--env", "HOME=/work", "--env", "AOS_ENV=" + llm1.dir,
                  "--desc", "aos/base as a pack: host system, 20% CPU, 512M, 64 pids, mini's llm kernel (fake)"]
    say("$ pack build -o %s %s" % (p1, " ".join(build_args)))
    out = pack_build(p1, build_args)
    for l in out.splitlines():
        say("  " + l)
    res["part1_build"] = out
    os.makedirs(os.path.join(tmp, "daemon"))
    d = pk.Daemon(tmp=os.path.join(tmp, "daemon"))
    res["daemon"] = d
    say("private aos-daemon: pid %s (started in %.1f ms)" % (d.proc.pid, d.start_seconds * 1000))

    mprobe = run_mini(tmp, "aos/base", ["python3", LIB_HOST + "/probe.py"] + probe_args, minicwd)
    pprobe = run_pack(d, tmp, p1, ["/usr/bin/python3", LIB_IN + "/probe.py"] + probe_args, cwd="/work")
    check("part1 mini probe ran", mprobe["code"] == 0 and jlines(mprobe["out"]), mprobe["err"].strip()[-300:])
    check("part1 pack probe ran", pprobe["code"] == 0 and jlines(pprobe["out"]), pprobe["err"].strip()[-300:])
    m = (jlines(mprobe["out"]) or [{}])[0]
    p = (jlines(pprobe["out"]) or [{}])[0]
    res["probe_mini"], res["probe_pack"] = m, p
    res["mini_stderr"] = mprobe["err"]

    mask_path = "/run/user/%d" % UID
    check("part1 mask intent: mini covers %s (empty), the pack has no /run at all" % mask_path,
          m.get("run_user") == "0 entries" and p.get("run") == "absent", "mini %s, pack /run %s" % (
              m.get("run_user"), p.get("run")))
    check("part1 pack: no /home, repo and the machine's /tmp not visible; mini: all three visible",
          not p.get("home_folder") and not p.get("repo_visible") and not p.get("host_tmp_marker_visible") and
          m.get("home_folder") and m.get("repo_visible") and m.get("host_tmp_marker_visible"))
    check("part1 pack: HOME=/work and cwd /work writable, / read-only",
          p.get("HOME") == "/work" and p.get("home_writable") and p.get("cwd") == "/work" and p.get("cwd_writable")
          and p.get("root_writable") is False)
    check("part1 both: the aos/llm declaration is found by the $AOS_ENV rule and its socket path exists",
          m.get("llm_decl_path_exists") and p.get("llm_decl_path_exists"),
          "mini %s, pack %s" % (m.get("llm_decl_path"), p.get("llm_decl_path")))
    check("part1 declared kinds: mini cgroup+llm+mask, pack only llm (+ the layer mark and description run.py added)",
          set(m.get("aos_env_kinds") or []) >= {"cgroup", "llm", "mask"} and
          [k for k in p.get("aos_env_kinds") or [] if k not in ("layer", "description")] == ["llm"],
          "mini %s, pack %s" % (m.get("aos_env_kinds"), p.get("aos_env_kinds")))
    pt, mt = p.get("pids_try") or {}, m.get("pids_try") or {}
    check("part1 pids limit 64 holds in both (forks stop with EAGAIN)",
          0 < pt.get("forks_ok", 0) < 64 and 0 < mt.get("forks_ok", 0) < 64 and
          "temporarily" in str(pt.get("then")) and "temporarily" in str(mt.get("then")),
          "mini %s, pack %s" % (mt, pt))
    check("part1 memory limit 512M holds in both (a child filling 600 MB is killed)",
          "signal 9" in str(p.get("mem_600m")) and "signal 9" in str(m.get("mem_600m")),
          "mini %s, pack %s" % (m.get("mem_600m"), p.get("mem_600m")))

    # the same question to the brain from both, found the same way ($AOS_ENV)
    mask_ = run_mini(tmp, "aos/base", ["python3", LIB_HOST + "/llm_ask.py", "ask", "fake-model", "hello"], minicwd)
    pask = run_pack(d, tmp, p1, ["/usr/bin/python3", LIB_IN + "/llm_ask.py", "ask", "fake-model", "hello"], cwd="/work")
    ma, pa = (jlines(mask_["out"]) or [{}])[0], (jlines(pask["out"]) or [{}])[0]
    res["part1_ask"] = {"mini": ma, "pack": pa}
    check("part1 both: one fake request through the declared socket answers 200",
          ma.get("code") == 200 and pa.get("code") == 200, "mini %s, pack %s" % (short(ma, 120), short(pa, 120)))

    # mini keeps the machine's /run and covers only /run/user/<uid>. The pack: --at /run=/run plus --hide
    # /run/user/{uid} (a hide inside an --at place is looked up in that place's source and bound after it).
    prun = os.path.join(tmp, "pack-run")
    args = ["--base", "/", "--at", "/run=/run", "--hide", "/run/user/{uid}"]
    say("")
    say("$ pack build -o %s %s" % (prun, " ".join(args)))
    out = pack_build(prun, args)
    for l in out.splitlines():
        say("  " + l)
    cmd = ("ls -A /run | wc -l; ls -A %s | wc -l; test -S /run/dbus/system_bus_socket && echo system-bus-there; "
           "XDG_RUNTIME_DIR=%s busctl --user --no-pager list 2>&1 | head -3" % (mask_path, mask_path))
    say("$ pack run %s -- sh -c '%s'" % (prun, cmd))
    rr = run_pack(d, tmp, prun, ["/bin/sh", "-c", cmd])
    say("  " + rr["out"].replace("\n", "\n  ").rstrip())
    res["part1_run_variant"] = {"build": out, "out": rr["out"], "err": rr["err"]}
    lines = rr["out"].splitlines()
    nums = [int(x) for x in lines[:2] if x.strip().isdigit()]
    nrun, nvis = (nums + [-1, -1])[:2]
    check("part1 swaps now: --at /run=/run --hide /run/user/{uid} keeps /run (%d entries) and %s is empty (%d)"
          % (nrun, mask_path, nvis), nrun > 0 and nvis == 0 and ("%s empty-dir --hide (--at /run)" % mask_path) in out,
          "")
    check("part1 through that /run the session bus does not answer any more (busctl --user list fails)",
          "NAME" not in rr["out"] and len(lines) > 2, short(" | ".join(lines[2:]), 150))
    # the limits the pack applies, read from inside (OUT/aos/limits, bound at /.aos/pack/limits)
    lcmd = "cd /.aos/pack/limits && for f in * cgroup/*; do [ -f $f ] && echo \"$f=$(cat $f)\"; done"
    lr = run_pack(d, tmp, p1, ["/bin/sh", "-c", lcmd], cwd="/work")
    lim = dict(l.split("=", 1) for l in lr["out"].splitlines() if "=" in l)
    res["part1_limits_inside"] = lim
    say("$ pack run %s -- sh -c '%s'" % (p1, lcmd))
    say("  " + lr["out"].replace("\n", "\n  ").rstrip())
    check("part1 the pack's limits are readable inside (/.aos/pack/limits: cpu %s, mem %s, pids %s)"
          % (cg["cpu"], cg["mem"], cg["pids"]),
          lim.get("cpu") == cg["cpu"] and lim.get("mem") == cg["mem"] and lim.get("pids") == str(cg["pids"])
          and lim.get("cgroup/memory.max") == str(pk.parse_size(cg["mem"])), json.dumps(lim))

    rows = table(m, p, mask_path)
    res["table"] = rows
    say("")
    say("side by side (same probe; mini --kernels aos/base vs the pack):")
    w = max(len(r[0]) for r in rows)
    for r in rows:
        say("  %-*s | %-44s | %s" % (w, r[0], short(r[1], 44), short(r[2], 60)))

    # ---------------------------------------------------------------- part 2
    say("")
    say("== part 2: mini's llm kernel as a live folder in a pack")
    llm3 = LLM(tmp, "llm3", small["config"]).start()
    llms.append(llm3)
    say("llm kernel (budget 3) on the machine: %s (socket up in %.0f ms)" % (llm3.dir, llm3.start_ms))
    say(".aos in its folder (the kernel wrote all but the two run.py added: %s):" % ", ".join(llm3.added))
    files = llm3.aos_files()
    res["llm_aos_files"] = files
    for f in files:
        say("  " + f)
    decl = {k: open(os.path.join(llm3.dir, ".aos", "interfaces", "aos", "llm", k)).read().strip()
            for k in ("kind", "path", "protocol", "api", "base", "models", "limit", "status")}
    res["llm_decl"] = decl
    say("its aos/llm declaration: " + json.dumps(decl))
    p2 = os.path.join(tmp, "pack-llm")
    args2 = ["--base", "/", TOOLS, "--at", "/llm=" + llm3.dir]
    say("$ pack build -o %s %s" % (p2, " ".join(args2)))
    out = pack_build(p2, args2)
    for l in out.splitlines():
        say("  " + l)
    ask = ["/usr/bin/python3", LIB_IN + "/llm_ask.py", "--sock", "/llm/sock", "--status", "/llm/status"]
    cmd = ("ls -A /llm; echo ---; %s demo fake-model gpt-x; echo ---; %s peek /llm/.. %s %s; echo ---; "
           "AOS_ENV=/llm %s where" % (" ".join(ask), " ".join(ask), llm3.state, llm3.state + "/budget.json",
                                      "/usr/bin/python3 " + LIB_IN + "/llm_ask.py"))
    say("$ pack run %s -- sh -c '%s'" % (p2, cmd))
    r2 = run_pack(d, tmp, p2, ["/bin/sh", "-c", cmd])
    res["part2_pack_out"] = r2["out"]
    say("  " + r2["out"].replace("\n", "\n  ").rstrip())
    if r2["err"].strip():
        say("  (stderr) " + r2["err"].strip())
    sections = r2["out"].split("---\n")
    listing = sections[0].split() if sections else []
    demo = jlines(sections[1]) if len(sections) > 1 else []
    peeks = jlines(sections[2]) if len(sections) > 2 else []
    wh = (jlines(sections[3]) if len(sections) > 3 else []) or [{}]
    check("part2 /llm in the pack has the kernel's folder: sock, status, relay, .aos",
          {"sock", "status", "relay", ".aos"} <= set(listing), " ".join(listing))
    demo_check(demo, "part2 pack")
    res["part2_pack_demo"] = demo
    st_hidden = [x for x in peeks if x["path"].startswith(llm3.state)]
    check("part2 pack: the kernel's state folder (budget, ledger) is not there at all (never bound)",
          st_hidden and not any(x["exists"] for x in st_hidden), short(st_hidden, 200))
    up = next((x for x in peeks if x["path"] == "/llm/.."), {})
    check("part2 pack: next to /llm there is no .state folder", ".state" not in " ".join(up.get("entries") or []),
          short(up.get("entries"), 200))
    check("part2 pack: AOS_ENV=/llm finds the declaration, but its path is the machine's path (not in the pack)",
          wh[0].get("sock") == llm3.sock and not wh[0].get("sock_exists"), short(wh[0], 200))
    led = llm3.ledger()
    res["part2_ledger"] = led
    say("ledger on the machine (%s, one line per request):" % os.path.join(llm3.state, "ledger.jsonl"))
    for x in led:
        say("  " + json.dumps({k: x.get(k) for k in ("result", "why", "n", "model", "peer_pid", "status", "used")
                               if x.get(k) is not None}))
    check("part2 ledger on the machine has every request from the pack (200, 403, 200, 200, 429)",
          [x["result"] for x in led] == ["fake", "refused", "fake", "fake", "refused"],
          " ".join(x["result"] + ("/" + x["why"] if x.get("why") else "") for x in led))
    check("part2 budget.json on the machine says 3 used of 3",
          json.load(open(os.path.join(llm3.state, "budget.json"))) == {"used": 3, "limit": 3})

    # the same under mini
    mcmd = ("python3 %s/llm_ask.py demo fake-model gpt-x; echo ---; python3 %s/llm_ask.py peek @state" %
            (LIB_HOST, LIB_HOST))
    say("$ mini.py --kernels t/llm3 -- sh -c '%s'" % mcmd)
    rm = run_mini(tmp, "t/llm3", ["sh", "-c", mcmd], minicwd)
    res["part2_mini_out"], res["part2_mini_err"] = rm["out"], rm["err"]
    say("  " + rm["out"].replace("\n", "\n  ").rstrip())
    for l in rm["err"].strip().splitlines():
        say("  (stderr) " + l)
    ms = rm["out"].split("---\n")
    mdemo = jlines(ms[0])
    demo_check(mdemo, "part2 mini")
    res["part2_mini_demo"] = mdemo
    mst = (jlines(ms[1]) if len(ms) > 1 else []) or [{}]
    check("part2 mini: the state folder is there but empty (an empty tmpfs over it), budget.json unreadable",
          mst[0].get("exists") and mst[0].get("entries") == [] and "error" in str(mst[0].get("budget_json")),
          short(mst[0], 200))

    # ---------------------------------------------------------------- numbers
    say("")
    say("== numbers (N=%d, median)" % n)
    nums = {}
    # startup
    t = [run_mini(tmp, "aos/base", ["true"], minicwd)["ms"] for _ in range(n)]
    nums["mini_aos_base_true_ms"] = med(t)
    t = [run_mini(tmp, "t/base-nollm", ["true"], minicwd)["ms"] for _ in range(n)]
    nums["mini_base_nollm_true_ms"] = med(t)
    t = [run_mini(tmp, "t/llm3", ["true"], minicwd)["ms"] for _ in range(n)]
    nums["mini_llm_only_true_ms"] = med(t)
    t = []
    env = dict(os.environ, TMPDIR=tmp)
    for _ in range(n):
        t0 = time.monotonic()
        r = subprocess.run([sys.executable, PACK, "run", p1, "--", "/bin/true"], capture_output=True, env=env)
        t.append((time.monotonic() - t0) * 1000)
        if r.returncode:
            raise RuntimeError("pack run failed: %s" % r.stderr)
    nums["pack_run_true_ms"] = med(t)
    nums["pack_in_daemon_true_ms"] = med([run_pack(d, tmp, p1, ["/bin/true"])["ms"] for _ in range(n)])
    llm_starts = [llm1.start_ms, llm3.start_ms]
    llmb = LLM(tmp, "bench", dict(fake["config"], limit=100000)).start()
    llms.append(llmb)
    llm_starts.append(llmb.start_ms)
    nums["llm_kernel_start_ms"] = [round(x, 1) for x in llm_starts]
    # round trip
    def rt(r):
        j = (jlines(r["out"]) or [{}])[0]
        if "ms" not in j or not isinstance(j["ms"], list):
            raise RuntimeError("bench failed: %s %s" % (r["out"], r["err"]))
        return med(j["ms"])
    host = [sh([sys.executable, LIB_HOST + "/llm_ask.py", "--sock", llmb.sock, "--status", llmb.status, "bench",
                "fake-model", str(n)]) for _ in range(2)]
    nums["rt_host_direct_ms"] = [rt({"out": h.stdout, "err": h.stderr}) for h in host]
    p3 = os.path.join(tmp, "pack-bench")
    pack_build(p3, ["-q", "--base", "/", TOOLS, "--at", "/llm=" + llmb.dir])
    nums["rt_pack_llm_ms"] = [rt(run_pack(d, tmp, p3, ["/usr/bin/python3", LIB_IN + "/llm_ask.py", "--sock",
                                                        "/llm/sock", "bench", "fake-model", str(n)])) for _ in range(2)]
    nums["rt_pack_aos_base_ms"] = rt(run_pack(d, tmp, p1, ["/usr/bin/python3", LIB_IN + "/llm_ask.py", "bench",
                                                            "fake-model", str(n)], cwd="/work"))
    nums["rt_mini_aos_base_ms"] = rt(run_mini(tmp, "aos/base", ["python3", LIB_HOST + "/llm_ask.py", "bench",
                                                                "fake-model", str(n)], minicwd))
    # memory and processes while one `sleep` runs
    mm = {}
    pm = subprocess.Popen([sys.executable, MINI, "--name", MARK, "--cwd", minicwd, "--kernels", "aos/base", "--",
                           "sleep", "2"], env=mini_env(tmp), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    sc = glob.glob(os.path.join(USER_CG, "*", "mini-%s-%d.scope" % (MARK, pm.pid)))
    mm["mini"] = cg_usage(sc)
    pm.wait(30)

    def during(daemon, name):
        time.sleep(0.5)
        return cg_usage([scope_of(daemon.proc.pid), scope_of(llm1.p.pid)])
    mm["pack"] = run_pack(d, tmp, p1, ["/bin/sleep", "1.5"], on_alive=during)["extra"]
    nums["memory"] = mm
    res["numbers"] = nums
    say("startup, one `true` start to end: mini aos/base %.1f ms (without its llm kernel %.1f ms, the llm kernel "
        "alone %.1f ms); pack run (private daemon, Python, stop) %.1f ms; daemon already running %.2f ms" % (
            nums["mini_aos_base_true_ms"], nums["mini_base_nollm_true_ms"], nums["mini_llm_only_true_ms"],
            nums["pack_run_true_ms"], nums["pack_in_daemon_true_ms"]))
    say("llm kernel on the machine, start to socket up: %s ms (under mini this is inside every start)" %
        nums["llm_kernel_start_ms"])
    say("request round trip (fake brain, after 2 warm-ups; two rounds where a list): machine direct %s ms; "
        "pack /llm %s ms; pack aos-base (20%% CPU) via $AOS_ENV %.3f ms; mini aos/base (20%% CPU) %.3f ms" % (
            nums["rt_host_direct_ms"], nums["rt_pack_llm_ms"], nums["rt_pack_aos_base_ms"],
            nums["rt_mini_aos_base_ms"]))
    for k in ("mini", "pack"):
        u = mm[k]
        say("while a sleep runs, %s: %d processes, RSS %.1f MB, memory.current %.1f MB: %s" % (
            k, u["n"], u["rss_mb"], u["memory_current_mb"],
            ", ".join("%s %.1fM" % (x["what"], x["rss_kb"] / 1024) for x in u["procs"])))
    return d, res


def demo_check(demo, tag):
    by = [x for x in demo if "code" in x]
    before = next((x for x in demo if x.get("step") == "before"), {}).get("budget") or {}
    good = next((x for x in by if x.get("step") == "good"), {})
    bad = next((x for x in by if x.get("step") == "bad-model"), {})
    last = by[-1] if by else {}
    check("%s: one fake request answers 200 and the budget goes %s -> %s" % (
        tag, before.get("requests_used"), (good.get("budget_after") or {}).get("requests_used")),
        good.get("code") == 200 and (good.get("budget_after") or {}).get("requests_used") == before.get(
            "requests_used", -9) + 1, short(good.get("answer"), 80))
    check("%s: a model not on the list gets 403 and costs nothing" % tag,
          bad.get("code") == 403 and bad.get("budget_after") == good.get("budget_after"), short(bad.get("error"), 90))
    used = [(x.get("budget_after") or {}).get("requests_used") for x in by]
    check("%s: after the budget is used up: 429 (budget %s of %s)" % (tag, used[-1] if used else None,
                                                                      (last.get("budget_after") or {}).get(
                                                                          "requests_limit")),
          last.get("code") == 429 and used[-1] == (last.get("budget_after") or {}).get("requests_limit"),
          short(last.get("error"), 90))


def table(m, p, mask_path):
    def tf(x):
        return {True: "yes", False: "no", None: "-"}.get(x, x)
    rows = [
        ("uid / uid_map", "%s / %s" % (m.get("uid"), m.get("uid_map")), "%s / %s" % (p.get("uid"), p.get("uid_map"))),
        ("cwd (writable?)", "%s (%s)" % (m.get("cwd"), tf(m.get("cwd_writable"))),
         "%s (%s)" % (p.get("cwd"), tf(p.get("cwd_writable")))),
        ("HOME (writable?)", "%s (%s)" % (m.get("HOME"), tf(m.get("home_writable"))),
         "%s (%s)" % (p.get("HOME"), tf(p.get("home_writable")))),
        ("env names", " ".join(m.get("env_keys") or []), " ".join(p.get("env_keys") or [])),
        ("top of /", "%d names (the machine's /)" % len(m.get("root_top") or []), " ".join(p.get("root_top") or [])),
        ("/ writable", tf(m.get("root_writable")), tf(p.get("root_writable"))),
        ("/tmp writable / machine's /tmp seen", "%s / %s" % (tf(m.get("tmp_writable")),
                                                             tf(m.get("host_tmp_marker_visible"))),
         "%s / %s" % (tf(p.get("tmp_writable")), tf(p.get("host_tmp_marker_visible")))),
        ("/home, the repo", "%s, %s" % (tf(m.get("home_folder")), tf(m.get("repo_visible"))),
         "%s, %s" % (tf(p.get("home_folder")), tf(p.get("repo_visible")))),
        ("/run", m.get("run"), p.get("run")),
        (mask_path, m.get("run_user"), p.get("run_user")),
        ("/run/dbus/system_bus_socket", tf(m.get("dbus_system_socket")), tf(p.get("dbus_system_socket"))),
        ("/sys", tf(m.get("sys")), tf(p.get("sys"))),
        ("/dev entries", m.get("dev_entries"), p.get("dev_entries")),
        ("processes seen in /proc", m.get("procs_visible"), p.get("procs_visible")),
        ("network interfaces", " ".join(m.get("net_ifaces") or []), " ".join(p.get("net_ifaces") or [])),
        ("hostname", m.get("hostname"), p.get("hostname")),
        ("/proc/self/cgroup", m.get("cgroup_line"), p.get("cgroup_line")),
        ("/sys/fs/cgroup/memory.max", m.get("sys_memory_max"), p.get("sys_memory_max")),
        ("pids: forks until refused", (m.get("pids_try") or {}).get("forks_ok"), (p.get("pids_try") or {}).get(
            "forks_ok")),
        ("child filling 600 MB", m.get("mem_600m"), p.get("mem_600m")),
        ("$AOS_ENV", m.get("AOS_ENV"), p.get("AOS_ENV")),
        ("$AOS_ENV/.aos", " ".join(m.get("aos_env_top") or []), " ".join(p.get("aos_env_top") or [])),
        ("$AOS_ENV/.aos/interfaces/aos", " ".join(m.get("aos_env_kinds") or []), " ".join(p.get("aos_env_kinds") or [])),
        ("limits declared (cgroup cell)", m.get("declared_cgroup"), p.get("declared_cgroup")),
        ("mask declared", m.get("declared_mask"), p.get("declared_mask")),
        ("/.aos", m.get("slash_aos"), p.get("slash_aos")),
        ("aos/llm path (exists?)", "%s (%s)" % (m.get("llm_decl_path"), tf(m.get("llm_decl_path_exists"))),
         "%s (%s)" % (p.get("llm_decl_path"), tf(p.get("llm_decl_path_exists")))),
    ]
    return [(a, b if isinstance(b, str) else json.dumps(b), c if isinstance(c, str) else json.dumps(c))
            for a, b, c in rows]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
