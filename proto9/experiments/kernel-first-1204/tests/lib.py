# tests/lib.py：測試用的小工具——暫存夾、起 kernel、等條件、記結果、收尾（殺光帶記號的行程、刪暫存夾、確認沒留東西）。
import os, shutil, signal, subprocess, sys, tempfile, time, uuid

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALL = os.path.join(HERE, "aos-call")
KERNEL = os.path.join(HERE, "aos-kernel")
SAMPLES = os.path.join(HERE, "samples")
MARK = f"kernel-first-test-{uuid.uuid4().hex[:8]}"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("AOS_")}   # 外面的 AOS_* 不漏進來
ENV["AOS_TEST_MARK"] = MARK              # 每支測試起的行程都帶這個記號，收尾時照它找
T = tempfile.mkdtemp(prefix="kernel-first-")
results = []
kernels = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail else ""), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


def wait_until(cond, timeout=5.0, step=0.001):
    """等 cond() 成真；回等了幾 ms，等不到回 None。"""
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if cond():
            return (time.monotonic() - t0) * 1000
        time.sleep(step)
    return None


def gone(path):
    return lambda: not os.path.lexists(path)


def start_kernel(K):
    log = open(f"{K}.log", "w")
    p = subprocess.Popen([KERNEL, K], stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         env=ENV, start_new_session=True)
    kernels.append(p)
    if wait_until(lambda: os.path.exists(f"{K}/.exec.sock")) is None:
        raise SystemExit(f"kernel {K} 沒起來：{open(f'{K}.log').read()}")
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


def roster(K):
    return sorted(os.listdir(f"{K}/procs"))


def alive(folder):
    """讀的人照 .aos/proc 判活：走得進一支行程、而且不是殭屍。"""
    try:
        with open(f"{folder}/.aos/proc/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
    except (OSError, IndexError):
        return False


def pid_of(folder):
    return int(os.path.basename(os.readlink(f"{folder}/.aos/proc")))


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


def cleanup():
    """殺光帶記號的（照理只剩故意留下的孤兒），收屍、刪暫存夾，再確認一支都不剩。"""
    left = marked_pids()
    for pid in left:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    for p in kernels:
        p.wait()
    wait_until(lambda: not marked_pids(), timeout=3)
    shutil.rmtree(T, ignore_errors=True)
    section("收尾")
    check(f"收尾殺掉 {len(left)} 支留著的（kernel 與測試故意留的），之後帶記號的行程一支都不剩", not marked_pids())
    check("暫存夾刪掉了", not os.path.exists(T))


def finish():
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results)} 項，{len(results) - len(bad)} 過，{len(bad)} 敗" + (f"：{bad}" if bad else ""))
    sys.exit(1 if bad else 0)
