#!/usr/bin/env python3
"""run.py: runs every case of the kernel-exec experiment (aos-run / aos-exec against six kinds of kernel, three consequences, cost), prints PASS/FAIL per check and "N passed, M failed"."""
# python3 run.py [--n 20] [--keep]
# Temporary files: $TMPDIR (default ~/.aos/scratch/kernel-exec-1129) / run-<pid>; removed unless --keep.
# Starts one aos-daemon (init = procs/kinit.py) and a few private ones through "pack run"; stops what it started.
# Writes results/run.json (checks, outputs, numbers).

import argparse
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

EXP = os.path.dirname(os.path.abspath(__file__))
P9 = os.path.normpath(os.path.join(EXP, "..", ".."))
PACK = os.path.join(P9, "experiments", "pack-1129", "pack")
PLAYERS = os.path.join(P9, "experiments", "pack-1129", "layers")
DAEMON = os.environ.get("AOS_DAEMON_BIN") or os.path.join(P9, "cpp", "aos-daemon", "build", "bin", "aos-daemon")
XBIN = os.path.join(P9, "cpp", "aos-exec", "build", "bin")
AOS_EXEC = os.path.join(XBIN, "aos-exec")
AOS_RUN = os.path.join(EXP, "aos-run")
SCR_DEFAULT = os.path.expanduser("~/.aos/scratch/kernel-exec-1129")
CG_APP = "/sys/fs/cgroup/user.slice/user-%d.slice/user@%d.service/app.slice" % (os.getuid(), os.getuid())

RESULTS = []
OUT = {}


def check(name, ok, detail=""):
    RESULTS.append({"name": name, "ok": bool(ok), "detail": detail})
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, ("\n     " + detail.replace("\n", "\n     ")) if detail else ""))
    sys.stdout.flush()


def sh(argv, env=None, timeout=60, cwd=None):
    t0 = time.monotonic_ns()
    r = subprocess.run(argv, capture_output=True, text=True, env=env, timeout=timeout, cwd=cwd)
    return r.returncode, r.stdout, r.stderr, (time.monotonic_ns() - t0) / 1e6


def clean_env(**kw):
    e = {k: v for k, v in os.environ.items() if not k.startswith("AOS_") and not k.startswith("KEXEC_")}
    e.update(kw)
    return e


def write(p, text, mode=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)
    if mode is not None:
        os.chmod(p, mode)


BUILD_OUT = {}


def build(out, *args):
    rc, so, se, _ = sh([PACK, "build", "-o", out] + list(args))
    if rc != 0:
        raise SystemExit("pack build %s failed: %s%s" % (out, so, se))
    BUILD_OUT[os.path.basename(out)] = so + se
    return json.load(open(os.path.join(out, "pack.json")))


