# tests/lib.py: test helpers — temp folder, start agents and kernels, wait for conditions, record results, clean up everything.
import os, shutil, signal, subprocess, sys, tempfile, time, uuid

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALICE = os.path.join(HERE, "alice")
KF = os.path.realpath(os.path.join(HERE, "..", "kernel-first-1204"))
CALL = os.path.join(KF, "aos-call")
KERNEL = os.path.join(KF, "aos-kernel")
MARK = f"agent-first-test-{uuid.uuid4().hex[:8]}"
T = tempfile.mkdtemp(prefix="agent-first-")
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("AOS_", "FAKE_LLM"))}
ENV.update(AOS_TEST_MARK=MARK, AOS_AGENT_RUN=f"{T}/run", PYTHONDONTWRITEBYTECODE="1", FAKE_LLM_DELAY="0.05")
W = f"{T}/work"                               # the work area (cwd) every agent is started in
os.makedirs(W)
results, procs = [], []


def check(name, ok, detail=""):
    detail = detail.strip() if isinstance(detail, str) else detail
    results.append((name, bool(ok)))
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail != "" else ""), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


def wait_until(cond, timeout=8.0, step=0.001):
    """Wait for cond(); return how many ms it took, or None."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if cond():
            return (time.monotonic() - t0) * 1000
        time.sleep(step)
    return None


def env(**kw):
    e = dict(ENV)
    e.update({k: str(v) for k, v in kw.items()})
    return e


def start_agent(*args, src=ALICE, cwd=W, **kw):
    """aos-call SRC [args] in the background (a direct call). Returns (Popen, P); P is self-placed at run/<PID>."""
    log = open(f"{T}/agent-{len(procs)}.log", "w")
    p = subprocess.Popen([CALL, src, *args], cwd=cwd, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         env=env(**kw), start_new_session=True)
    procs.append(p)
    P = f"{T}/run/{p.pid}"
    if wait_until(lambda: os.path.lexists(f"{P}/say")) is None:
        raise SystemExit(f"agent did not come up: {open(log.name).read()}")
    p.log = log.name
    return p, P


def start_kernel(K, **kw):
    log = open(f"{K}.log", "w")
    p = subprocess.Popen([KERNEL, K], stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         env=env(**kw), start_new_session=True)
    procs.append(p)
    if wait_until(lambda: os.path.exists(f"{K}/.sock")) is None:
        raise SystemExit(f"kernel {K} did not come up")
    return p


def run(argv, input=None, timeout=30, cwd=W, **kw):
    return subprocess.run(argv, input=input, capture_output=True, text=True, env=env(**kw), cwd=cwd,
                          timeout=timeout)


def bg(argv, cwd=W, **kw):
    """Background call, output kept: Popen with .communicate() later."""
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, env=env(**kw), cwd=cwd)
    procs.append(p)
    return p


def state(P):
    with open(f"{P}/state") as f:
        return dict(line.split(": ", 1) for line in f.read().splitlines())


def alive(folder):
    """Read .aos/proc: can walk into a process that is not a zombie."""
    try:
        with open(f"{folder}/.aos/proc/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
    except (OSError, IndexError):
        return False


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


def stop(p):
    """Polite end: SIGTERM, wait."""
    p.send_signal(signal.SIGTERM)
    return p.wait(timeout=5)


def drop_cgroups():
    """remove cgroup dirs our kernels made under ours (they make aos-<kernel PID>-<name>); return how many."""
    with open("/proc/self/cgroup") as f:
        cg = "/sys/fs/cgroup" + next(l[3:].strip() for l in f if l.startswith("0::"))
    tops = [f"{cg}/{t}" for p in procs for t in os.listdir(cg) if t.startswith(f"aos-{p.pid}-")]
    for d in [d for top in tops for d, _, _ in os.walk(top, topdown=False)]:
        os.rmdir(d)
    return len(tops)


def cleanup():
    left = marked_pids()
    for pid in left:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    for p in procs:
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
    wait_until(lambda: not marked_pids(), timeout=3)
    cgs = drop_cgroups()
    shutil.rmtree(T, ignore_errors=True)
    section("cleanup")
    check(f"killed {len(left)} left over (kernels and ones left on purpose); no marked process remains",
          not marked_pids())
    check(f"no cgroup of our kernels left ({cgs} removed)", not drop_cgroups())
    check("temp folder removed", not os.path.exists(T))
    caches = [d for d, _, _ in os.walk(HERE) if d.endswith("__pycache__")]
    check("no __pycache__ in the experiment folder", not caches, caches)


def finish():
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results)} checks, {len(results) - len(bad)} passed, {len(bad)} failed" + (f": {bad}" if bad else ""))
    sys.exit(1 if bad else 0)
