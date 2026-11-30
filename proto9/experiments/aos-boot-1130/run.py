#!/usr/bin/env python3
"""run.py: checks that "aos-boot root/" is just "aos-exec root/" (boot the root kernel = run the root recipe's entry), then aos-run against it; prints PASS/FAIL per check and a SUMMARY line."""
# python3 run.py [--n 20] [--boots 5]
# Uses the existing programs unchanged: proto9/cpp/aos-exec (build/bin/aos-exec), proto9/cpp/aos-daemon (build/bin),
# proto9/experiments/kernel-exec-1129/aos-run. Every daemon here is started by this script (through aos-exec root/)
# and stopped by the PID of the process that started it; the long-running daemons of the machine are never touched.
# Temporary files: $TMPDIR (default ~/.aos/scratch/aos-boot-1130) / run-XXXX, removed at the end. Writes nothing in the repo.

import argparse
import os
import pty
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import termios
import fcntl
import time

EXP = os.path.dirname(os.path.abspath(__file__))
P9 = os.path.normpath(os.path.join(EXP, "..", ".."))
ROOT = os.path.join(EXP, "root")
AOS_EXEC = os.path.join(P9, "cpp", "aos-exec", "build", "bin", "aos-exec")
DAEMON = os.path.join(P9, "cpp", "aos-daemon", "build", "bin", "aos-daemon")
AOS_RUN = os.path.join(P9, "experiments", "kernel-exec-1129", "aos-run")
SCR_DEFAULT = os.path.expanduser("~/.aos/scratch/aos-boot-1130")
CG_APP = "/sys/fs/cgroup/user.slice/user-%d.slice/user@%d.service/app.slice" % (os.getuid(), os.getuid())
LINE = re.compile(r"^export AOS_ROOT=(/proc/(\d+)/cwd)$")

RESULTS = []
LAUNCHERS = set()     # PIDs of the processes that started a daemon (aos-exec exec'd into aos-daemon, same PID)


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, ("\n     " + detail.replace("\n", "\n     ")) if detail else ""))
    sys.stdout.flush()


def env0(**kw):
    e = {k: v for k, v in os.environ.items() if not k.startswith("AOS_")}
    e.update(kw)
    return e


def sh(argv, env=None, timeout=30, **kw):
    t0 = time.monotonic_ns()
    r = subprocess.run(argv, capture_output=True, text=True, env=env or env0(), timeout=timeout, **kw)
    return r.returncode, r.stdout, r.stderr, (time.monotonic_ns() - t0) / 1e6


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:   # a zombie still answers kill(0)
        return open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


def ppid_of(pid):
    try:
        return int(open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[1])
    except (OSError, IndexError, ValueError):
        return None


def wait_gone(pids, t=5.0):
    end = time.monotonic() + t
    while time.monotonic() < end:
        if not any(alive(p) for p in pids):
            return True
        time.sleep(0.02)
    return not any(alive(p) for p in pids)


def wait_line(path, t=10.0):
    end = time.monotonic() + t
    while time.monotonic() < end:
        try:
            first = open(path).readline()
            if first.endswith("\n"):
                return first.rstrip("\n")
        except OSError:
            pass
        time.sleep(0.0005)
    return None


def stop(pid):
    """stop a daemon we started: SIGTERM to its launcher (it forwards to the daemon), SIGKILL after 10 s"""
    if not alive(pid):
        return True
    os.kill(pid, signal.SIGTERM)
    if wait_gone([pid], 10):
        return True
    os.kill(pid, signal.SIGKILL)
    return wait_gone([pid], 5)


