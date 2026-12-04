# tests/lib.py: shared helpers for the kernel-kill experiments (temp dir, start kernels per mode, find processes by role, cleanup).
import os, shutil, signal, statistics, subprocess, sys, tempfile, time, uuid

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KERNEL = os.path.join(HERE, "aos-kernel")
WORKER = os.path.join(HERE, "samples", "worker")
FIRST = os.path.join(os.path.dirname(HERE), "kernel-first-1204")
CALL = os.path.join(FIRST, "aos-call")
MARK = f"kernel-kill-test-{uuid.uuid4().hex[:8]}"
T = tempfile.mkdtemp(prefix="kernel-kill-")
kernels = []


def own_cgroup():
    with open("/proc/self/cgroup") as f:
        line = [x for x in f if x.startswith("0::")][0]
    return "/sys/fs/cgroup" + line[3:].strip()


def cgroup_ok():
    cg = own_cgroup()
    try:
        os.mkdir(f"{cg}/aos-test-probe")
        os.rmdir(f"{cg}/aos-test-probe")
        return os.access(f"{cg}/cgroup.procs", os.W_OK)
    except OSError:
        return False


CG_OK = cgroup_ok()
ENV = {k: v for k, v in os.environ.items() if not k.startswith("AOS_")}
ENV.update(AOS_TEST_MARK=MARK, AOS_EXP_CALL=CALL)
if CG_OK:
    ENV["AOS_EXP_CG"] = own_cgroup()        # the hop escaper moves itself here (outside every kernel's cgroup)


def wait_until(cond, timeout=5.0, step=0.001):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if cond():
            return (time.monotonic() - t0) * 1000
        time.sleep(step)
    return None


def median(xs):
    return statistics.median(xs) if xs else float("nan")


def start_kernel(K, mode="none", ns_root=False):
    """start a root kernel; ns_root: as pid 1 of its own user+PID namespace (how a pidns root would be launched)."""
    log = open(f"{K}.log", "w")
    argv = [KERNEL, K]
    if ns_root:
        argv = ["unshare", "--map-current-user", "--pid", "--fork", "--kill-child"] + argv
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         env=dict(ENV, AOS_KILL_MODE=mode), start_new_session=True)
    kernels.append(p)
    if wait_until(lambda: os.path.exists(f"{K}/.exec.sock") or p.poll() is not None) is None or p.poll() is not None:
        raise RuntimeError(f"kernel {K} did not start: {klog(K)}")
    return p


def klog(K):
    with open(f"{K}.log") as f:
        return f.read()


def run(argv, input="", timeout=20):
    return subprocess.run(argv, input=input, capture_output=True, text=True, env=ENV, timeout=timeout)


def bg(argv, **kw):
    return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, env=ENV, **kw)


def ctl(K, line):
    with open(f"{K}/procs_ctl", "w") as f:
        f.write(line + "\n")


def link_pid(folder):
    try:
        return int(os.path.basename(os.readlink(f"{folder}/.aos/proc")))
    except (OSError, ValueError):
        return None


def proc_state(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return None


def alive_pid(pid):
    return proc_state(pid) not in (None, "Z", "X")


def _env(pid):
    with open(f"/proc/{pid}/environ", "rb") as f:
        return dict(x.split(b"=", 1) for x in f.read().split(b"\0") if b"=" in x)


def marked():
    """{pid: env} of every live process carrying our mark."""
    out = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                e = _env(d)
                if e.get(b"AOS_TEST_MARK") == MARK.encode() and alive_pid(d):
                    out[int(d)] = e
            except OSError:
                pass
    return out


def role_of(pid, env):
    try:
        with open(f"/proc/{pid}/comm") as f:
            comm = f.read().strip()
    except OSError:
        return None
    if comm == "aos-nsrelay":
        return "relay"
    if b"AOS_EXP_ROLE" in env:
        return env[b"AOS_EXP_ROLE"].decode()
    if b"AOS_NAME" in env:
        return env[b"AOS_NAME"].decode()
    return None                            # root kernel, test-side callers, unshare wrappers


def roles():
    """{role: (pid, AOS_SELF)} for every live process of the experiment that has a role."""
    out = {}
    for pid, env in marked().items():
        r = role_of(pid, env)
        if r and r != "relay":
            out[r] = (pid, env.get(b"AOS_SELF", b"").decode())
    return out


def cells(root):
    """{pid in .aos/proc: cell path} for every cell reachable under root/procs (any depth)."""
    out, todo = {}, [f"{root}/procs"]
    while todo:
        d = todo.pop()
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for n in names:
            c = f"{d}/{n}"
            p = link_pid(c)
            if p:
                out[p] = c
            if os.path.isdir(f"{c}/procs") and not os.path.islink(c):
                todo.append(f"{c}/procs")
    return out


def drop_cgroups():
    """remove every aos-* cgroup our kernels left behind under the test's own cgroup (deepest first)."""
    if not CG_OK:
        return
    cg = own_cgroup()
    for d in os.listdir(cg):
        if d.startswith("aos-") and os.path.isdir(f"{cg}/{d}"):
            for sub, _, _ in sorted(os.walk(f"{cg}/{d}"), key=lambda x: -len(x[0])):
                try:
                    os.rmdir(sub)
                except OSError:
                    pass


def kill_marked():
    for _ in range(5):
        left = marked()
        if not left:
            drop_cgroups()
            return 0
        for pid in left:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        for p in kernels:
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        wait_until(lambda: not marked(), timeout=2)
    return len(marked())


def cleanup():
    left = kill_marked()
    for p in kernels:
        if p.poll() is None:
            p.kill()
        p.wait()
    shutil.rmtree(T, ignore_errors=True)
    drop_cgroups()
    return left
