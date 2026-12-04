# tests/lib.py: helpers for the tests -- temp dir, start kernels, wait for conditions, record results, clean up (marked processes, cgroups, temp dir).
import os, shutil, signal, subprocess, sys, tempfile, time, uuid

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALL = os.path.join(HERE, "aos-call")
KERNEL = os.path.join(HERE, "aos-kernel")
SAMPLES = os.path.join(HERE, "samples")
MARK = f"kernel-first-test-{uuid.uuid4().hex[:8]}"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("AOS_")}   # no outside AOS_* leaks in
ENV["AOS_TEST_MARK"] = MARK              # every process a test starts carries this; cleanup finds them by it
T = tempfile.mkdtemp(prefix="kernel-first-")
results = []
kernels = []
with open("/proc/self/cgroup") as f:
    CG = "/sys/fs/cgroup" + next(l[3:].strip() for l in f if l.startswith("0::"))
if not (os.access(CG, os.W_OK) and os.access(f"{CG}/cgroup.procs", os.W_OK)):
    shutil.rmtree(T)
    raise SystemExit(f"no writable cgroup v2 at {CG}: these tests need one (the kernel fences with it)")


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail != "" else ""), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


def wait_until(cond, timeout=5.0, step=0.001):
    """wait for cond(); return how many ms it took, None on timeout."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if cond():
            return (time.monotonic() - t0) * 1000
        time.sleep(step)
    return None


def gone(path):
    return lambda: not os.path.lexists(path)


def start_kernel(K, preexec_fn=None):
    log = open(f"{K}.log", "w")
    p = subprocess.Popen([KERNEL, K], stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         env=ENV, start_new_session=True, preexec_fn=preexec_fn)
    kernels.append(p)
    if wait_until(lambda: os.path.exists(f"{K}/.sock")) is None:
        raise SystemExit(f"kernel {K} did not come up: {klog(K)}")
    return p


def klog(K):
    with open(f"{K}.log") as f:
        return f.read()


def run(argv, input="", timeout=20):
    return subprocess.run(argv, input=input, capture_output=True, text=True, env=ENV, timeout=timeout)


def bg(argv, out=None, **kw):
    return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out or subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, env=ENV, **kw)


def ctl(K, *words):
    """call K/procs_ctl <words>; returns the CompletedProcess (returncode, stderr)."""
    return run([f"{K}/procs_ctl", *words])


def roster(K):
    return sorted(os.listdir(f"{K}/procs"))


def alive(folder):
    """how a reader judges a cell: .aos/proc leads into a process and it is not a zombie."""
    try:
        with open(f"{folder}/.aos/proc/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
    except (OSError, IndexError):
        return False


def pid_alive(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
    except (OSError, IndexError):
        return False


def pid_of(folder):
    return int(os.path.basename(os.readlink(f"{folder}/.aos/proc")))


def helpers(path):
    """PIDs a samples/worker printed ("helpers: A B") into the file at path."""
    wait_until(lambda: os.path.exists(path) and open(path).read().startswith("helpers:")
               and open(path).read().endswith("\n"))
    return [int(x) for x in open(path).read().split("helpers:")[1].split()]


def cgroups(pid):
    """cgroup dirs a kernel with this PID made under the test's cgroup (and everything below them)."""
    return [d for top in os.listdir(CG) if top.startswith(f"aos-{pid}-")
            for d, _, _ in os.walk(f"{CG}/{top}")]


def marked_pids():
    out = []
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                with open(f"/proc/{d}/environ", "rb") as f:
                    if MARK.encode() in f.read():
                        out.append(int(d))
            except OSError:
                pass
    return out


def drop_cgroups(prefix="aos-"):
    """kill and remove leftover cgroups under the test's cgroup whose names start with prefix (deepest first)."""
    for top in [t for t in os.listdir(CG) if t.startswith(prefix)]:
        try:
            with open(f"{CG}/{top}/cgroup.kill", "w") as f:
                f.write("1")
        except OSError:
            pass
        wait_until(lambda: "populated 0" in open(f"{CG}/{top}/cgroup.events").read(), timeout=2)
        for d, _, _ in os.walk(f"{CG}/{top}", topdown=False):
            os.chmod(d, 0o755)
            os.rmdir(d)


def cleanup():
    """kill every marked process left (should be only what tests left on purpose), remove leftover cgroups
    of our kernels and the temp dir, then check nothing is left."""
    left = marked_pids()
    for pid in left:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    for p in kernels:
        p.wait()
    wait_until(lambda: not marked_pids(), timeout=3)
    n = sum(len(cgroups(p.pid)) for p in kernels)
    for p in kernels:
        drop_cgroups(f"aos-{p.pid}-")
    drop_cgroups(f"aos-test-{os.getpid()}-")
    shutil.rmtree(T, ignore_errors=True)
    section("cleanup")
    check(f"killed {len(left)} marked processes left over (on purpose); none remain", not marked_pids())
    check(f"removed {n} cgroup dirs left by kernels that were kill -9'd (on purpose); none of ours remain",
          not any(cgroups(p.pid) for p in kernels) and not os.path.exists(f"{CG}/aos-test-{os.getpid()}-ro"))
    check("temp dir removed", not os.path.exists(T))


def finish():
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results)} checks, {len(results) - len(bad)} passed, {len(bad)} failed" + (f": {bad}" if bad else ""))
    sys.exit(1 if bad else 0)