class Boot:
    """aos-exec root/ in the background, stdout to a file; the export line is read from the file (see the README:
    reading it from a pipe until EOF never ends, the daemon keeps its stdout open)"""

    def __init__(self, S, tag, argv=None):
        self.out, self.log = os.path.join(S, tag + ".out"), os.path.join(S, tag + ".log")
        self.t0 = time.monotonic_ns()
        self.p = subprocess.Popen(argv or [AOS_EXEC, ROOT + "/"], stdout=open(self.out, "w"),
                                  stderr=open(self.log, "w"), stdin=subprocess.DEVNULL, env=env0(), cwd=S)
        LAUNCHERS.add(self.p.pid)
        self.line = wait_line(self.out)
        self.ms = (time.monotonic_ns() - self.t0) / 1e6
        m = LINE.match(self.line or "")
        self.root, self.dpid = (m.group(1), int(m.group(2))) if m else (None, None)

    def stop(self):
        stop(self.p.pid)
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            pass
        return self.p.returncode

    def logtext(self):
        return open(self.log).read().strip()


def residue(S):
    procs = []
    for p in os.listdir("/proc"):
        if not p.isdigit() or int(p) == os.getpid():
            continue
        try:
            cmd = open("/proc/%s/cmdline" % p, "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if (S in cmd or "aos-boot-1130" in cmd) and "run.py" not in cmd:
            procs.append("%s %s" % (p, cmd[:120]))
    still = sorted(p for p in LAUNCHERS if alive(p))
    try:
        scopes = sorted(x for x in os.listdir(CG_APP) if x in {"aos-daemon-%d.scope" % p for p in LAUNCHERS})
    except OSError:
        scopes = []
    return procs, still, scopes


def pty_shell(S, script_lines, t=10.0):
    """an interactive bash on a new pty (its controlling terminal); types the lines; returns (master fd, pid)"""
    m, s = pty.openpty()

    def setup():
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)
    p = subprocess.Popen(["bash", "--norc", "--noprofile", "-i"], stdin=s, stdout=s, stderr=s, preexec_fn=setup,
                         env=env0(PS1="$ ", HISTFILE="/dev/null"), cwd=S)
    os.close(s)
    for l in script_lines:
        os.write(m, (l + "\n").encode())
    return m, p