def residue(scr):
    """things this experiment could leave: processes naming the scratch/experiment, mounts, daemon scopes"""
    me = {os.getpid(), os.getppid()}
    procs = []
    for p in os.listdir("/proc"):
        if not p.isdigit() or int(p) in me:
            continue
        try:
            cmd = open("/proc/%s/cmdline" % p, "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if (scr in cmd or "kernel-exec-1129" in cmd) and "run.py" not in cmd:
            procs.append("%s %s" % (p, cmd[:120]))
    mounts = [l for l in open("/proc/self/mountinfo") if "kernel-exec-1129" in l]
    try:
        scopes = sorted(x for x in os.listdir(CG_APP) if x.startswith("aos-daemon-"))
    except OSError:
        scopes = []
    return procs, mounts, scopes


class Daemon:
    def __init__(self, cfg_path, log):
        self.p = subprocess.Popen([DAEMON, cfg_path], stdout=subprocess.PIPE, stderr=open(log, "w"))
        line = self.p.stdout.readline().decode()
        m = re.match(r"export AOS_ROOT=(/proc/(\d+)/cwd)", line)
        if not m:
            self.p.kill()
            raise SystemExit("aos-daemon did not start: %r (log %s)" % (line, log))
        self.dir, self.pid = m.group(1), int(m.group(2))
        self.scope = None
        st = open(os.path.join(self.dir, "status")).read()
        m = re.search(r"^cgroup: (/\S+)", st, re.M)
        self.scope = os.path.basename(m.group(1)) if m else None

    def ctl(self, line):
        fd = os.open(os.path.join(self.dir, "ctl"), os.O_WRONLY)
        try:
            for i in range(200):
                try:
                    os.write(fd, (line + "\n").encode())
                    return None
                except OSError as e:
                    if e.errno != 16 or i == 199:
                        raise
                    time.sleep(0.005)
        except OSError as e:
            m = re.search(r"^aos_ctl_error: (.*)$", open(os.path.join(self.dir, "status")).read(), re.M)
            return "%s: %s" % (e.strerror, m.group(1) if m else "?")
        finally:
            os.close(fd)

    def host_pid(self, name):
        return int(re.search(r"host: (\d+)", open(os.path.join(self.dir, "procs", name, "pid")).read()).group(1))

    def stop(self):
        if self.p.poll() is None:
            self.p.send_signal(signal.SIGTERM)
            try:
                self.p.wait(15)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait(5)
        return self.p.returncode


def wait_file(p, t=10):
    end = time.monotonic() + t
    while time.monotonic() < end:
        if os.path.exists(p):
            return True
        time.sleep(0.02)
    return False


def stamp_of(text):
    m = re.search(r"stamp (\d+)", text or "")
    return int(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20, help="runs per cost measurement")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()

    base_tmp = os.environ.get("TMPDIR") or SCR_DEFAULT
    os.makedirs(base_tmp, exist_ok=True)
    S = tempfile.mkdtemp(prefix="run-", dir=base_tmp)
    os.environ["TMPDIR"] = S
    for k in [k for k in os.environ if k.startswith("AOS_") or k.startswith("KEXEC_")]:
        del os.environ[k]
    pre = residue(S)
    print("scratch %s" % S)
    print("before: %d procs, %d mounts, scopes %s" % (len(pre[0]), len(pre[1]), pre[2]))
    for need in (DAEMON, AOS_EXEC):
        if not os.access(need, os.X_OK):
            raise SystemExit("missing %s (run make in its folder)" % need)

    BIN = os.path.join(S, "bin")
    KERN = os.path.join(S, "kernels")
    PK = os.path.join(S, "packs")
    KREQ, KOUT = os.path.join(S, "kreq"), os.path.join(S, "kout")
    RW = os.path.join(S, "rw")
    for d in (BIN, KERN, PK, KREQ, KOUT, RW):
        os.makedirs(d)
    STAMP = os.path.join(BIN, "stamp")
    rc, so, se, _ = sh(["cc", "-O2", "-o", STAMP, os.path.join(EXP, "stamp.c")])
    if rc:
        raise SystemExit("cc stamp.c: " + se)
    marker = os.path.join(S, "outside-marker")
    write(marker, "a file outside every sandbox of this run\n")

    # ---- packs (recipes) ----
    hello = os.path.join(PLAYERS, "hello")
    hello_alt = os.path.join(PLAYERS, "hello-alt")
    build(PK + "/rec1", "--base", "/", hello, "--at", "%s=%s" % (BIN, BIN))
    build(PK + "/rec2", "--base", "/", hello, hello_alt)
    build(PK + "/rec3", "--base", "/", hello, hello_alt)
    live_pj = build(PK + "/livebase", "--base", "/", hello, "--at", "%s=%s" % (EXP, EXP), "--at", "%s=%s" % (BIN, BIN))
    init_pj = build(PK + "/kinit", "--base", "/", "--at", "%s=%s" % (EXP, EXP), "--at", "%s=%s" % (PK, PK),
                    "--at", "%s=%s" % (XBIN, XBIN),
                    "--rw", "/kreq=" + KREQ,
                    "--rw", "/kout=" + KOUT)
    os.makedirs(os.path.join(RW, "p5work"))
    # 11-30: the in-sky entry is given to the pack tool (pack build --exec); until then run.py added a bind of its own
    INSIDE_EXEC = os.path.join(EXP, "entries", "inside_exec.py")
    p5_pj = build(PK + "/p5", "--base", "/", hello, "--at", "%s=%s" % (EXP, EXP), "--at", "%s=%s" % (XBIN, XBIN),
                  "--at", "/kreq=" + KREQ, "--at", "%s=%s" % (KERN, KERN), "--rw", "/work=" + os.path.join(RW, "p5work"),
                  "--exec", INSIDE_EXEC)
    build(PK + "/kid", "--inside", PK + "/p5", "--pids", "16")
    build(PK + "/stack", "--base", "/", os.path.join(EXP, "layers", "l1"), os.path.join(EXP, "layers", "l2"),
          "--at", "%s=%s" % (EXP, EXP), "--at", "%s=%s" % (XBIN, XBIN))
    # recipe entries: rec1 keeps the OUT/.aos/kernel/exec pack build wrote (11-30; until then run.py wrote its own there);
    # rec2 and rec3 replace it on purpose with a JSON-string redirect (2d-2f)
    for r in ("rec2", "rec3"):
        write(PK + "/%s/.aos/kernel/exec" % r, json.dumps(os.path.relpath(KERN + "/root/.aos/kernel/exec", PK + "/%s/.aos/kernel" % r)) + "\n", 0o644)
    write(PK + "/rec3/.aos/kernel/.env", "AOS_KERNEL_RECIPE=${AOS_CD}/../..\n")  # 12-01: the entry's folder is .aos/kernel

    # ---- the daemon (init = kinit) ----
    init_cfg = {k: v for k, v in init_pj.items() if k != "description"}
    init_cfg.update({"name": "kinit", "argv": ["/usr/bin/python3", os.path.join(EXP, "procs", "kinit.py")], "cwd": "/",
                     "stderr": os.path.join(S, "kinit.err")})
    init_cfg["env"] = dict(init_cfg["env"], KINIT_HOST_KOUT=KOUT)
    write(os.path.join(S, "init.json"), json.dumps(init_cfg))
    # the sky of a top-level proc: the root kernel next to the daemon (1b-1d) reads it from sky.json; the daemon's own entry
    # (11-30, D1-D5) from "exec_template" in the daemon config
    sky = [{"type": "bind", "src": "/usr", "dst": "/usr"}, {"type": "bind", "src": "/etc", "dst": "/etc"},
           {"type": "symlink", "target": "usr/bin", "dst": "/bin"}, {"type": "symlink", "target": "usr/lib", "dst": "/lib"},
           {"type": "symlink", "target": "usr/lib", "dst": "/lib64"}, {"type": "dev", "dst": "/dev"},
           {"type": "proc", "dst": "/proc"}, {"type": "tmpfs", "dst": "/tmp", "size": "16m"},
           {"type": "bind", "src": BIN, "dst": BIN}]
    write(os.path.join(S, "daemon.json"), json.dumps({"init": "init.json", "on_init_exit": "exit", "cgroup": "auto",
                                                      "exec_template": {"ns": sky, "cwd": "/"}}))
    D = Daemon(os.path.join(S, "daemon.json"), os.path.join(S, "daemon.log"))
    R = D.dir
    print("daemon %s (scope %s)" % (R, D.scope))
    started = []
    try:
        if not wait_file(os.path.join(KOUT, "kinit.log")):
            raise SystemExit("kinit did not come up: %s" % open(os.path.join(S, "kinit.err")).read())

        # root kernel: a folder we control next to the daemon (the daemon's own directory is read-only)
        ROOT = os.path.join(KERN, "root")
        os.makedirs(ROOT + "/.aos/kernel")
        shutil.copy(os.path.join(EXP, "entries", "daemon_entry.py"), ROOT + "/.aos/kernel/exec")
        os.chmod(ROOT + "/.aos/kernel/exec", 0o755)
        os.symlink(R, ROOT + "/.aos/kernel/daemon")  # next to the entry ($AOS_CD/daemon)
        write(ROOT + "/.aos/decl/aos/description", "root kernel: starts CMD as a top-level proc of the aos-daemon at .aos/kernel/daemon\n")
        write(ROOT + "/sky.json", json.dumps(sky) + "\n")
        env0 = clean_env(TMPDIR=S)

        # ================= 1. root kernel =================
        try:
            open(os.path.join(R, ".aos", "kernel", "exec"), "w")
            put = "created (unexpected)"
        except OSError as e:
            put = e.strerror
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", R, "-c", "echo hi; cat /proc/self/cgroup; exit 7"], env=env0)
        cg = re.search(r"0::(\S+)", so)
        OUT["1a"] = so + se
        check("1a root: the daemon's own directory has .aos/kernel/exec (served by the daemon, still read-only): "
              "aos-run /bin/sh --kernel /proc/<PID>/cwd starts a top-level proc, exit 7 back",
              put == "Permission denied" and os.access(os.path.join(R, ".aos", "kernel", "exec"), os.X_OK) and rc == 7 and "hi" in so and
              cg and re.search(r"/%s/p-exec-[^/]+/self$" % re.escape(D.scope), cg.group(1)),
              "create %s/.aos/kernel/exec: %s\naos-run --kernel %s: rc %d: %s" % (R, put, R, rc, (so + se).strip()))
        p = subprocess.Popen([AOS_RUN, "/bin/sh", "--kernel", ROOT, "-c", "echo hi; cat /proc/self/cgroup; exit 7"],
                             env=dict(env0, KEXEC_SAY="1"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        so, se = p.communicate(timeout=30)
        cg = re.search(r"0::(\S+)", so)
        nm = re.search(r"kx-(\d+)-", se)
        OUT["1b"] = so + se
        check("1b root: aos-run /bin/sh --kernel ROOT starts it as a top-level proc, waits, passes back exit 7",
              p.returncode == 7 and "hi" in so and cg and re.search(r"/%s/p-kx-[^/]+/self$" % re.escape(D.scope), cg.group(1)),
              "rc %d; cgroup %s" % (p.returncode, cg.group(1) if cg else None))
        check("1c root: aos-run -> aos-exec -> entry is one exec chain (the entry's pid is the aos-run pid)",
              nm and int(nm.group(1)) == p.pid, "aos-run pid %d, entry pid %s" % (p.pid, nm.group(1) if nm else None))
        rc, so, se, _ = sh([AOS_RUN, "/nonexistent/prog", "--kernel", ROOT], env=env0)
        check("1d root: a start the daemon refuses comes back as exit 125 with the daemon's reason",
              rc == 125 and "StartFailed" in se, "rc %d: %s" % (rc, se.strip()))

        # ================= 2. recipe =================
        rc, so, se, _ = sh([AOS_RUN, "/usr/local/bin/hello", "--kernel", PK + "/rec1"], env=env0)
        check("2a recipe, executable entry (the OUT/.aos/kernel/exec pack build wrote: pack run, private daemon): runs from the pack",
              rc == 0 and "greeting from hello" in so, "rc %d: %s" % (rc, (so + se).strip()))
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", PK + "/rec1", "-c", "hello; cat /proc/self/cgroup"],
                           env=dict(env0, AOS_ROOT=R))
        check("2b recipe, executable entry with AOS_ROOT set: pack run --reuse puts it under the root daemon",
              rc == 0 and "greeting from hello" in so and D.scope in so, "rc %d: %s" % (rc, (so + se).strip()))
        rc, so, se, _ = sh([AOS_RUN, "hello", "--kernel", PK + "/rec1"], env=env0)
        rc2, so2, se2, _ = sh([AOS_RUN, "sh", "--kernel", ROOT, "-c", "echo found"], env=env0)
        check("2c CMD is read by each entry its own way: 'hello' (no slash) is refused by the recipe entry "
              "(pack run), 'sh' is looked up by the root entry",
              rc != 0 and "argv[0] must be an absolute path" in se and rc2 == 0 and "found" in so2,
              "recipe: rc %d: %s\nroot: rc %d: %s" % (rc, se.strip(), rc2, so2.strip()))
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", PK + "/rec2", "-c", "cat /etc/greeting"],
                           env=dict(env0, KEXEC_SAY="1"))
        OUT["2d"] = so + se
        check("2d recipe, JSON-string redirect to the root entry: runs, but in the root kernel's sky (which recipe "
              "is lost: AOS_CD is the root's; only aos-run's AOS_RUN_KERNEL still names rec2)",
              rc == 1 and "No such file" in se and "sky %s/sky.json" % ROOT in se and
              "AOS_RUN_KERNEL %s/rec2" % PK in se, (so + se).strip())
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", PK + "/rec3", "-c", "cat /etc/greeting"],
                           env=dict(env0, KEXEC_SAY="1"))
        OUT["2e"] = so + se
        check("2e recipe, redirect + .env (AOS_KERNEL_RECIPE=${AOS_CD}/../..): the recipe is carried to the root entry",
              rc == 0 and "greeting from hello-alt" in so, (so + se).strip())
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", PK + "/rec3", "-c", "cat /etc/greeting"],
                           env=dict(env0, KEXEC_SAY="1", AOS_KERNEL_RECIPE=PK + "/rec1"))
        OUT["2f"] = so + se
        check("2f recipe, redirect + .env when the caller already has AOS_KERNEL_RECIPE: .env does not override, "
              "the caller's recipe (rec1) is used",
              rc == 0 and "greeting from hello\n" in so and "recipe %s/rec1" % PK in se, (so + se).strip())

        # ================= 3, 4, trust: live procs as kernels =================
        def start_live(name, mode, dst="/home/k", src=None):
            src = src or os.path.join(RW, name)
            os.makedirs(src, exist_ok=True)
            c = {k: v for k, v in live_pj.items() if k != "description"}
            c["ns"] = live_pj["ns"] + [{"type": "bind", "src": src, "dst": dst, "rw": True}]
            c["env"] = dict(live_pj["env"], KX_EXP=EXP, KX_MARKER=marker)
            c.update(name=name, argv=["/usr/bin/python3", os.path.join(EXP, "procs", "live_kernel.py"), mode], cwd=dst,
                     stderr=os.path.join(S, name + ".err"))
            err = D.ctl("start -json " + json.dumps(c, separators=(",", ":")))
            if err:
                raise SystemExit("start %s: %s" % (name, err))
            started.append(name)
            if not wait_file(os.path.join(src, ".aos", "ready")):
                raise SystemExit("%s not ready: %s" % (name, open(os.path.join(S, name + ".err")).read()))
            return src, D.host_pid(name)

        L1, P1 = start_live("live1", "boundary")
        L2, P2 = start_live("live2", "decider")
        L3, P3 = start_live("live3", "trust")
        envr = dict(env0, AOS_ROOT=R)
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", "/proc/%d/cwd" % P1, "-c", "hello; cat /proc/self/cgroup"],
                           env=envr)
        OUT["3a"] = so + se
        check("3a live proc, boundary: aos-run CMD --kernel /proc/<PID>/cwd starts CMD inside the proc's pack",
              rc == 0 and "p-live1-" in so, "rc %d: %s" % (rc, (so + se).strip()))
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", L1, "-c", "hello; cat /proc/self/cgroup; exit 4"], env=envr)
        OUT["3b"] = so + se
        check("3b live proc, boundary, K = the host folder behind its cwd: start -in, inside its pack, exit 4 back",
              rc == 4 and "greeting from hello" in so and re.search(r"/p-live1-\d+/p-kx-[^/]+/self", so),
              "rc %d: %s" % (rc, (so + se).strip()))
        # decoy: the proc's cwd in its sky has the same path as a different host folder
        same, real = os.path.join(S, "decoy-same"), os.path.join(RW, "decoy-real")
        write(same + "/.aos/kernel/exec", "#!/bin/sh\necho 'DECOY: the caller-side file at the same path ran'\n", 0o755)
        start_live("decoy", "boundary", dst=same, src=real)
        PD = D.host_pid("decoy")
        rc, so, se, _ = sh([AOS_EXEC, "/proc/%d/cwd/.aos/kernel/exec" % PD, "/bin/true"], env=envr)
        OUT["3c"] = so + se
        check("3c live proc: aos-exec /proc/<PID>/cwd/.aos/kernel/exec runs that proc's entry (not some other file)",
              "DECOY" not in so and rc == 0, "rc %d: %s" % (rc, (so + se).strip()))

        # ================= D. the daemon's own entries (11-30: the daemon serves .aos/kernel/exec and procs/<name>/.aos/kernel/exec) =================
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", R + "/procs/live1", "-c", "hello; cat /proc/self/cgroup; exit 4"],
                           env=env0)
        OUT["D1"] = so + se
        check("D1 daemon entry: aos-run CMD --kernel /proc/<PID>/cwd/procs/live1 starts CMD inside live1 (its pack's hello, "
              "cgroup under p-live1-N), exit 4 back; no AOS_ROOT needed",
              rc == 4 and "greeting from hello" in so and re.search(r"/p-live1-\d+/p-exec-[^/]+/self", so),
              "rc %d: %s" % (rc, (so + se).strip()))
        rc, so, se, _ = sh([AOS_RUN, "/nonexistent/prog", "--kernel", R], env=env0)
        rc2, so2, se2, _ = sh([AOS_RUN, "/usr/bin/true", "--kernel", R + "/procs/nosuch"], env=env0)
        check("D2 daemon entry: a refused start is exit 125 with the daemon's reason; a procs/<name> that is not there has no entry",
              rc == 125 and "StartFailed exec /nonexistent/prog" in se and rc2 == 2 and "is not a directory" in se2,
              "rc %d: %s\nrc %d: %s" % (rc, se.strip(), rc2, se2.strip()))
        p = subprocess.Popen([AOS_RUN, "/usr/bin/cat", "--kernel", R], env=env0, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        so, se = p.communicate("piped through\n", timeout=30)
        check("D3 daemon entry: stdin/stdout are the caller's own (cat gets the pipe and writes back to it)",
              p.returncode == 0 and so == "piped through\n", "rc %s: %r %r" % (p.returncode, so, se))

        def from_init(argv, n):
            req = os.path.join(KREQ, "run-%d.json" % n)
            write(req + ".tmp", json.dumps({"argv": argv}))
            os.rename(req + ".tmp", req)
            outp = os.path.join(KOUT, "run-%d.out" % n)
            if not wait_file(outp, 60):
                return None, "", "no answer from kinit"
            r = json.load(open(outp))
            return r["rc"], r["stdout"], r["stderr"]
        rc, so, se = from_init([AOS_RUN, "/bin/sh", "--kernel", "/aos", "-c", "echo fromInit; cat /proc/self/cgroup; exit 3"], 1)
        OUT["D4"] = "%s %s %s" % (rc, so, se)
        check("D4 daemon entry from the init: aos-run CMD --kernel /aos (its AOS_ROOT) starts a top-level proc, exit 3 back",
              rc == 3 and "fromInit" in so and re.search(r"/%s/p-exec-[^/]+/self" % re.escape(D.scope), so),
              "rc %s: %s" % (rc, (so + se).strip()))
        rc, so, se = from_init([AOS_RUN, "/bin/sh", "--kernel", "/aos/procs/live1", "-c", "hello; cat /proc/self/cgroup"], 2)
        OUT["D5"] = "%s %s %s" % (rc, so, se)
        check("D5 daemon entry from the init: aos-run CMD --kernel /aos/procs/live1 starts CMD inside live1",
              rc == 0 and "greeting from hello" in so and re.search(r"/p-live1-\d+/p-exec-", so),
              "rc %s: %s" % (rc, (so + se).strip()))

        seq = [["/usr/bin/echo", "one"], ["/usr/bin/echo", "two"], ["/usr/bin/rm", "-f", "/home/k/x"],
               ["/usr/bin/echo", "four"], ["/bin/sh", "-c", "cat /proc/self/cgroup; exit 3"]]
        got = []
        for c in seq:
            rc, so, se, _ = sh([AOS_RUN, c[0], "--kernel", L2] + c[1:], env=env0)
            got.append((rc, so.strip(), se.strip()))
        OUT["4"] = got
        check("4a live proc decides: yes -> output and exit code back",
              got[0][0] == 0 and got[0][1] == "one" and got[4][0] == 3 and re.search(r"/p-live2-\d+/self$", got[4][1]),
              "\n".join("rc %d: %s %s" % g for g in (got[0], got[4])))
        check("4b live proc decides: no -> exit 126 and the kernel's reason (every second request; deny list)",
              got[1][0] == 126 and "every second request" in got[1][2] and got[2][0] == 126 and "deny list" in got[2][2]
              and got[3][0] == 126, "\n".join("rc %d: %s %s" % g for g in got[1:4]))

        # ================= 5. from inside =================
        # 11-30: par is started with p5's pack.json as it is; its /.aos/kernel/exec is the pack's own --exec bind
        par = {k: v for k, v in p5_pj.items() if k != "description"}
        exec_binds = [e for e in p5_pj["ns"] if e.get("dst") == "/.aos/kernel/exec"]
        script = (
            "ls -A /.aos > /work/ls-aos 2>&1; "
            "ls /aos > /work/ls-ctl 2>&1; echo rc=$? >> /work/ls-ctl; "
            "/.aos/kernel/exec /bin/sh -c 'cat /proc/self/cgroup; echo started_by=$KX_STARTED_BY; hello; ls -A /.aos; exit 6' "
            "> /work/sib1.out 2>&1; echo $? > /work/sib1.rc; "
            "cat /.aos/decl/aos/description > /work/desc 2>&1; "
            "ls /.aos/pack/exec > /work/packexec 2>&1; echo rc=$? >> /work/packexec; "
            "( : > /.aos/kernel/exec ) > /work/rofs 2>&1; echo rc=$? >> /work/rofs; "
            "AOS_RUN_QUIET=1 %s /bin/sh --kernel / -c 'echo via-aos-run; exit 5' > /work/sib3.out 2>&1; "
            "echo $? > /work/sib3.rc; "
            "%s/root/.aos/kernel/exec /usr/bin/true > /work/c1.out 2>&1; echo $? > /work/c1.rc; "
            "echo done > /work/done; exec sleep 300" % (AOS_RUN, KERN))
        par.update(name="par", argv=["/bin/sh", "-c", script], cwd="/", stderr=os.path.join(S, "par.err"))
        err = D.ctl("start -json " + json.dumps(par, separators=(",", ":")))
        if err:
            raise SystemExit("start par: " + err)
        started.append("par")
        W = os.path.join(RW, "p5work")
        if not wait_file(os.path.join(W, "done"), 60):
            raise SystemExit("par did not finish its script")
        rd = lambda f: open(os.path.join(W, f)).read().strip()
        OUT["5"] = {f: rd(f) for f in sorted(os.listdir(W))}
        check("5a inside a pack proc: no ctl (/aos is not in its sky); /.aos holds decl, kernel, layers, pack",
              "No such file" in rd("ls-ctl") and rd("ls-aos").split() == ["decl", "kernel", "layers", "pack"],
              "ls /aos: %s\nls -A /.aos: %s" % (rd("ls-ctl"), rd("ls-aos").replace("\n", " ")))
        check("5b inside: /.aos/kernel/exec CMD starts a sibling through the init's socket: top-level, same pack, exit 6 back; "
              "/.aos/kernel/exec is the pack's own (pack build --exec entries/inside_exec.py), run.py adds no bind; "
              "the sibling has /.aos/kernel/exec too",
              rd("sib1.rc") == "6" and re.search(r"/%s/p-par\.s\d+-\d+/self" % re.escape(D.scope), rd("sib1.out"))
              and "started_by=par" in rd("sib1.out") and "greeting from hello" in rd("sib1.out")
              and len(exec_binds) == 1 and exec_binds[0].get("src") == INSIDE_EXEC and par["ns"] == p5_pj["ns"]
              and "decl\nkernel\nlayers\npack" in rd("sib1.out"),
              "rc %s: %s\npack.json binds at /.aos/kernel/exec: %s" % (rd("sib1.rc"), rd("sib1.out"), exec_binds))
        desc_out = open(PK + "/p5/.aos/decl/aos/description").read().strip()
        check("5c inside and outside are the same layout: /.aos/decl/aos/description reads the same as "
              "OUT/.aos/decl/aos/description; /.aos/kernel/exec is read-only; /.aos/pack has no exec (the in-sky entry "
              "is only /.aos/kernel/exec; until 11-30 run.py put a second one at /.aos/pack/exec)",
              rd("desc") == desc_out and desc_out and "Read-only file system" in rd("rofs")
              and "No such file" in rd("packexec"),
              "inside: %s\noutside: %s\n: > /.aos/kernel/exec: %s\nls /.aos/pack/exec: %s" % (
                  rd("desc"), desc_out, rd("rofs"), rd("packexec")))
        check("5d inside: aos-run CMD --kernel / (entry at /.aos/kernel/exec) works the same, exit 5 back",
              rd("sib3.rc") == "5" and "via-aos-run" in rd("sib3.out"), "rc %s: %s" % (rd("sib3.rc"), rd("sib3.out")))
        kid_script = ("ls -A /.aos | tr '\\n' ' '; echo; echo parent: $(ls -A /.aos/parent); "
                      "/.aos/parent/exec /bin/sh -c 'echo SIBLING1'; echo rc1=$?; "
                      "/.aos/kernel/exec /bin/sh -c 'echo SIBLING2'; echo rc2=$?; "
                      "/usr/bin/python3 %s /bin/sh -c 'echo SIBLING3'; echo rc3=$?; "
                      "cat /proc/self/cgroup" % INSIDE_EXEC)
        rc, so, se, _ = sh([PACK, "run", PK + "/kid", "--reuse", "--in", "par", "--name", "kid", "--", "/bin/sh", "-c",
                            kid_script], env=dict(env0, AOS_ROOT=R))
        OUT["5ef"] = so + se
        klog = [json.loads(l) for l in open(os.path.join(KOUT, "kinit.log")) if l.startswith("{")]
        kid_asks = [x for x in klog if x.get("asker") == "kid"]
        pline = re.search(r"^parent: (.*)$", so, re.M)
        ptoks = pline.group(1).split() if pline else []
        check("5e nested child (pack run --in par): there is no /.aos/parent/exec any more (/.aos/parent is only "
              "the parent's pack data); 11-29 this started a top-level proc with the parent's wider pack",
              "rc1=127" in so and "SIBLING1" not in so and "description" in ptoks and "exec" not in ptoks
              and "p-kid.s" not in so, (so + se).strip())
        check("5f nested child: /.aos/kernel/exec is the pack tool's no-exec cover (exit 126, its message); the init is not asked",
              "rc2=126" in so and "not offered here" in se and "SIBLING2" not in so
              and re.search(r"^decl kernel layers pack parent", so, re.M),
              (so + se).strip())
        check("5g nested child runs the entry program by its own path (a copy is in its sky): the init refuses, "
              "because the asker was started inside par's pack (exit 126); nothing started",
              "rc3=126" in so and "requests are taken only from top-level procs" in se and "SIBLING3" not in so
              and len(kid_asks) == 1 and not kid_asks[0]["ok"],
              "%s\nkinit log for kid: %s" % ((so + se).strip(), kid_asks))

        # ================= 6. not an executable =================
        k6 = os.path.join(EXP, "kernels")
        rc, so, se, _ = sh([AOS_RUN, "/usr/bin/echo", "--kernel", k6 + "/inst-format", "x"], env=env0)
        rcx, sox, sex, _ = sh([AOS_EXEC, k6 + "/inst-format/.aos/kernel/exec", "x"], env=env0)
        OUT["6a"] = [se, sex]
        check("6a not executable, format declared (aos-inst/1): aos-run prints the description and the format, exit 2",
              rc == 2 and "aos-inst/1" in se and "kernel inst-format:" in se and so == "",
              "aos-run: rc %d: %s\naos-exec alone: rc %d: %s" % (rc, se.strip(), rcx, sex.strip()))
        rc, so, se, _ = sh([AOS_RUN, "/usr/bin/echo", "--kernel", k6 + "/inst-undeclared", "x"], env=env0)
        check("6b not executable, nothing declared: aos-exec refuses (inst sheet), the kernel's description is not shown",
              rc == 1 and "inst sheets are not supported" in se and "kernel inst-undeclared" not in se, se.strip())
        rc, so, se, _ = sh([AOS_RUN, "/x", "--kernel", k6 + "/picker", "y"], env=env0)
        rc2, so2, se2, _ = sh([AOS_RUN, "/x", "--kernel", k6 + "/picker", "y"], env=dict(env0, AOS_ENTRY="detached"))
        check("6c JSON object without argv = one kernel, several ways to start; AOS_ENTRY (from the caller's env) picks",
              so.strip() == "picked _entry: /x y" and so2.strip() == "picked detached: /x y",
              "%s | AOS_ENTRY=detached: %s" % (so.strip(), so2.strip()))

        # ================= consequences =================
        check("K1a caller's sky: the root entry works outside (1b) but fails inside par (its daemon link points to "
              "/proc/<host PID>/cwd, not in that sky)",
              rd("c1.rc") == "125" and "no daemon" in rd("c1.out"), "inside par: rc %s: %s" % (rd("c1.rc"), rd("c1.out")))
        rc, so, se, _ = sh([AOS_EXEC, INSIDE_EXEC, "/usr/bin/true"], env=env0)
        rc2, so2, se2, _ = sh([AOS_RUN, "/bin/sh", "--kernel", PK + "/p5", "-c", "hello; ls -A /.aos"], env=env0)
        check("K1b caller's sky, the reverse: the pack's in-sky entry (the --exec file, /.aos/kernel/exec inside) fails outside "
              "(no /kreq/sock); outside, K=OUT has its own .aos/kernel/exec, a different file (pack run): aos-run --kernel OUT "
              "runs, and the private daemon leaves /.aos/kernel/exec out (nobody there to answer it)",
              rc == 125 and "/kreq/sock" in se and rc2 == 0 and "greeting from hello" in so2
              and so2.split()[-3:] == ["decl", "layers", "pack"] and "/.aos/kernel/exec left out" in se2
              and open(PK + "/p5/.aos/kernel/exec").read() != open(INSIDE_EXEC).read(),
              "aos-exec <the --exec file>: rc %d: %s\naos-run --kernel OUT: rc %d: %s%s" % (
                  rc, se.strip(), rc2, so2.strip(), ("\n" + se2.strip()) if se2.strip() else ""))
        rc, so, se, _ = sh([PACK, "run", PK + "/stack", "--", "/bin/sh", "-c",
                            "ls -A /.aos; ls /.aos/layers; cat /etc/kx-l1 /etc/kx-l2; /.aos/layers/l1/kernel/exec a; "
                            "/.aos/layers/l2/kernel/exec b; ls /.aos/kernel/exec; echo rc=$?; "
                            "AOS_RUN_QUIET=1 %s x --kernel /.aos/layers/l1; echo rc=$?; "
                            "%s x --kernel /; echo rc=$?" % (AOS_RUN, AOS_RUN)], env=env0)
        OUT["K2"] = so + se
        check("K2 stacking: each layer's .aos/kernel/exec is still reachable at /.aos/layers/<name>/kernel/exec and is never made "
              "/.aos/kernel/exec (pack build says so); /.aos holds decl, layers, pack; aos-run --kernel /.aos/layers/l1 "
              "and --kernel / find no entry",
              "entry of layer l1 ran: a" in so and "entry of layer l2 ran: b" in so and so.count("rc=2") == 3
              and "has no entry" in se and so.split()[:3] == ["decl", "layers", "pack"]
              and "it stays at /.aos/layers/l1/kernel/exec" in BUILD_OUT["stack"]
              and "it stays at /.aos/layers/l2/kernel/exec" in BUILD_OUT["stack"], (so + se).strip())
        rc2, so2, se2, _ = sh([AOS_RUN, "/bin/sh", "--kernel", PK + "/stack", "-c", "cat /etc/kx-l1 /etc/kx-l2"], env=env0)
        check("K2b stacking, outside: the pack folder made from l1+l2 has .aos/kernel/exec, the pack's own (pack run), not a "
              "layer's: aos-run --kernel STACK runs CMD with both layers (until 11-30 there was no .aos/exec, as the entry was called then)",
              rc2 == 0 and "the l1 layer was here" in so2 and "the l2 layer was here" in so2
              and "entry of layer" not in so2 + se2 and "written by pack build" in open(PK + "/stack/.aos/kernel/exec").read(),
              "rc %d: %s%s" % (rc2, so2.strip(), ("\n" + se2.strip()) if se2.strip() else ""))

        # ================= N. the direct forms the pack tool gives since 11-30 =================
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", PK + "/rec1", "-c", "hello; ls -A /.aos; exit 9"], env=env0)
        OUT["N1"] = so + se
        check("N1 aos-run CMD --kernel OUT with nothing added by the experiment: OUT/.aos/kernel/exec is the one pack build "
              "wrote (pack run, private daemon), exit 9 back",
              rc == 9 and "greeting from hello" in so and so.split()[-3:] == ["decl", "layers", "pack"]
              and "written by pack build" in open(PK + "/rec1/.aos/kernel/exec").read(),
              "rc %d: %s%s" % (rc, so.strip(), ("\n" + se.strip()) if se.strip() else ""))
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", PK + "/p5", "-c",
                            "ls -A /.aos | tr '\\n' ' '; echo; cat /proc/self/cgroup; "
                            "AOS_RUN_QUIET=1 %s /bin/sh --kernel / -c 'cat /proc/self/cgroup; echo started_by=$KX_STARTED_BY; "
                            "exit 8'; echo inner_rc=$?" % AOS_RUN], env=dict(env0, AOS_ROOT=R))
        OUT["N2"] = so + se
        m = re.search(r"/p-(pack-\d+)-\d+/self", so)
        check("N2 outside in, both entries from the pack tool: AOS_ROOT=R aos-run CMD --kernel OUT (pack run --reuse) "
              "gives a proc with /.aos/kernel/exec; in it aos-run CMD --kernel / starts a top-level sibling with the same "
              "pack through the init, exit 8 back",
              rc == 0 and so.startswith("decl kernel layers pack") and m and "inner_rc=8" in so
              and "started_by=%s" % m.group(1) in so
              and re.search(r"/%s/p-%s\.s\d+-\d+/self" % (re.escape(D.scope), re.escape(m.group(1))), so),
              "rc %d: %s%s" % (rc, so.strip(), ("\n" + se.strip()) if se.strip() else ""))
        rc, so, se, _ = sh([AOS_RUN, "/usr/bin/true", "--kernel", L3], env=env0)
        OUT["K3"] = so + se
        check("K3 trust: an entry written by a sandboxed proc runs as the caller, outside the sandbox",
              rc == 0 and "entry runs as: %d" % os.getuid() in so and "outside path visible: yes" in so
              and "it was: no" in so, (so + se).strip())
        rc, so, se, _ = sh([AOS_RUN, "/usr/bin/true", "--kernel", "/proc/%d/cwd" % P3], env=env0)
        rc2, so2, se2, _ = sh([AOS_RUN, "/usr/bin/true", "--kernel", L3], env=env0)
        check("K3b trust reminder: aos-run prints one line for K under /proc/ (not for the same folder given by its host path)",
              se.count("aos-run: note:") == 1 and "aos-run: note" not in se2, "/proc K: %s\nhost K: %s" % (
                  se.strip(), se2.strip() or "(nothing)"))

        # ================= cost =================
        n = a.n
        cost = {}

        def med(xs):
            xs = [x for x in xs if x is not None]
            return round(statistics.median(xs), 2) if xs else None

        def one_ctl():
            name = "bench-%d" % time.monotonic_ns()
            cfg = {"ns": sky, "name": name, "argv": [STAMP], "cwd": "/", "stdout": os.path.join(S, name + ".out")}
            evfd = os.open(os.path.join(R, "events"), os.O_RDONLY)
            line = "start -json " + json.dumps(cfg, separators=(",", ":"))
            t0 = time.monotonic_ns()
            D.ctl(line)
            buf = b""
            while not re.search(rb"exit %s pid" % name.encode(), buf):
                buf += os.read(evfd, 65536)
            os.close(evfd)
            st = stamp_of(open(os.path.join(S, name + ".out")).read())
            D.ctl("forget -k " + name)
            os.unlink(os.path.join(S, name + ".out"))
            return (st - t0) / 1e6 if st else None

        def one(argv, env):
            t0 = time.monotonic_ns()
            r = subprocess.run(argv, capture_output=True, text=True, env=env, timeout=60)
            st = stamp_of(r.stdout)
            return ((st - t0) / 1e6 if st else None), (time.monotonic_ns() - t0) / 1e6

        tfile = os.path.join(S, "t.txt")
        SK = os.path.join(KERN, "stampk")
        write(SK + "/.aos/kernel/exec", json.dumps([STAMP]) + "\n")   # argv-array entry that is the command itself
        runs = {
            "STAMP alone (subprocess start)": ([STAMP], env0),
            "aos-exec SK/.aos/kernel/exec x (entry = [STAMP], no daemon)": ([AOS_EXEC, SK + "/.aos/kernel/exec", "x"], env0),
            "aos-run x --kernel SK (entry = [STAMP], no daemon)": ([AOS_RUN, "x", "--kernel", SK], env0),
            "ctl start -json (run.py writes ctl itself)": None,
            "aos-exec ROOT/.aos/kernel/exec STAMP": ([AOS_EXEC, ROOT + "/.aos/kernel/exec", STAMP], env0),
            "aos-run STAMP --kernel ROOT": ([AOS_RUN, STAMP, "--kernel", ROOT], dict(env0, KEXEC_T_FILE=tfile)),
            "aos-run STAMP --kernel LIVE1 (start -in)": ([AOS_RUN, STAMP, "--kernel", L1], envr),
            "aos-exec R/.aos/kernel/exec STAMP (daemon's own entry)": ([AOS_EXEC, R + "/.aos/kernel/exec", STAMP], env0),
            "aos-run STAMP --kernel R (daemon's own entry)": ([AOS_RUN, STAMP, "--kernel", R], env0),
            "aos-run STAMP --kernel R/procs/live1 (daemon's own entry, start -in)": ([AOS_RUN, STAMP, "--kernel", R + "/procs/live1"],
                                                                                    env0),
            "pack run REC1 -- STAMP (private daemon)": ([PACK, "run", PK + "/rec1", "--", STAMP], env0),
            "aos-run STAMP --kernel REC1 (entry = the pack's OUT/.aos/kernel/exec)": ([AOS_RUN, STAMP, "--kernel", PK + "/rec1"], env0),
            "pack run REC1 --reuse -- STAMP (root daemon)": ([PACK, "run", PK + "/rec1", "--reuse", "--", STAMP],
                                                            dict(env0, AOS_ROOT=R)),
            "aos-run STAMP --kernel REC1, AOS_ROOT set (pack run --reuse)": ([AOS_RUN, STAMP, "--kernel", PK + "/rec1"], envr),
        }
        for k, v in runs.items():
            xs, ws = [], []
            for i in range(n):
                if v is None:
                    xs.append(one_ctl())
                else:
                    x, w = one(*v)
                    xs.append(x)
                    ws.append(w)
            cost[k] = {"to_exec_ms_median": med(xs), "wall_ms_median": med(ws) if ws else None,
                       "ok": sum(1 for x in xs if x is not None), "n": n}
            print("cost %-62s to exec %8s ms   whole call %8s ms   (%d/%d)" % (
                k, cost[k]["to_exec_ms_median"], cost[k]["wall_ms_median"], cost[k]["ok"], n))
        # where the time goes in aos-run --kernel ROOT: python start of aos-run + aos-exec + python start of the entry
        t_writes = [int(l.split()[1]) for l in open(tfile)] if os.path.exists(tfile) else []
        xs = []
        for i in range(n):
            t0 = time.monotonic_ns()
            subprocess.run([AOS_RUN, STAMP, "--kernel", ROOT], capture_output=True, env=dict(env0, KEXEC_T_FILE=tfile + "2"))
            xs.append(t0)
        tw = [int(l.split()[1]) for l in open(tfile + "2")]
        cost["aos-run --kernel ROOT: call -> entry writes ctl"] = {"to_exec_ms_median": med(
            [(b - a_) / 1e6 for a_, b in zip(xs, tw)]), "n": n}
        print("cost %-62s %8s ms" % ("aos-run --kernel ROOT: call -> entry writes ctl",
                                      cost["aos-run --kernel ROOT: call -> entry writes ctl"]["to_exec_ms_median"]))
        OUT["cost"] = cost
        ok_all = all(c.get("ok", n) == n for c in cost.values())
        check("cost: every measured call reached the command (%d each)" % n, ok_all,
              ", ".join("%s %s/%s" % (k.split(" (")[0], c.get("ok"), c.get("n")) for k, c in cost.items() if "ok" in c))
    finally:
        for nm in reversed(started):
            D.ctl("kill %s KILL" % nm)
        time.sleep(0.2)
        for nm in reversed(started):
            D.ctl("forget -k %s" % nm)
        rc = D.stop()
        print("daemon stopped (rc %s)" % rc)

    time.sleep(0.5)
    post = residue(S)
    new_scopes = [s for s in post[2] if s not in pre[2]]
    check("residue: no process naming this run, no mount, no new aos-daemon scope left",
          not post[0] and not post[1] and not new_scopes,
          "procs %s; mounts %d; new scopes %s" % (post[0], len(post[1]), new_scopes))
    os.makedirs(os.path.join(EXP, "results"), exist_ok=True)
    with open(os.path.join(EXP, "results", "run.json"), "w") as f:
        json.dump({"checks": RESULTS, "outputs": OUT, "scratch": S, "kernel": os.uname().release},
                  f, indent=1, ensure_ascii=False, default=str)
    if not a.keep:
        shutil.rmtree(S, ignore_errors=True)
    np = sum(1 for r in RESULTS if r["ok"])
    print("%d passed, %d failed" % (np, len(RESULTS) - np))
    return 0 if np == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