def drain(fd):
    out = b""
    try:
        while True:
            import select
            r, _, _ = select.select([fd], [], [], 0.05)
            if not r:
                break
            b = os.read(fd, 65536)
            if not b:
                break
            out += b
    except OSError:
        pass
    return out.decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20, help="aos-run calls per cost measurement")
    ap.add_argument("--boots", type=int, default=5, help="boots per boot-time measurement")
    a = ap.parse_args()
    for need in (AOS_EXEC, DAEMON, DAEMON + "-entry", AOS_RUN):
        if not os.access(need, os.X_OK):
            raise SystemExit("missing %s (run make in its folder)" % need)
    base = os.environ.get("TMPDIR") or SCR_DEFAULT
    os.makedirs(base, exist_ok=True)
    S = tempfile.mkdtemp(prefix="run-", dir=base)
    print("scratch %s" % S)
    E = env0(TMPDIR=S)
    R = None
    try:
        # ---------------- the recipe folder ----------------
        files = sorted(os.path.relpath(os.path.join(d, f), ROOT) for d, _, fs in os.walk(ROOT) for f in fs)
        lines = sum(len(open(os.path.join(ROOT, f)).read().splitlines()) for f in files)
        check("L1 root/ has the kernel layout: .aos/exec, .aos/interfaces/aos/description, .aos/interfaces/aos/exec/format",
              all(os.path.isfile(os.path.join(ROOT, f)) for f in
                  (".aos/exec", ".aos/interfaces/aos/description", ".aos/interfaces/aos/exec/format")),
              "files: %s (%d lines in all)" % (", ".join(files), lines))

        # ---------------- B: boot = aos-exec root/ ----------------
        B = Boot(S, "boot")
        R = B.root
        check("B1 aos-exec root/ boots: the first line on stdout is export AOS_ROOT=/proc/<PID>/cwd (%.1f ms)" % B.ms,
              R is not None and os.path.exists(os.path.join(R, "ctl")) and os.path.exists(os.path.join(R, ".aos", "exec")),
              "line %r\nlog: %s" % (B.line, B.logtext()))
        if R is None:
            raise SystemExit("no daemon; stopping")
        # the daemon prints the line first and starts init after it: init may still be "starting" when the line arrives
        st0 = re.search(r"^init_state: (\S+)", open(os.path.join(R, "status")).read(), re.M).group(1)
        end = time.monotonic() + 5
        while time.monotonic() < end:
            st = open(os.path.join(R, "status")).read()
            if "init_state: alive" in st:
                break
            time.sleep(0.001)
        init_ms = (time.monotonic_ns() - B.t0) / 1e6
        check("B2 foreground: aos-exec's PID is the daemon's launcher (aos-exec exec'd aos-daemon), the daemon is its child; "
              "init is up",
              ppid_of(B.dpid) == B.p.pid and "init_state: alive" in st and os.listdir(os.path.join(R, "procs")) == ["init"],
              "aos-exec pid %d, daemon pid %d (ppid %s), procs %s; init_state when the line came: %s, alive at %.1f ms" % (
                  B.p.pid, B.dpid, ppid_of(B.dpid), os.listdir(os.path.join(R, "procs")), st0, init_ms))
        cmdl = open("/proc/%d/cmdline" % B.p.pid, "rb").read().split(b"\0")
        check("B3 what aos-exec ran: root/_entry (\".aos/exec\") -> root/.aos/exec (JSON argv) = aos-daemon ../daemon.json, "
              "cwd root/.aos",
              cmdl[0].endswith(b"/aos-daemon") and cmdl[1].endswith(b"/root/.aos/../daemon.json") and
              os.readlink("/proc/%d/cwd" % B.p.pid) == os.path.join(ROOT, ".aos"),
              "launcher cmdline %s; cwd %s" % ([c.decode() for c in cmdl if c], os.readlink("/proc/%d/cwd" % B.p.pid)))

        # ---------------- K: aos-run against the live root ----------------
        rc, so, se, _ = sh([AOS_RUN, "/bin/sh", "--kernel", R, "-c", "echo hi; cat /proc/self/cgroup; exit 7"], env=E)
        cg = re.search(r"0::(\S+)", so)
        check("K1 aos-run /bin/sh --kernel $AOS_ROOT: a top-level proc of that daemon, output and exit 7 back",
              rc == 7 and so.startswith("hi\n") and cg and
              re.search(r"/aos-daemon-%d\.scope/p-exec-[^/]+/self$" % B.p.pid, cg.group(1)),
              "rc %d: %s" % (rc, (so + se).strip()))
        rc, so, se, _ = sh([AOS_RUN, "/usr/bin/true", "--kernel", R], env=E)
        check("K2 aos-run /usr/bin/true --kernel $AOS_ROOT: exit 0", rc == 0, "rc %d %s" % (rc, (so + se).strip()))
        rc, so, se, _ = sh([AOS_RUN, "/usr/bin/sh", "--kernel", R + "/procs/init", "-c",
                            "cat /proc/self/cgroup; ls -d /aos 2>&1; exit 4"], env=E)
        cg = re.search(r"0::(\S+)", so)
        check("K3 aos-run CMD --kernel $AOS_ROOT/procs/init: started inside init's pack (start -in), no /aos, exit 4 back",
              rc == 4 and cg and re.search(r"/p-init-\d+/p-exec-[^/]+/self$", cg.group(1)) and "No such file" in so,
              "rc %d: %s" % (rc, (so + se).strip()))
        names = sorted(os.listdir(os.path.join(R, "procs")))
        check("K4 after the calls only init is left in procs/ (the entry forgets what it started)", names == ["init"],
              "procs %s" % names)

        # ---------------- C: cost ----------------
        ws = []
        for i in range(a.n):
            rc, _, _, ms = sh([AOS_RUN, "/usr/bin/true", "--kernel", R], env=E)
            if rc == 0:
                ws.append(ms)
        ws2 = []
        for i in range(a.n):
            rc, _, _, ms = sh([R + "/.aos/exec", "/usr/bin/true"], env=E)
            if rc == 0:
                ws2.append(ms)
        print("cost aos-run /usr/bin/true --kernel $AOS_ROOT: median %.2f ms (min %.2f, max %.2f, %d/%d)" % (
            statistics.median(ws), min(ws), max(ws), len(ws), a.n))
        print("cost $AOS_ROOT/.aos/exec /usr/bin/true (no aos-run): median %.2f ms (%d/%d)" % (
            statistics.median(ws2), len(ws2), a.n))
        rc = B.stop()
        gone = wait_gone([B.p.pid, B.dpid])
        check("B4 SIGTERM to aos-exec's PID (= the launcher) stops the daemon and init; exit 0",
              rc == 0 and gone and not os.path.exists(R + "/ctl"), "rc %s" % rc)

        boots, direct = [], []
        for i in range(a.boots):
            b = Boot(S, "t%d" % i)
            if b.root:
                boots.append(b.ms)
            b.stop()
            b = Boot(S, "d%d" % i, argv=[DAEMON, os.path.join(ROOT, "daemon.json")])
            if b.root:
                direct.append(b.ms)
            b.stop()
        print("cost aos-exec root/ -> export line: median %.1f ms (min %.1f, max %.1f, %d/%d)" % (
            statistics.median(boots), min(boots), max(boots), len(boots), a.boots))
        print("cost aos-daemon root/daemon.json -> export line (no aos-exec): median %.1f ms (%d/%d)" % (
            statistics.median(direct), len(direct), a.boots))
        check("C1 every measured call and boot worked (%d aos-run, %d .aos/exec, %d+%d boots)" % (a.n, a.n, a.boots, a.boots),
              len(ws) == a.n and len(ws2) == a.n and len(boots) == a.boots and len(direct) == a.boots)

        # ---------------- R: the recipe as a --kernel ----------------
        rc, so, se, _ = sh([AOS_RUN, "/usr/bin/true", "--kernel", ROOT], env=E, timeout=15)
        check("R1 aos-run /usr/bin/true --kernel root/ (the recipe): the same call boots instead; the daemon refuses CMD as a "
              "second config file, exit 2, nothing left running",
              rc == 2 and "only one daemon config file" in se, "rc %d: %s" % (rc, (so + se).strip()))
        B2 = Boot(S, "flags", argv=[AOS_EXEC, ROOT + "/", "--cgroup", "off"])
        st = open(os.path.join(B2.root, "status")).read() if B2.root else ""
        check("R2 arguments after root/ go to the daemon as its flags: aos-exec root/ --cgroup off boots with cgroup off",
              B2.root and re.search(r"^cgroup: off", st, re.M), (re.search(r"^cgroup: .*$", st, re.M) or [""])[0])
        B2.stop()
        B3, B4 = Boot(S, "twice-1"), Boot(S, "twice-2")
        check("R3 booting twice gives two independent root kernels (two daemons, two AOS_ROOT)",
              B3.root and B4.root and B3.dpid != B4.dpid, "%s, %s" % (B3.root, B4.root))
        B3.stop(), B4.stop()
        b = Boot(S, "direct-entry", argv=[AOS_EXEC, ROOT + "/.aos/exec"])
        check("R4 aos-exec root/.aos/exec (the kernel entry itself, no _entry) boots the same way", b.root is not None,
              "line %r" % b.line)
        b.stop()

        # ---------------- G: how the caller gets the line, what happens when its shell goes away ----------------
        p = subprocess.Popen(["bash", "-c", 'eval "$("$0" "$1" 2>/dev/null | head -n 1)"; echo "got $AOS_ROOT"',
                              AOS_EXEC, ROOT + "/"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             start_new_session=True, env=E, cwd=S)
        try:
            so, _ = p.communicate(timeout=3)
            hung = False
        except subprocess.TimeoutExpired:
            hung = True
        os.killpg(p.pid, signal.SIGTERM)
        try:
            so, _ = p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            so, _ = p.communicate(timeout=5)
        check("G1 eval \"$(aos-exec root/ | head -n 1)\" does not return while the daemon runs (it keeps stdout open); "
              "stopped by SIGTERM to that process group",
              hung, "after 3 s still waiting: %s; output after SIGTERM: %r" % (hung, so.strip()))
        script = ('exec 3< <("$0" "$1" 2>"$2"); read -r l <&3; eval "$l"; echo "got $AOS_ROOT"; '
                  '"$3" /usr/bin/true --kernel "$AOS_ROOT"; echo "rc=$?"; kill "$!"; wait "$!"; echo "boot rc=$?"')
        rc, so, se, ms = sh(["bash", "-c", script, AOS_EXEC, ROOT + "/", os.path.join(S, "ps.log"), AOS_RUN], env=E, cwd=S)
        check("G2 bash process substitution reads just the line: exec 3< <(aos-exec root/); read -r l <&3; eval \"$l\" "
              "works; kill $! stops it (%.0f ms in all)" % ms,
              rc == 0 and re.search(r"^got /proc/\d+/cwd$", so, re.M) and "rc=0" in so and "boot rc=0" in so,
              "rc %d: %s" % (rc, (so + se).strip()))
        # an interactive shell on a pty: a background job, and one started with setsid -f; then the terminal goes away
        f1, f2 = os.path.join(S, "job.out"), os.path.join(S, "setsid.out")
        m, sp = pty_shell(S, ['"%s" "%s/" > "%s" 2> job.log &' % (AOS_EXEC, ROOT, f1),
                              'setsid -f "%s" "%s/" > "%s" 2> setsid.log' % (AOS_EXEC, ROOT, f2)])
        l1, l2 = wait_line(f1), wait_line(f2)
        d1 = int(LINE.match(l1).group(2)) if l1 and LINE.match(l1) else None
        d2 = int(LINE.match(l2).group(2)) if l2 and LINE.match(l2) else None
        la1, la2 = ppid_of(d1) if d1 else None, ppid_of(d2) if d2 else None
        LAUNCHERS.update(x for x in (la1, la2) if x)
        typed = drain(m)
        os.close(m)          # hang up the terminal: the kernel sends SIGHUP to bash, bash sends SIGHUP to its jobs
        try:
            sp.wait(5)
        except subprocess.TimeoutExpired:
            sp.kill()
            sp.wait(5)
        g1 = d1 is not None and wait_gone([d1, la1], 5)
        time.sleep(0.5)
        g2 = d2 is not None and alive(d2) and os.path.exists("/proc/%d/cwd/ctl" % d2)
        rc2, so2, se2, _ = sh([AOS_RUN, "/usr/bin/true", "--kernel", "/proc/%d/cwd" % d2], env=E) if g2 else (None, "", "", 0)
        check("G3 terminal closed: the daemon started as a background job of the interactive shell is gone (SIGHUP)",
              g1, "daemon %s, launcher %s; log: %s" % (d1, la1, open(os.path.join(S, "job.log")).read().strip()[-300:]))
        check("G4 terminal closed: the daemon started with setsid -f is still there and aos-run against it works "
              "(background mode with what exists)",
              g2 and rc2 == 0, "daemon %s, launcher %s, aos-run rc %s %s" % (d2, la2, rc2, (so2 + se2).strip()))
        if la2:
            stop(la2)
        check("G5 the setsid -f daemon stops by SIGTERM to its launcher (the PPID of the PID in the export line)",
              d2 is not None and wait_gone([d2, la2]), "")
        if not (g1 and g2):
            print("     pty said: %r" % typed[-400:])
    finally:
        for pid in list(LAUNCHERS):
            stop(pid)
        time.sleep(0.3)
        procs, still, scopes = residue(S)
        check("residue: no process naming this run or root/, no launcher alive, no scope of ours left",
              not procs and not still and not scopes, "procs %s; launchers %s; scopes %s" % (procs, still, scopes))
        shutil.rmtree(S, ignore_errors=True)
    np = sum(1 for _, ok in RESULTS if ok)
    print("SUMMARY %d passed, %d failed (%d checks)" % (np, len(RESULTS) - np, len(RESULTS)))
    return 0 if np == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
