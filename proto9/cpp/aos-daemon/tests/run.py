#!/usr/bin/env python3
# run.py：aos-daemon 的測試——不用 root 起來、export 那行、/proc/<PID>/cwd 與 /proc/<PID>/root、start/kill/forget、退出碼、天空表對 mountinfo、Landlock、cgroup、跑的時候掛卸、init 重起規則、整片跟著 daemon 走、init 經 /aos 碰目錄（ptrace 收掉）、procs/<名>/ 是真的夾、印完 export 那行就放開 stdout（讀到 EOF、eval "$(…)" 會回來）、daemon 設定檔、結束寬限、起動那一層死了留下、forget -k、改名 init、沒有 init、到重起上限留著、daemon_path、init 進 Landlock、exit_code、net none／host、seccomp（內建的擋單、off、自己的名單）、疊 daemon 量到的界線、--cgroup PATH、停止訊號只收外面與 init 送的、普通 proc 經 init 的 /proc/<PID>/root 進不去、bind 來源卡住時不跟著卡、ns.json 的 by／at、overlay、overlay 的 lower 一層一層給（沒有 255 字上限）、合併目錄 B、restart-init、介面宣告、舊版 Linux 的警告、bind 的 beneath、ns.json 的 real、init 重起前清舊 cgroup、daemon 握著的那一層跟著外面掛卸（slave）、外面沒有 /tmp、kill 送給整個 cgroup／行程組、tmpfs 與根的 size、太深的 json、每隻自己的 IPC namespace、照 Codex 與 srt 的逃脫測試改寫的一組、在另一隻的包裡起（start -in）、向網路 proc 要網路、主行程自己 unshare 之後 ctl mount 不跟進去、net proc 的審查修補、ctl mount／umount 的第三次審查修補（livemount）、Landlock 准 REFER（同一個可寫掛載裡跨夾搬與連）、可寫掛載裡的掛載只能在第一層（M-1）、start -json（整份設定放在指令裡）、事件流 events、daemon 自己擺的入口（.aos/kernel/exec、procs/<名>/.aos/kernel/exec）、舊名 .aos/exec 與 .aos/interfaces 這一版還在、沒有殘留。
# 用法：python3 tests/run.py [組名…]；組：basic procs nsconf ns landlock cgroup mount modes restart teardown access dirs stdio outeof dconf grace pdeath forgetk rename noinit rlstay dpath ilandlock exitcode net seccomp nest cgpath sigsrc ipath stuck nsby overlay ovlayers merge rinit iface oldlinux beneath real irestart slave notmp killgrp tsize jdepth ipc escape inpack inpacksec netproc livens netrev livemount refer refer2 cover nestsrc submnt landed jstart events umountin entry（最後一定跑 leftovers）
import errno, json, os, re, select, shutil, signal, stat, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.normpath(os.path.join(HERE, "..", "build", "bin", "aos-daemon"))
TOYS = HERE
TMP = tempfile.mkdtemp(prefix="aosd-test-")
RESULTS = []
STARTED = []   # (Popen, daemon pid)
OTHER_LAUNCHERS = []   # 不是我們直接起的起動那一層（outeof 組經 sh 的 $(…) 起的）：收尾查 unit、cgroup 時也算


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or not detail else "  -- " + str(detail)), flush=True)
    return ok


def wait_for(cond, timeout=5.0, step=0.02):
    """等 cond() 為真（monotonic 計時）；回最後一次的值。"""
    end = time.monotonic() + timeout
    while True:
        try:
            v = cond()
        except OSError:
            v = None
        if v or time.monotonic() > end:
            return v
        time.sleep(step)


def read(p):
    with open(p) as f:
        return f.read()


def gone(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    st = read("/proc/%d/stat" % pid)
    return st[st.rfind(")") + 2] == "Z"


def bind(src, dst, rw=None):
    e = {"type": "bind", "src": src, "dst": dst}
    if rw is not None:
        e["rw"] = rw
    return e


def ent(type_, dst):
    return {"type": type_, "dst": dst}


def symlink(target, dst):
    return {"type": "symlink", "target": target, "dst": dst}


def base_ns(out):
    return [bind("/usr", "/usr"), bind("/etc", "/etc"), symlink("usr/bin", "/bin"), symlink("usr/lib", "/lib"),
            symlink("usr/lib64", "/lib64"), ent("dev", "/dev"), ent("proc", "/proc"), ent("tmpfs", "/tmp"),
            bind(TOYS, "/toys"), bind(out, "/out", True)]


def config(d, name, toy, ns=None, **extra):
    """寫一份設定檔到 d/name.json，回路徑。toy 是 toys.py 的參數（天空裡的 /toys/toys.py）；extra 可蓋掉 argv 等。"""
    c = {"name": name, "argv": ["/usr/bin/python3", "/toys/toys.py"] + toy, "ns": ns or base_ns(d)}
    c.update(extra)
    p = os.path.join(d, name + ".json")
    with open(p, "w") as f:
        json.dump(c, f)
    return p


def write_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj))
    return p


class Daemon:
    def __init__(self, test, init_argv=None, *flags, init_extra=None, wait=10.0, args=None, cwd="/", cmd=None, stdin=None):
        """args：給了就用 [BIN, *args] 起（不帶 --init；init 設定照樣寫在 dir/main.json）。cmd：給了就整個照它起（cmd 可以是
        函式，拿 init 設定檔的路徑回命令列）。stdin：給 Popen 的 stdin（outer 那種要寫指令進去）。"""
        self.dir = os.path.join(TMP, test)
        os.makedirs(self.dir, exist_ok=True)
        kcfg = config(self.dir, "main", init_argv or ["init", "/out"], **(init_extra or {}))
        self.err_path = os.path.join(self.dir, "daemon.err")
        argv = cmd(kcfg) if cmd else [BIN, *(args if args is not None else ["--init", kcfg, *flags])]
        self.p = subprocess.Popen(argv, stdout=subprocess.PIPE, stdin=stdin,
                                  stderr=open(self.err_path, "w"), cwd=cwd)
        self.line = self._line(wait)
        m = re.fullmatch(r"export AOS_ROOT=/proc/(\d+)/cwd", self.line or "")
        self.pid = int(m.group(1)) if m else None
        self.root = "/proc/%d/cwd" % self.pid if self.pid else None
        STARTED.append((self.p, self.pid))

    def _line(self, wait):
        end = time.monotonic() + wait
        buf = b""
        fd = self.p.stdout.fileno()
        while time.monotonic() < end and b"\n" not in buf:
            r, _, _ = select.select([fd], [], [], 0.05)
            if r:
                c = os.read(fd, 4096)
                if not c:
                    break
                buf += c
        return buf.decode().split("\n")[0] if b"\n" in buf else None

    def err(self):
        return read(self.err_path)

    def status(self):
        out = {}
        for line in read(self.root + "/status").splitlines():
            k, _, v = line.partition(": ")
            out[k] = v
        return out

    def ctl(self, line, wait=20.0):
        """寫一道指令；回 (寫入的 errno 或 0, state, error)。ctl 是「做完才回」：寫入一回來就讀 status，不再等。
        wait 秒還沒回就用 SIGALRM 打斷（daemon 會回 EINTR），回 (EINTR, …)。"""
        def alarm(*_):
            raise TimeoutError("ctl write did not return in %s s" % wait)
        old = signal.signal(signal.SIGALRM, alarm)
        signal.setitimer(signal.ITIMER_REAL, wait)
        err = 0
        try:
            fd = os.open(self.root + "/ctl", os.O_WRONLY)
            try:
                os.write(fd, (line + "\n").encode())
            finally:
                os.close(fd)
        except OSError as e:
            err = e.errno
        except TimeoutError:
            err = errno.EINTR
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, old)
        s = self.status()
        return err, s.get("aos_ctl_state"), s.get("aos_ctl_error")

    def fact(self, name, f):
        return read("%s/procs/%s/%s" % (self.root, name, f))

    def hostpid(self, name):
        return int(re.search(r"host: (\d+)", self.fact(name, "pid")).group(1))

    def ask(self, q, timeout=5.0):
        """叫 init（toys.py init）做一件事：讀一個路徑或寫一行 ctl；回答案。"""
        n = "%d-%d" % (os.getpid(), int(time.monotonic() * 1e6))
        with open(os.path.join(self.dir, ".q"), "w") as f:
            f.write(q)
        os.rename(os.path.join(self.dir, ".q"), os.path.join(self.dir, "ask-" + n))
        ans = os.path.join(self.dir, "ans-" + n)
        if not wait_for(lambda: os.path.exists(ans), timeout):
            return None
        return read(ans).strip()

    def stop(self, sig=signal.SIGTERM, timeout=10.0):
        if self.p.poll() is None:
            self.p.send_signal(sig)
        try:
            return self.p.wait(timeout)
        except subprocess.TimeoutExpired:
            self.p.kill()
            return None


def init_file(d, timeout=5.0):
    """init 起來時寫的 init-<PID>.txt（第一行 $AOS_ROOT/status、root …、proc1 …）。"""
    kf = wait_for(lambda: [n for n in os.listdir(d.dir) if n.startswith("init-")], timeout)
    return wait_for(lambda: read(os.path.join(d.dir, kf[0])), timeout) if kf else ""


def caps_of(hp):
    st = read("/proc/%d/status" % hp)
    return {k: int(re.search(k + r":\s+(\w+)", st).group(1), 16) for k in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")}


def started(d, name, timeout=5.0):
    return wait_for(lambda: os.path.exists("%s/procs/%s" % (d.root, name)) and d.fact(name, "state") == "alive\n", timeout)


# ---------------------------------------------------------------- basic

def t_basic():
    check("basic: running as a normal user", os.getuid() != 0)
    d = Daemon("basic")
    check("basic: export line", d.pid is not None, d.line)
    if not d.pid:
        print(d.err())
        return
    st = read("/proc/%d/status" % d.pid)
    nspid = re.search(r"NSpid:\s+(.*)", st).group(1).split()
    check("basic: daemon is PID 1 in its own PID namespace", nspid == [str(d.pid), "1"], nspid)
    um = read("/proc/%d/uid_map" % d.pid).split()
    check("basic: uid map: caller is 0 inside, subuid range after it",
          um[:3] == ["0", str(os.getuid()), "1"] and (len(um) == 3 or um[3] == "1"), um)
    s = d.status()
    check("basic: status via /proc/<PID>/cwd", s.get("pid_ns") == "1" and s.get("pid_host") == str(d.pid), s)
    check("basic: init listed and alive", started(d, "main"))
    root = sorted(os.listdir("/proc/%d/root" % d.pid))
    check("basic: /proc/<PID>/root shows only the small world", root in (["aos"], ["aos", "cgroup"]), root)
    check("basic: cwd is the aos dir inside the small world",
          os.path.samefile("/proc/%d/cwd" % d.pid, "/proc/%d/root/aos" % d.pid))
    check("basic: no host files through /proc/<PID>/root",
          not os.path.exists("/proc/%d/root/etc" % d.pid) and not os.path.exists("/proc/%d/root/usr" % d.pid))
    check("basic: the directory holds .aos/, ctl, events, procs/, status (no slots/, no __meta/)",
          sorted(os.listdir(d.root)) == [".aos", "ctl", "events", "procs", "status"],
          sorted(os.listdir(d.root)))
    kt = init_file(d)
    check("basic: init reads $AOS_ROOT/status, AOS_ROOT is /aos", kt.startswith("ok pid_ns: 1") and "\nroot /aos\n" in kt, kt)
    caps = re.search(r"CapEff:\s+(\w+)", read("/proc/%d/status" % d.hostpid("main"))).group(1)
    check("basic: init has no capabilities", int(caps, 16) == 0, caps)
    check("basic: SIGTERM -> daemon exits 0", d.stop() == 0)
    check("basic: daemon process gone", wait_for(lambda: gone(d.pid), 3))


# ---------------------------------------------------------------- procs

def t_procs():
    d = Daemon("procs")
    if not check("procs: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    c = config(d.dir, "sleeper", ["sleep"])
    r = d.ctl("start " + c)
    check("procs: start -> write ok, done", r == (0, "done", "-"), r)
    check("procs: when the write returns the proc is already listed and alive",
          os.path.exists(d.root + "/procs/sleeper") and d.fact("sleeper", "state") == "alive\n")
    hp = d.hostpid("sleeper")
    ns = int(re.search(r"ns: (\d+)", d.fact("sleeper", "pid")).group(1))
    nspid = re.search(r"NSpid:\s+(.*)", read("/proc/%d/status" % hp)).group(1).split()
    check("procs: pid file gives both levels (matches NSpid)", nspid == [str(hp), str(ns)], (nspid, ns))
    check("procs: started_at is a UTC time", re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:.]+Z\n", d.fact("sleeper", "started_at")))
    r = d.ctl("start " + c)
    check("procs: same name again -> write error EIO, failed ProcExists",
          r[0] == errno.EIO and r[1] == "failed" and r[2].startswith("ProcExists"), r)
    r = d.ctl("forget sleeper")
    check("procs: forget alive -> write error EINVAL", r[0] == errno.EINVAL and r[2].startswith("ProcAlive"), r)
    r = d.ctl("kill nobody TERM")
    check("procs: kill unknown -> write error", r[0] == errno.EINVAL and r[2].startswith("ProcUnknown"), r)
    r = d.ctl("kill sleeper NOPE")
    check("procs: kill bad signal -> write error", r[0] == errno.EINVAL and r[2].startswith("SignalUnknown"), r)
    r = d.ctl("frobnicate x")
    check("procs: unknown command -> write error", r[0] == errno.EINVAL, r)
    r = d.ctl("start relative.json")
    check("procs: start relative path -> write error", r[0] == errno.EINVAL, r)
    r = d.ctl("start /nonexistent/x.json")
    check("procs: start unreadable config -> write error EIO, failed",
          r[0] == errno.EIO and r[1] == "failed" and r[2].startswith("ConfigUnreadable"), r)
    bad = os.path.join(d.dir, "bad.json")
    with open(bad, "w") as f:
        f.write('{"name": "x", "argv": ["/bin/true"], "locks": {"landlock": false}}')
    r = d.ctl("start " + bad)
    check("procs: landlock off is refused (EIO)", r[0] == errno.EIO and r[1] == "failed" and "landlock" in (r[2] or ""), r)
    r = d.ctl("kill sleeper TERM")
    check("procs: kill -> done", r == (0, "done", "-"), r)
    check("procs: dead after SIGTERM", wait_for(lambda: d.fact("sleeper", "state") == "dead\n", 5))
    check("procs: exit records the signal", d.fact("sleeper", "exit") == "signal 15 SIGTERM\n", d.fact("sleeper", "exit"))
    check("procs: ended_at set", d.fact("sleeper", "ended_at") != "-\n")
    r = d.ctl("kill sleeper KILL")
    check("procs: kill dead -> write error ProcDead", r[0] == errno.EINVAL and r[2].startswith("ProcDead"), r)
    r = d.ctl("forget sleeper")
    check("procs: forget dead -> done, gone from procs/", r == (0, "done", "-") and not os.path.exists(d.root + "/procs/sleeper"), r)
    c7 = config(d.dir, "seven", ["exit", "7"])
    d.ctl("start " + c7)
    check("procs: exit code 7 recorded", wait_for(lambda: d.fact("seven", "exit") == "code 7\n", 5))
    cb = config(d.dir, "noexec", ["x"], argv=["/nonexistent"])
    r = d.ctl("start " + cb)
    check("procs: exec failure -> write error EIO, failed with reason",
          r[0] == errno.EIO and r[1] == "failed" and "exec /nonexistent" in (r[2] or ""), r)
    check("procs: failed start leaves no entry", not os.path.exists(d.root + "/procs/noexec"))
    if d.status().get("subuid") != "none":
        cu = config(d.dir, "alice", ["sleep"], uid=1001)
        d.ctl("start " + cu)
        started(d, "alice")
        hu = re.search(r"Uid:\s+(\d+)", read("/proc/%d/status" % d.hostpid("alice"))).group(1)
        sub0 = int(d.status()["subuid"].split()[0])
        check("procs: uid 1001 runs as subuid (host %d)" % (sub0 + 1000), hu == str(sub0 + 1000) and
              d.fact("alice", "uid") == "ns: 1001\nhost: %d\n" % (sub0 + 1000), (hu, d.fact("alice", "uid")))
    else:
        check("procs: (skip) no subuid range", True)
    # init 自己寫 ctl 起一隻
    ck = config(d.dir, "byinit", ["sleep"])
    a = d.ask("ctl start " + ck)
    check("procs: init writes start into /aos/ctl (alive when the write returns)",
          a == "ok" and os.path.exists(d.root + "/procs/byinit") and d.fact("byinit", "state") == "alive\n", a)
    a = d.ask("ctl start /nonexistent/x.json")
    check("procs: init's failing start is a write error EIO", a == "err EIO", a)
    check("procs: SIGTERM -> exit 0", d.stop() == 0)


# ---------------------------------------------------------------- ns

def nsrow(j):
    """ns.json 的一筆拿掉 by、at、real（比的時候只看 type、src、lower、beneath、dst、rw、size、locked）。"""
    return {k: v for k, v in j.items() if k not in ("by", "at", "real")}


def parse_mountinfo(hp):
    out = []
    for line in read("/proc/%d/mountinfo" % hp).splitlines():
        f = line.split()
        out.append((f[4].replace("\\040", " "), f[5].split(",")[0] == "ro"))
    return out


def t_ns():
    d = Daemon("ns")
    if not check("ns: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    src = os.path.join(host_dir("ns"), "data")
    os.makedirs(src, exist_ok=True)
    with open(os.path.join(src, "f"), "w") as f:
        f.write("data")
    spsrc = os.path.join(host_dir("ns"), "dir with space")
    os.makedirs(spsrc, exist_ok=True)
    ns = base_ns(d.dir) + [bind(src, "/ro"), bind(src, "/rw", True), symlink("/ro/f", "/link"), ent("tmpfs", "/scratch"),
                           bind(spsrc, "/with space")]
    c = config(d.dir, "sk", ["write", "/out", "sk", "/ro/x", "/rw/x", "/x", "/tmp/x", "/scratch/x", "/usr/x"], ns=ns)
    r = d.ctl("start " + c)
    check("ns: start", r == (0, "done", "-"), r)
    started(d, "sk")
    hp = d.hostpid("sk")
    table = [[w.replace("\\040", " ") for w in l.split()] for l in d.fact("sk", "ns").splitlines()]
    mi = parse_mountinfo(hp)
    check("ns: one table line per mount (same count as mountinfo)", len(table) == len(mi), (len(table), len(mi)))
    check("ns: mount points and ro/rw match mountinfo",
          sorted((t[2], t[3] == "ro") for t in table) == sorted(mi), (table, mi))
    check("ns: ns_check ok", d.fact("sk", "ns_check") == "ok\n", d.fact("sk", "ns_check"))
    same = True
    bad = []
    for t in table:
        if t[0] == "bind":
            a, b = os.stat(t[1]), os.stat("/proc/%d/root%s" % (hp, t[2]))
            if (a.st_dev, a.st_ino) != (b.st_dev, b.st_ino):
                same = False
                bad.append(t)
    check("ns: every bind line's source is the same file as its mount point", same, bad)
    locked = [t for t in table if t[-1] == "locked"]
    wsl = os.path.exists("/usr/lib/wsl")
    check("ns: locked submounts under /usr listed (%s)" % ("WSL" if wsl else "none expected"),
          (len(locked) > 0) == any(l.split()[4].startswith("/usr/") for l in read("/proc/self/mountinfo").splitlines()),
          locked)
    res = wait_for(lambda: os.path.exists(os.path.join(d.dir, "sk.txt")) and read(os.path.join(d.dir, "sk.txt")), 5) or ""
    want = {"/ro/x": "err EROFS", "/rw/x": "ok", "/x": "err EROFS", "/tmp/x": "ok", "/scratch/x": "ok", "/usr/x": "err EROFS"}
    got = dict(l.split(" ", 1) for l in res.strip().splitlines())
    check("ns: read-only and writable places behave as the table says", got == want, got)
    check("ns: the rw write landed in the host dir", os.path.exists(os.path.join(src, "x")))
    root = os.listdir("/proc/%d/root" % hp)
    check("ns: the proc's root holds only what the config put there",
          sorted(root) == sorted(["usr", "etc", "bin", "lib", "lib64", "dev", "proc", "tmp", "toys", "out", "ro", "rw",
                                  "link", "scratch", "with space"]), sorted(root))
    # ns.json：同一張表的 JSON
    raw = d.fact("sk", "ns.json")
    lines = raw.splitlines()
    check("nsjson: layout is [ / one object per line with commas / ]",
          lines[0] == "[" and lines[-1] == "]" and raw.endswith("]\n") and
          all(l.endswith("},") for l in lines[1:-2]) and lines[-2].endswith("}"), raw[:200])
    try:
        js = json.loads(raw)
    except ValueError as e:
        js = None
        check("nsjson: parses as JSON", False, e)
    if js is not None:
        check("nsjson: parses as JSON", isinstance(js, list))
        check("nsjson: same number of entries as ns lines", len(js) == len(table), (len(js), len(table)))
        check("nsjson: entries match ns lines (type, dst, rw, locked)",
              [(j["type"], j["dst"], j["rw"], bool(j.get("locked"))) for j in js] ==
              [(t[0], t[2], t[3] == "rw", t[-1] == "locked") for t in table], js)
        check("nsjson: rw always present, locked only when true, src omitted only where text has -",
              all(isinstance(j["rw"], bool) and j.get("locked", True) is True and ("src" not in j) == (t[1] == "-")
                  for j, t in zip(js, table)), js)
        sp = [j for j in js if j["dst"] == "/with space"]
        check("nsjson: a path with a space is a plain string", len(sp) == 1 and sp[0]["src"] == spsrc and
              "\\040" not in raw and '"dst": "/with space"' in raw, sp)
        check("nsjson: ns text keeps the \\040 form", "/with\\040space" in d.fact("sk", "ns"), d.fact("sk", "ns"))
        check("nsjson: ro/rw of the object-form binds (default ro, rw true writable)",
              {j["dst"]: j["rw"] for j in js if j["dst"] in ("/ro", "/rw", "/out")} == {"/ro": False, "/rw": True, "/out": True}, js)
    d.stop()


# ---------------------------------------------------------------- nsconf（設定的 ns 每條一個物件）

def t_nsconf():
    d = Daemon("nsconf")
    if not check("nsconf: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    good = config(d.dir, "g", ["sleep"], ns=base_ns(d.dir) + [bind("/usr/bin", "/ub", False), ent("tmpfs", "/t2")])
    r = d.ctl("start " + good)
    check("nsconf: object entries start (rw optional)", r == (0, "done", "-") and started(d, "g"), r)
    cases = [
        ("string entry", base_ns(d.dir) + ["bind /usr /u2"], "object"),
        ("unknown entry key", base_ns(d.dir) + [{"type": "tmpfs", "dst": "/z", "mode": "1777"}], "unknown key"),
        ("missing dst", base_ns(d.dir) + [{"type": "tmpfs"}], "dst"),
        ("missing src", base_ns(d.dir) + [{"type": "bind", "dst": "/z"}], "src"),
        ("rw on a non-bind", base_ns(d.dir) + [{"type": "tmpfs", "dst": "/z", "rw": True}], "unknown key"),
        ("rw not boolean", base_ns(d.dir) + [bind("/usr", "/z", "yes")], "rw"),
        ("unknown type", base_ns(d.dir) + [{"type": "fuse", "dst": "/z"}], "unknown ns entry type"),
        ("dst not a string", base_ns(d.dir) + [{"type": "tmpfs", "dst": 5}], "dst"),
    ]
    for i, (what, ns, word) in enumerate(cases):
        r = d.ctl("start " + config(d.dir, "b%d" % i, ["sleep"], ns=ns))
        check("nsconf: %s rejected (EIO, failed, ConfigBad, clear message)" % what,
              r[0] == errno.EIO and r[1] == "failed" and "ConfigBad" in (r[2] or "") and word in (r[2] or ""), r)
    check("nsconf: rejected ones left nothing in procs/", sorted(os.listdir(d.root + "/procs")) == ["g", "main"],
          sorted(os.listdir(d.root + "/procs")))
    d.stop()
    d = Daemon("nsconf-init", init_extra={"ns": base_ns(os.path.join(TMP, "nsconf-init")) + ["tmpfs /x"]})
    rc = d.p.wait(10)
    check("nsconf: string entry in the --init file -> exit 2 with a message", rc == 2 and "ConfigBad" in d.err(),
          (rc, d.err()[-300:]))


# ---------------------------------------------------------------- landlock

def t_landlock():
    d = Daemon("landlock")
    if not check("landlock: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    if int(d.status().get("landlock_abi", "0")) < 1:
        check("landlock: (skip) this Linux has no Landlock", True)
        d.stop()
        return
    d.ctl("start " + config(d.dir, "a", ["sleep"]))
    started(d, "a")
    a_ns = re.search(r"ns: (\d+)", d.fact("a", "pid")).group(1)
    d.ctl("start " + config(d.dir, "b", ["probe", "/out", "b", "/proc/1/cwd/status", "/proc/1/root",
                                          "/proc/%s/root" % a_ns, "/proc/%s/environ" % a_ns, "/proc/self/root",
                                          "kill:1"]))
    res = wait_for(lambda: os.path.exists(os.path.join(d.dir, "b.txt")) and read(os.path.join(d.dir, "b.txt")), 5) or ""
    got = {l.split(" ")[0]: " ".join(l.split(" ")[1:3]) for l in res.strip().splitlines()}
    check("landlock: non-main proc cannot read /proc/1/cwd", got.get("/proc/1/cwd/status") == "err EACCES", got)
    check("landlock: non-main proc cannot read /proc/1/root", got.get("/proc/1/root", "").startswith("err"), got)
    check("landlock: non-main proc cannot read a sibling's /proc/<pid>/root",
          got.get("/proc/%s/root" % a_ns, "").startswith("err EACCES"), got)
    check("landlock: ... nor its environ", got.get("/proc/%s/environ" % a_ns, "").startswith("err EACCES"), got)
    check("landlock: its own /proc/self/root still works", got.get("/proc/self/root", "").startswith("ok"), got)
    abi = int(d.status()["landlock_abi"])
    k = got.get("kill:1", "")
    # ABI 6 以前 Landlock 擋不住訊號：照實記下（這條驗的是「量到的跟 ABI 說的一樣」，不是「擋住了」）
    check("landlock: signal to the daemon from a non-main proc: %s (ABI %d)" % (k, abi),
          k == ("err EPERM" if abi >= 6 else "ok"), got)
    ans = d.ask("/proc/%s/root" % a_ns)
    check("landlock: init can read a proc's /proc/<pid>/root", ans and ans.startswith("ok") and "toys" in ans, ans)
    locks = d.fact("b", "locks")
    check("landlock: locks fact names the Landlock domain", locks.startswith("landlock: own domain"), locks)
    check("landlock: init's locks say no Landlock", d.fact("main", "locks").startswith("landlock: none"))
    caps = re.search(r"CapEff:\s+(\w+)", read("/proc/%d/status" % d.hostpid("b"))).group(1)
    check("landlock: non-main proc has no capabilities", int(caps, 16) == 0, caps)
    nnp = re.search(r"NoNewPrivs:\s+(\d)", read("/proc/%d/status" % d.hostpid("b"))).group(1)
    check("landlock: no_new_privs set", nnp == "1")
    d.stop()


# ---------------------------------------------------------------- cgroup

def t_cgroup():
    d = Daemon("cgroup")
    if not check("cgroup: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    cg = d.status().get("cgroup", "")
    if cg.startswith("off"):
        check("cgroup: (skip) %s" % cg, True)
        d.stop()
        return
    ctrls = read(os.path.join(cg, "cgroup.subtree_control")).split()
    limits = {}
    if "memory" in ctrls:
        limits["memory.max"] = "67108864"
    if "pids" in ctrls:
        limits["pids.max"] = "50"
    d.ctl("start " + config(d.dir, "t", ["sleep"], locks={"cgroup": limits}))
    check("cgroup: proc with limits started", started(d, "t"))
    link = "%s/procs/t/cgroup" % d.root
    check("cgroup: procs/<name>/cgroup is a usable directory", os.path.isfile(link + "/cgroup.freeze"))
    hp = d.hostpid("t")
    check("cgroup: the proc is in that cgroup's self/ (the folder holds the limits, its processes are one below)",
          str(hp) in read(link + "/self/cgroup.procs").split() and read(link + "/cgroup.procs").split() == [])
    for k, v in limits.items():
        check("cgroup: %s set from the config" % k, read(link + "/" + k).strip() == v, read(link + "/" + k))
    with open(link + "/cgroup.freeze", "w") as f:
        f.write("1")
    check("cgroup: writing cgroup.freeze freezes it",
          wait_for(lambda: "frozen 1" in read(link + "/cgroup.events"), 3))
    with open(link + "/cgroup.freeze", "w") as f:
        f.write("0")
    check("cgroup: and thaws", wait_for(lambda: "frozen 0" in read(link + "/cgroup.events"), 3))
    name = os.readlink(link).split("/")[-1]
    d.ctl("kill t KILL")
    wait_for(lambda: d.fact("t", "state") == "dead\n", 5)
    r = d.ctl("forget t")
    check("cgroup: forget removes the cgroup dir", r[1] == "done" and not os.path.exists(os.path.join(cg, name)), r)
    if "memory" in ctrls:
        r = d.ctl("start " + config(d.dir, "u", ["sleep"], locks={"cgroup": {"nosuch.max": "1"}}))
        check("cgroup: unknown limit file -> EIO, failed CgroupLimitFailed",
              r[0] == errno.EIO and r[1] == "failed" and "CgroupLimitFailed" in r[2], r)
    d.stop()
    check("cgroup: scope removed after the daemon exits", wait_for(lambda: not os.path.exists(cg), 5), cg)


# ---------------------------------------------------------------- mount

def t_mount():
    d = Daemon("mount")
    if not check("mount: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    src = os.path.join(d.dir, "live")
    os.makedirs(src, exist_ok=True)
    with open(os.path.join(src, "hello"), "w") as f:
        f.write("hi")
    d.ctl("start " + config(d.dir, "m", ["sleep"]))
    started(d, "m")
    hp = d.hostpid("m")
    r = d.ctl("mount m %s /live" % src)
    check("mount: mount into a running proc -> done", r == (0, "done", "-"), r)
    check("mount: visible in its ns", os.path.exists("/proc/%d/root/live/hello" % hp))
    table = [l.split() for l in d.fact("m", "ns").splitlines()]
    check("mount: ns table has the new line (ro)", ["bind", src, "/live", "ro"] in table, table)
    nj = json.loads(d.fact("m", "ns.json"))
    check("mount: ns.json has the new mount too", {"type": "bind", "src": src, "dst": "/live", "rw": False} in map(nsrow, nj) and
          len(nj) == len(d.fact("m", "ns").splitlines()), nj)
    check("mount: table still matches mountinfo",
          sorted((t[2], t[3] == "ro") for t in table) == sorted(parse_mountinfo(hp)))
    # 11-29 M-1 乙：可寫掛載裡的掛載要在它的第一層（以前是 /out/sub/live）
    r = d.ctl("mount m -w %s /out/live" % src)
    check("mount: -w into a writable place", r == (0, "done", "-") and ["bind", src, "/out/live", "rw"] in
          [l.split() for l in d.fact("m", "ns").splitlines()], r)
    r = d.ctl("umount m /live")
    table = [l.split() for l in d.fact("m", "ns").splitlines()]
    check("mount: umount -> gone from ns and table", r == (0, "done", "-") and
          not os.path.exists("/proc/%d/root/live/hello" % hp) and not any(t[2] == "/live" for t in table), r)
    nj = json.loads(d.fact("m", "ns.json"))
    check("mount: ns.json drops it after umount", not any(j["dst"] == "/live" for j in nj) and
          len(nj) == len(d.fact("m", "ns").splitlines()), nj)
    check("mount: table matches mountinfo after umount",
          sorted((t[2], t[3] == "ro") for t in table) == sorted(parse_mountinfo(hp)))
    r = d.ctl("mount m /nonexistent /x")
    check("mount: bad source -> write error EIO, failed MountFailed",
          r[0] == errno.EIO and r[1] == "failed" and r[2].startswith("MountFailed"), r)
    r = d.ctl("umount m /nothere")
    check("mount: umount of a place not mounted -> write error EIO, failed UmountFailed",
          r[0] == errno.EIO and r[1] == "failed" and r[2].startswith("UmountFailed"), r)
    r = d.ctl("mount m relative /x")
    check("mount: relative path -> write error", r[0] == errno.EINVAL, r)
    d.stop()


# ---------------------------------------------------------------- modes

def t_modes():
    d = Daemon("modes", None, "--cgroup", "off", "--subuid", "off")
    if not check("modes: daemon up with --cgroup off --subuid off", d.pid, d.err()):
        return
    started(d, "main")
    s = d.status()
    check("modes: status says cgroup off and no subuid", s.get("cgroup", "").startswith("off (--cgroup off)") and
          s.get("subuid") == "none", s)
    um = read("/proc/%d/uid_map" % d.pid).split()
    check("modes: only the caller is mapped", um == ["0", str(os.getuid()), "1"], um)
    r = d.ctl("start " + config(d.dir, "c", ["sleep"], locks={"cgroup": {"pids.max": "10"}}))
    check("modes: cgroup limit without cgroup -> EIO, failed CgroupUnavailable", r[0] == errno.EIO and r[1] == "failed" and
          r[2].startswith("CgroupUnavailable"), r)
    r = d.ctl("start " + config(d.dir, "u", ["sleep"], uid=5))
    check("modes: uid 5 without subuid -> EIO, failed UidUnavailable", r[0] == errno.EIO and r[1] == "failed" and
          r[2].startswith("UidUnavailable"), r)
    r = d.ctl("start " + config(d.dir, "p", ["sleep"]))
    check("modes: a plain proc still starts", r[1] == "done" and started(d, "p"))
    check("modes: its locks say groups are kept", "groups: kept" in d.fact("p", "locks"))
    check("modes: no cgroup link", not os.path.lexists(d.root + "/procs/p/cgroup"))
    check("modes: SIGTERM -> exit 0", d.stop() == 0)


# ---------------------------------------------------------------- restart

def t_restart():
    d = Daemon("restart1", ["flaky", "/out", "2"])
    if not check("restart: daemon up", d.pid, d.err()):
        return
    ok = wait_for(lambda: d.status().get("init_restarts") == "2" and started(d, "main", 0.1), 10)
    check("restart: init that died twice was restarted and runs", ok, d.status())
    check("restart: init_last_exit is code 5", d.status().get("init_last_exit") == "code 5")
    check("restart: daemon still up", d.p.poll() is None)
    d.stop()

    d = Daemon("restart2", ["exit", "3"], "--restart-limit", "3")
    t0 = time.monotonic()
    rc = d.p.wait(15) if d.pid else None
    check("restart: limit reached -> daemon exits 1", rc == 1, (rc, d.err()[-500:] if d.pid else ""))
    starts = d.err().count("started main")
    check("restart: started 4 times (1 + 3 restarts), stopped at the 4th death", starts == 4, starts)
    check("restart: says why", "more than --restart-limit 3" in d.err())
    check("restart: took < 10 s", time.monotonic() - t0 < 10)

    d = Daemon("restart3", ["exit", "4"], "--on-init-exit", "exit")
    rc = d.p.wait(10) if d.pid else None
    check("restart: --on-init-exit exit -> daemon exits with init's code 4", rc == 4, rc)
    check("restart: ... without restarting", d.err().count("started main") == 1)

    d = Daemon("restart4", ["exit", "0"], "--restart-limit", "0")
    rc = d.p.wait(10) if d.pid else None
    check("restart: --restart-limit 0 -> first death ends the daemon", rc == 1, rc)


# ---------------------------------------------------------------- teardown

def t_teardown():
    d = Daemon("teardown")
    if not check("teardown: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    for n in ("s1", "s2", "s3"):
        d.ctl("start " + config(d.dir, n, ["sleep"]))
        started(d, n)
    pids = [d.hostpid(n) for n in ("main", "s1", "s2", "s3")]
    t0 = time.monotonic()
    os.kill(d.pid, signal.SIGKILL)
    check("teardown: kill -9 daemon -> all procs gone", wait_for(lambda: all(gone(p) for p in pids), 3), pids)
    check("teardown: ... within 1 s", time.monotonic() - t0 < 1.0, time.monotonic() - t0)
    rc = d.p.wait(5)
    check("teardown: launcher exits with 128+9", rc == 137, rc)

    d = Daemon("teardown2")
    started(d, "main")
    d.ctl("start " + config(d.dir, "s1", ["sleep"]))
    started(d, "s1")
    pids = [d.hostpid("main"), d.hostpid("s1")]
    lp = d.p.pid
    os.kill(lp, signal.SIGKILL)
    check("teardown: kill -9 of the launcher also takes the daemon and procs",
          wait_for(lambda: gone(d.pid) and all(gone(p) for p in pids), 3))
    d.p.wait(5)

    # 起動那一層清 cgroup 的時間（11-30【擬】）：daemon 走了以後，起動那一層清夾（刪 p-*、關 controller、搬回 scope、刪 daemon/）
    # 要多久。原本 controller 一個一個關，每寫一次都要等核心收完上一次關掉的（一次幾十 ms），這裡量到五次的中位數 50～95 ms、
    # 單次最短 37 ms；改成一次寫後這裡是 0～1 ms（剛起過 proc；閒了一陣子才停時多等核心一輪 RCU，約 20～40 ms）。
    # 跑五次取中位數，要在 50 ms 內（審查：20 ms 太貼近「閒一下才停」時核心多等一輪 RCU 的 20～35 ms；舊程式中位數 55～150 ms）
    def daemon_gone(pid):
        try:
            return gone(pid)
        except OSError:
            return True
    extra, rcs, left = [], [], []
    for i in range(5):
        d = Daemon("teardown-cg%d" % i)
        if not d.pid or not started(d, "main"):
            check("teardown: cgroup cleanup time: daemon up", False, d.err())
            d.stop()
            return
        cg = d.status().get("cgroup", "")
        if cg.startswith("off"):
            check("teardown: cgroup cleanup time: (skip) %s" % cg, True)
            d.stop()
            return
        for n in ("s1", "s2", "s3"):
            d.ctl("start " + config(d.dir, n, ["sleep"]))
            started(d, n)
        t_sig = time.monotonic()
        d.p.send_signal(signal.SIGTERM)
        t_d = None
        end = time.monotonic() + 10
        while d.p.poll() is None and time.monotonic() < end:
            if t_d is None and daemon_gone(d.pid):
                t_d = time.monotonic()
            time.sleep(0.001)
        t_l = time.monotonic()
        rcs.append(d.stop())
        extra.append((t_l - (t_d if t_d is not None else t_sig)) * 1000)   # 沒看到 daemon 先走：從送訊號算起（只會算多）
        if os.path.exists(cg):
            left.append(cg)
    med = sorted(extra)[len(extra) // 2]
    check("teardown: SIGTERM with 4 procs in their cgroups: the launcher exits 0 each time", rcs == [0] * 5, rcs)
    check("teardown: ... the launcher's cgroup cleanup after the daemon is gone: median of 5 < 50 ms (%s ms)" %
          " ".join("%.1f" % x for x in extra), med < 50, extra)
    check("teardown: ... its cgroup folders are gone", wait_for(lambda: not any(os.path.exists(c) for c in left), 5), left)


# ---------------------------------------------------------------- access

def t_access():
    """init 怎麼碰 daemon 的目錄：天空裡的 /aos、零 caps（daemon_access ptrace 11-26 收掉，寫了起不來）。"""
    # init 的設定自己寫了 AOS_ROOT 與舊名 AOS_DAEMON：AOS_ROOT 照樣是 daemon_path（/aos），AOS_DAEMON 是一般變數
    d = Daemon("access", init_extra={"env": {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/",
                                             "AOS_ROOT": "/bogus", "AOS_DAEMON": "/old"}})
    if not check("access: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    s = d.status()
    check("access: status says init_access: mount /aos", s.get("init_access") == "mount /aos", s)
    hp = d.hostpid("main")
    c = caps_of(hp)
    check("access: mount mode: init has zero capabilities (inh, prm, eff, bnd, amb)", not any(c.values()), c)
    kt = init_file(d)
    check("access: AOS_ROOT=/aos, reads /aos/status", kt.startswith("ok pid_ns: 1") and "\nroot /aos\n" in kt, kt)
    check("access: ... and cannot read /proc/1/cwd (EACCES)", "\nproc1 err EACCES\n" in kt, kt)
    table = [l.split() for l in d.fact("main", "ns").splitlines()]
    cg_on = not s.get("cgroup", "off").startswith("off")
    check("access: init's ns table has 'aos - /aos rw'%s" % (" and the cgroup line" if cg_on else ""),
          ["aos", "-", "/aos", "rw"] in table and (not cg_on or ["cgroup", s["cgroup"], "/cgroup", "rw"] in table), table)
    check("access: ns_check ok", d.fact("main", "ns_check") == "ok\n", d.fact("main", "ns_check"))
    mi = [l.split() for l in read("/proc/%d/mountinfo" % hp).splitlines()]
    aos = [l for l in mi if l[4] == "/aos"]
    check("access: /aos in init's mountinfo is the daemon's FUSE mount",
          aos and aos[0][aos[0].index("-") + 1] == "fuse.aosproc", aos)
    check("access: init's locks say no capabilities, directory at /aos",
          "capabilities: none" in d.fact("main", "locks") and "daemon directory: /aos" in d.fact("main", "locks"),
          d.fact("main", "locks"))
    a = d.ask("/aos")
    check("access: init lists /aos", a == "ok .aos ctl events procs status", a)
    cw = config(d.dir, "w", ["sleep"], locks={"cgroup": {"pids.max": "20"}} if cg_on else {})
    a = d.ask("ctl start " + cw)
    check("access: init writes 'start' into /aos/ctl; when the write returns the proc is alive",
          a == "ok" and d.fact("w", "state") == "alive\n", a)
    a = d.ask("/aos/procs/w/state")
    check("access: init reads /aos/procs/w/state", a == "ok alive|", a)
    a = d.ask("ctl start /nonexistent/x.json")
    check("access: init's failing start is EIO", a == "err EIO", a)
    a = d.ask("/aos/status")
    check("access: ... and the reason is in /aos/status", a and "aos_ctl_state: failed" in a.replace("|", "\n"), a)
    if cg_on:
        a = d.ask("/aos/procs/w/cgroup/pids.max")
        check("access: init follows procs/w/cgroup (relative link to /cgroup) and reads pids.max", a == "ok 20|", a)
    a = d.ask("ctl umount main /aos")
    check("access: ctl umount of /aos in init's ns is refused (EINVAL)", a == "err EINVAL", a)
    a = d.ask("ctl mount main /usr /aos")
    check("access: ctl mount over /aos is refused (EINVAL)", a == "err EINVAL" and
          d.status().get("aos_ctl_error", "").startswith("PathReserved"), (a, d.status().get("aos_ctl_error")))
    a = d.ask("ctl kill w KILL")
    wait_for(lambda: d.fact("w", "state") == "dead\n", 5)
    a2 = d.ask("ctl forget w")
    check("access: init kills and forgets; /aos/procs/w is gone for it", a == "ok" and a2 == "ok" and
          d.ask("/aos/procs/w") == "err ENOENT", (a, a2))
    # 非 init 的：沒有 /aos、讀不到 /proc/1/cwd、沒有 AOS_ROOT
    d.ctl("start " + config(d.dir, "np", ["probe", "/out", "np", "/aos", "/proc/1/cwd/status", "env:AOS_ROOT",
                                           "env:AOS_NAME", "/cgroup"]))
    res = wait_for(lambda: os.path.exists(os.path.join(d.dir, "np.txt")) and read(os.path.join(d.dir, "np.txt")), 5) or ""
    got = {l.split(" ")[0]: " ".join(l.split(" ")[1:]) for l in res.strip().splitlines()}
    check("access: non-main proc has no /aos", got.get("/aos") == "err ENOENT", got)
    check("access: non-main proc has no /cgroup", got.get("/cgroup") == "err ENOENT", got)
    check("access: non-main proc cannot read /proc/1/cwd", got.get("/proc/1/cwd/status") == "err EACCES", got)
    check("access: non-main proc gets no AOS_ROOT (but gets AOS_NAME)",
          got.get("env:AOS_ROOT") == "err unset" and got.get("env:AOS_NAME") == "ok np", got)
    # 設定裡寫了 AOS_ROOT、AOS_NAME：拿掉（AOS_NAME 換成 daemon 給的）；舊名 AOS_DAEMON（11-26～11-30 的名字）照傳【擬】
    d.ctl("start " + config(d.dir, "np2", ["probe", "/out", "np2", "env:AOS_ROOT", "env:AOS_NAME", "env:AOS_DAEMON"],
                            env={"PATH": "/usr/bin:/bin", "AOS_ROOT": "/bogus", "AOS_NAME": "fake", "AOS_DAEMON": "/old"}))
    res = wait_for(lambda: os.path.exists(os.path.join(d.dir, "np2.txt")) and read(os.path.join(d.dir, "np2.txt")), 5) or ""
    got = {l.split(" ")[0]: " ".join(l.split(" ")[1:]) for l in res.strip().splitlines()}
    check("access: a config that sets AOS_ROOT for a non-main proc has it removed; AOS_NAME is the daemon's; "
          "the old name AOS_DAEMON is an ordinary variable",
          got.get("env:AOS_ROOT") == "err unset" and got.get("env:AOS_NAME") == "ok np2" and
          got.get("env:AOS_DAEMON") == "ok /old", got)
    bad = config(d.dir, "dacc", ["sleep"], daemon_access="mount")
    r = d.ctl("start " + bad)
    check("access: daemon_access in a non-main config -> EIO, failed ConfigBad",
          r[0] == errno.EIO and r[1] == "failed" and "daemon_access" in (r[2] or ""), r)
    check("access: /proc/<PID>/cwd from outside still works", d.status().get("pid_ns") == "1")
    d.stop()

    # daemon_access ptrace 收掉了（使用者 11-26 定）：寫了就起不來；寫 mount 照收
    d = Daemon("access-ptrace", init_extra={"daemon_access": "ptrace"})
    rc = d.p.wait(10)
    check("access: init with daemon_access ptrace (removed) -> exit 2 and says it was removed",
          rc == 2 and "ptrace" in d.err() and "removed" in d.err(), (rc, d.err()[-300:]))
    d = Daemon("access-mountkey", init_extra={"daemon_access": "mount"})
    check("access: daemon_access mount is still taken (the only way)", d.pid and started(d, "main") and
          d.status().get("init_access") == "mount /aos", d.err())
    d.stop()

    # init 的天空自己用了 /aos：daemon 起不來，說明原因
    d = Daemon("access-clash", init_extra={"ns": base_ns(os.path.join(TMP, "access-clash")) + [ent("tmpfs", "/aos")]})
    rc = d.p.wait(10)
    check("access: init ns using /aos -> daemon exits 2 and says why", rc == 2 and "/aos" in d.err() and
          "daemon_path" in d.err(), (rc, d.err()[-300:]))

    # init 的 uid 不是 0：起不來
    d = Daemon("access-uid", init_extra={"uid": 5})
    rc = d.p.wait(10)
    check("access: init uid 5 -> daemon exits 2 and mentions uid 0", rc == 2 and "uid 0" in d.err(), (rc, d.err()[-300:]))


# ---------------------------------------------------------------- dirs

def t_dirs():
    """procs/<名>/ 是真的夾：start 時建、forget 時連同底下整個拿掉；同名再起看到新的。"""
    d = Daemon("dirs")
    if not check("dirs: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    c = config(d.dir, "x", ["sleep"])
    d.ctl("start " + c)
    p = d.root + "/procs/x"
    check("dirs: procs/x is a real directory, not a symlink", os.path.isdir(p) and not os.path.islink(p))
    want = {"name", "pid", "state", "exit", "started_at", "ended_at", "ns", "ns.json", "ns_check", "uid", "locks", "config", ".aos"}
    if not d.status().get("cgroup", "off").startswith("off"):
        want.add("cgroup")
    check("dirs: it holds the facts", set(os.listdir(p)) == want, sorted(os.listdir(p)))
    check("dirs: ls procs/ lists main and x", sorted(os.listdir(d.root + "/procs")) == ["main", "x"])
    hp1 = d.hostpid("x")
    os.stat(p + "/state")   # 讓核心快取這條路
    f = open(p + "/name")
    d.ctl("kill x KILL")
    wait_for(lambda: d.fact("x", "state") == "dead\n", 5)
    r = d.ctl("forget x")
    check("dirs: forget -> done and procs/x is gone at once (with what was under it)",
          r == (0, "done", "-") and not os.path.lexists(p) and not os.path.lexists(p + "/state"), r)
    check("dirs: ls procs/ lists only main", os.listdir(d.root + "/procs") == ["main"])
    check("dirs: a fact file opened before forget still reads", f.read() == "x\n")
    f.close()
    r = d.ctl("start " + c)
    check("dirs: same name again: new directory with the new proc", r == (0, "done", "-") and d.hostpid("x") != hp1)
    ok = True
    for i in range(10):
        n = "c%d" % i
        if d.ctl("start " + config(d.dir, n, ["exit", "0"]))[1] != "done":
            ok = False
        wait_for(lambda: d.fact(n, "state") == "dead\n", 5)
        if d.ctl("forget " + n)[1] != "done" or os.path.lexists(d.root + "/procs/" + n):
            ok = False
    check("dirs: 10 start/forget rounds, each directory made and removed", ok)
    check("dirs: procs/ is back to main and x", sorted(os.listdir(d.root + "/procs")) == ["main", "x"],
          os.listdir(d.root + "/procs"))
    check("dirs: status counts 2 procs", d.status().get("procs") == "2")
    d.stop()


def t_stdio():
    """proc 的 stdout／stderr 沒設就是 /dev/null（使用者 11-26 定）；設了的那條進檔，另一條仍無處去。"""
    d = Daemon("stdio", ["ichatter", "/out"])
    if not check("stdio: daemon up", d.pid, d.err()):
        return
    started(d, "main")
    errs = d.err()
    r = d.ctl("start " + config(d.dir, "plain", ["chatter", "/out"]))
    done = os.path.join(d.dir, "chatter.done")
    wait_for(lambda: os.path.exists(done), 5)
    check("stdio: proc without stdout/stderr started and wrote", r == (0, "done", "-") and os.path.exists(done), r)
    time.sleep(0.2)
    check("stdio: its output is not in the daemon's stderr", "CHATTER" not in d.err(), d.err()[-300:])
    check("stdio: init without stdout/stderr is silent too", "CHATTER" not in errs and "CHATTER" not in d.err())
    hp = d.hostpid("plain")
    fds = [os.readlink("/proc/%d/fd/%d" % (hp, i)) for i in (0, 1, 2)]
    check("stdio: fds 0, 1, 2 are all /dev/null", fds == ["/dev/null"] * 3, fds)
    kfds = [os.readlink("/proc/%d/fd/%d" % (d.hostpid("main"), i)) for i in (0, 1, 2)]
    check("stdio: init fds 0, 1, 2 are all /dev/null", kfds == ["/dev/null"] * 3, kfds)
    os.unlink(done)
    fo = os.path.join(d.dir, "only-out.log")
    r = d.ctl("start " + config(d.dir, "oo", ["chatter", "/out"], stdout=fo))
    wait_for(lambda: os.path.exists(done), 5)
    time.sleep(0.2)
    check("stdio: with stdout set the output lands in the file, stderr goes nowhere",
          r == (0, "done", "-") and read(fo) == "CHATTER-OUT\n" and "CHATTER" not in d.err(), (r, read(fo) if os.path.exists(fo) else None))
    fe = [os.readlink("/proc/%d/fd/%d" % (d.hostpid("oo"), i)) for i in (1, 2)]
    check("stdio: ... fd 2 is /dev/null", fe[1] == "/dev/null" and fe[0] == fo, fe)
    os.unlink(done)
    fe2 = os.path.join(d.dir, "only-err.log")
    r = d.ctl("start " + config(d.dir, "oe", ["chatter", "/out"], stderr=fe2))
    wait_for(lambda: os.path.exists(done), 5)
    time.sleep(0.2)
    check("stdio: with only stderr set it lands in the file, stdout goes nowhere",
          r == (0, "done", "-") and read(fe2) == "CHATTER-ERR\n" and "CHATTER" not in d.err(), r)
    check("stdio: the daemon's stdout stays at the export line only", d.line.startswith("export AOS_ROOT="))
    d.stop()


# ---------------------------------------------------------------- outeof（印完 export 那行就放開 stdout，使用者 11-30「都按照推薦」甲【擬】）

def fd_link(pid, n):
    try:
        return os.readlink("/proc/%d/fd/%d" % (pid, n))
    except OSError as e:
        return "err " + errno.errorcode.get(e.errno, str(e.errno))


def kids(pid):
    try:
        return [int(x) for x in read("/proc/%d/task/%d/children" % (pid, pid)).split()]
    except OSError:
        return []


def ppid(pid):
    try:
        st = read("/proc/%d/stat" % pid)
        return int(st[st.rfind(")") + 2:].split()[1])
    except OSError:
        return None


def stop_launcher(lp, dp, timeout=10.0):
    """不是自己的孩子的起動那一層：送 SIGTERM，等它與 daemon 都不見；回 True／False。"""
    try:
        os.kill(lp, signal.SIGTERM)
    except ProcessLookupError:
        pass
    return bool(wait_for(lambda: gone(lp) and (dp is None or gone(dp)), timeout))


def t_outeof():
    """export 那行印完，起動那一層與 daemon 都把 fd 1 換成 /dev/null：讀 stdout 的人讀到那一行就到 EOF，
    eval "$(aos-daemon …)" 會回來；stdout 是檔、是管子、關著都照常起、照常停。"""
    dd = os.path.join(TMP, "outeof")
    os.makedirs(dd, exist_ok=True)
    kcfg = config(dd, "main", ["init", "/out"])
    dj = write_json(os.path.join(dd, "daemon.json"), {"init": "main.json"})
    err = os.path.join(dd, "daemon.err")

    # ---- 管子：讀到 EOF，只有一行；daemon 照跑；之後 SIGTERM 起動那一層照常停
    p = subprocess.Popen([BIN, dj], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, stderr=open(err, "w"))
    STARTED.append((p, None))
    fd = p.stdout.fileno()
    buf, eof, end = b"", False, time.monotonic() + 10
    while time.monotonic() < end:
        r, _, _ = select.select([fd], [], [], 0.05)
        if r:
            c = os.read(fd, 4096)
            if not c:
                eof = True
                break
            buf += c
    m = re.fullmatch(rb"export AOS_ROOT=/proc/(\d+)/cwd\n", buf)
    dp = int(m.group(1)) if m else None
    check("outeof: stdout is a pipe: reading it reaches EOF within 10 s, after exactly one line (the export line)",
          eof and m, (eof, buf[:200], read(err)[-300:]))
    if not dp:
        p.kill()
        p.wait(5)
        return
    root = "/proc/%d/cwd" % dp
    check("outeof: ... the launcher and the daemon are still running, status reads, init is up",
          p.poll() is None and not gone(dp) and "pid_host: %d" % dp in read(root + "/status") and
          wait_for(lambda: read(root + "/procs/main/state") == "alive\n", 5), (p.poll(), read(err)[-300:]))
    lf, df = fd_link(p.pid, 1), fd_link(dp, 1)
    check("outeof: ... fd 1 of the launcher and of the daemon is now /dev/null (fd 2 unchanged: the log file)",
          lf == "/dev/null" and df == "/dev/null" and fd_link(p.pid, 2) == err and fd_link(dp, 2) == err, (lf, df))
    hp = int(re.search(r"host: (\d+)", read(root + "/procs/main/pid")).group(1))
    check("outeof: ... init's fd 1 is /dev/null as before", fd_link(hp, 1) == "/dev/null", fd_link(hp, 1))
    r = subprocess.run(["sh", "-c", 'echo "start $0" > "$1/ctl"', config(dd, "w", ["sleep"]), root], capture_output=True, timeout=30)
    check("outeof: ... start through ctl still works after stdout was let go",
          r.returncode == 0 and wait_for(lambda: read(root + "/procs/w/state") == "alive\n", 5), r.stderr[-200:])
    p.send_signal(signal.SIGTERM)
    try:
        rc = p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = None
    check("outeof: ... SIGTERM to the launcher: exits 0, daemon gone, the log has the usual last line",
          rc == 0 and wait_for(lambda: gone(dp), 3) and "exiting (got SIGTERM" in read(err), (rc, read(err)[-300:]))

    # ---- eval "$(aos-daemon … &)" 與 eval "$( (aos-daemon … &) | head -n 1)"：在 10 秒內回來、AOS_ROOT 用得了。
    # 不帶 & 的 eval "$(aos-daemon …)" 照樣不回來：sh、bash、zsh 的 $(…) 讀到 EOF 之後還要等裡面那個行程結束（拿它的退出碼），
    # 而起動那一層要一直在（轉訊號、收尾）——放開 stdout 只解決「讀不到 EOF」那一半，見 README。
    # 第二種以前就回得來（daemon 的 stdout 是到 head 的管子，不是 $(…) 那條），留著當不退步的檢查。
    # 第二種 $( 後面要空一格：`$((` 在 dash（Ubuntu 的 sh）會被當成算術開頭，語法錯
    for label, sub in (("eval \"$(aos-daemon DAEMON_CONFIG &)\"", '"$0" "$1" 2>"$2" &'),
                       ("eval \"$( (aos-daemon DAEMON_CONFIG &) | head -n 1)\"", ' ("$0" "$1" 2>"$2" &) | head -n 1')):
        script = 'eval "$(%s)"; echo "root=$AOS_ROOT"; grep pid_host "$AOS_ROOT/status"' % sub
        t0 = time.monotonic()
        q = subprocess.Popen(["sh", "-c", script, BIN, dj, err], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             start_new_session=True)
        try:
            so, se = q.communicate(timeout=10)
            took = time.monotonic() - t0
        except subprocess.TimeoutExpired:
            took = None
            os.killpg(q.pid, signal.SIGTERM)
            so, se = q.communicate(timeout=10)
        m = re.search(r"^root=/proc/(\d+)/cwd$", so or "", re.M)
        dp = int(m.group(1)) if m else None
        lp = ppid(dp) if dp else None
        if lp:
            OTHER_LAUNCHERS.append(lp)
        check("outeof: sh -c '%s; …' returns (%s s) with a usable AOS_ROOT (status says the same PID)" %
              (label, "%.2f" % took if took is not None else "not within 10"),
              took is not None and q.returncode == 0 and dp and ("pid_host: %d" % dp) in so, (q.returncode, so, se[-200:]))
        if dp:
            check("outeof: ... the daemon keeps running after the shell is gone; SIGTERM to its launcher (PID %s) stops both" % lp,
                  lp and not gone(dp) and stop_launcher(lp, dp), (lp, read(err)[-300:]))

    # ---- stdout 是檔：檔裡只有那一行；照常停
    of = os.path.join(dd, "out.txt")
    with open(of, "w") as fo:
        p = subprocess.Popen([BIN, dj], stdout=fo, stdin=subprocess.DEVNULL, stderr=open(err, "w"))
    STARTED.append((p, None))
    line = wait_for(lambda: read(of) if read(of).endswith("\n") else None, 10) or ""
    m = re.fullmatch(r"export AOS_ROOT=/proc/(\d+)/cwd\n", line)
    dp = int(m.group(1)) if m else None
    ok = dp and wait_for(lambda: read("/proc/%d/cwd/procs/main/state" % dp) == "alive\n", 5)
    lf, df = fd_link(p.pid, 1), fd_link(dp, 1) if dp else None
    p.send_signal(signal.SIGTERM)
    try:
        rc = p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = None
    check("outeof: stdout is a file: it holds just the export line; fd 1 of launcher and daemon became /dev/null; SIGTERM -> exit 0",
          ok and read(of) == line and lf == "/dev/null" and df == "/dev/null" and rc == 0, (read(of), lf, df, rc, read(err)[-300:]))

    # ---- stdout 關著（>&-）：起得來、ctl 照用、fd 1 是 /dev/null（不是 daemon 自己握的 fd）、照常停
    p = subprocess.Popen(["sh", "-c", 'exec "$0" "$1" >&- 2>"$2"', BIN, dj, err], stdin=subprocess.DEVNULL)
    STARTED.append((p, None))
    dp = wait_for(lambda: ([k for k in kids(p.pid) if os.path.exists("/proc/%d/cwd/status" % k)] or [None])[0], 10)
    ok = dp and wait_for(lambda: read("/proc/%d/cwd/procs/main/state" % dp) == "alive\n", 5)
    df = fd_link(dp, 1) if dp else None
    r = subprocess.run(["sh", "-c", 'echo "start $0" > "$1/ctl"', config(dd, "w2", ["sleep"]), "/proc/%s/cwd" % dp],
                       capture_output=True, timeout=30) if dp else None
    ok2 = r is not None and r.returncode == 0 and wait_for(lambda: read("/proc/%d/cwd/procs/w2/state" % dp) == "alive\n", 5)
    p.send_signal(signal.SIGTERM)
    try:
        rc = p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = None
    check("outeof: stdout closed (>&-): the daemon starts, init is up, start through ctl works, SIGTERM -> exit 0",
          ok and ok2 and rc == 0 and dp and wait_for(lambda: gone(dp), 3), (dp, ok, ok2, rc, read(err)[-300:]))
    check("outeof: ... the daemon's fd 1 is /dev/null (not one of the fds it keeps, e.g. /proc)", df == "/dev/null", df)



# ---------------------------------------------------------------- dconf（daemon 設定檔，使用者 11-26 定）
    t_outeof_null()


def t_outeof_null():
    """審查（11-30）低 1、低 2：呼叫者這邊的 /dev/null 不是那個裝置（是 FIFO、是一般檔）或根本沒有時，照樣起得來、
    stdout 照樣放開（讀的人讀到一行就 EOF），不會卡在開 /dev/null 上，也不會寫進那個檔。"""
    if subprocess.run(["unshare", "-Urm", "true"], capture_output=True).returncode != 0:
        check("outeof: (skip) odd /dev/null cases: unshare -Urm does not work here", True)
        return
    for mode, setup in (("fifo", 'mkfifo "$D/n"; mount --bind "$D/n" /dev/null'),
                        ("file", ': > "$D/n"; mount --bind "$D/n" /dev/null'),
                        ("none", 'mkdir "$D/rd"; mount --rbind /dev "$D/rd"; mount -t tmpfs none /dev; : > /dev/fuse; '
                                 'mount --bind "$D/rd/fuse" /dev/fuse')):
        dd = os.path.join(TMP, "outeof-" + mode)
        os.makedirs(dd, exist_ok=True)
        dj = write_json(os.path.join(dd, "d.json"), {"cgroup": "off", "subuid": "off"})
        err = os.path.join(dd, "daemon.err")
        p = subprocess.Popen(["unshare", "-Urm", "--propagation", "private", "sh", "-c",
                              'D="$2"; ' + setup + '; exec "$0" "$1" 2>"$D/daemon.err" </proc/self/fd/0', BIN, dj, dd],
                             stdout=subprocess.PIPE, stdin=subprocess.PIPE)
        STARTED.append((p, None))
        fd = p.stdout.fileno()
        buf, eof, end = b"", False, time.monotonic() + 5
        while time.monotonic() < end:
            r, _, _ = select.select([fd], [], [], 0.05)
            if r:
                c = os.read(fd, 4096)
                if not c:
                    eof = True
                    break
                buf += c
        m = re.fullmatch(rb"export AOS_ROOT=/proc/(\d+)/cwd\n", buf)
        check("outeof: /dev/null in the caller's namespace is %s: the daemon comes up, one line then EOF within 5 s" %
              {"fifo": "a FIFO", "file": "a regular file", "none": "missing"}[mode], eof and m, (eof, buf[:200], read(err)[-300:]))
        if p.poll() is None:
            p.send_signal(signal.SIGTERM)
        try:
            rc = p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(5)
            rc = None
        check("outeof: ... (%s) SIGTERM to the launcher: exits 0" % mode, rc == 0, (rc, read(err)[-300:]))
        if mode == "file":
            check("outeof: ... nothing was written into the file bound at /dev/null", read(os.path.join(dd, "n")) == "",
                  read(os.path.join(dd, "n"))[:200])
        p.stdout.close()
        p.stdin.close()

def t_dconf():
    d = Daemon("dconf-flags")
    if not check("dconf: flags-only start still works", d.pid, d.err()):
        return
    s = d.status()
    check("dconf: flags only -> status config is -", s.get("config") == "-", s.get("config"))
    check("dconf: defaults: exit_grace 0 s, on_parent_death exit", s.get("exit_grace") == "0 s" and
          s.get("on_parent_death") == "exit", s)
    cg_on = not s.get("cgroup", "off").startswith("off")
    d.stop()

    # init 給絕對路徑
    dd = os.path.join(TMP, "dconf-abs")
    dj = write_json(os.path.join(dd, "daemon.json"), {"init": os.path.join(dd, "main.json")})
    d = Daemon("dconf-abs", args=[dj])
    if check("dconf: daemon.json with an absolute init path", d.pid and started(d, "main"), d.err()):
        s = d.status()
        check("dconf: status config is the daemon config path", s.get("config") == dj, s.get("config"))
        check("dconf: procs/main/config is init path", d.fact("main", "config") == os.path.join(dd, "main.json") + "\n",
              d.fact("main", "config"))
        check("dconf: cgroup auto still works with a daemon config (re-exec carried it)",
              s.get("cgroup", "off").startswith("off") != cg_on, s.get("cgroup"))
        check("dconf: SIGTERM -> exit 0", d.stop() == 0)

    # init 給相對路徑：從 daemon 設定檔的夾算，不是從 cwd
    dd = os.path.join(TMP, "dconf-rel")
    os.makedirs(os.path.join(dd, "k"), exist_ok=True)
    config(os.path.join(dd, "k"), "main", ["init", "/out"])
    dj = write_json(os.path.join(dd, "daemon.json"), {"init": "k/main.json"})
    d = Daemon("dconf-rel", args=[dj], cwd="/")
    if check("dconf: relative init path is relative to the daemon config's folder (cwd /)", d.pid and started(d, "main"), d.err()):
        check("dconf: ... procs/main/config shows the resolved path",
              d.fact("main", "config") == os.path.join(dd, "k", "main.json") + "\n", d.fact("main", "config"))
        check("dconf: ... that init is the one running", bool(wait_for(lambda: [n for n in os.listdir(os.path.join(dd, "k"))
                                                                               if n.startswith("init-")], 5)))
        d.stop()

    # daemon 設定檔本身給相對路徑（從 cwd 算），status 寫絕對路徑；經 systemd-run 重跑時也帶得過去
    dd = os.path.join(TMP, "dconf-relconf")
    write_json(os.path.join(dd, "daemon.json"), {"init": "main.json"})
    d = Daemon("dconf-relconf", args=["daemon.json"], cwd=dd)
    if check("dconf: daemon config given as a relative path", d.pid and started(d, "main"), d.err()):
        s = d.status()
        check("dconf: ... status config is absolute", s.get("config") == os.path.join(dd, "daemon.json"), s.get("config"))
        check("dconf: ... and cgroup is the same as with flags", s.get("cgroup", "off").startswith("off") != cg_on, s.get("cgroup"))
        d.stop()

    # 內嵌的 init 設定
    dd = os.path.join(TMP, "dconf-inline")
    os.makedirs(dd, exist_ok=True)
    kc = {"name": "inl", "argv": ["/usr/bin/python3", "/toys/toys.py", "init", "/out"], "ns": base_ns(dd)}
    dj = write_json(os.path.join(dd, "daemon.json"), {"init": kc})
    d = Daemon("dconf-inline", args=[dj])
    if check("dconf: inline init object starts", d.pid and started(d, "inl"), d.err()):
        check("dconf: ... status init is its name", d.status().get("init") == "inl", d.status())
        check("dconf: ... procs/inl/config is '<daemon.json>#/init'", d.fact("inl", "config") == dj + "#/init\n",
              d.fact("inl", "config"))
        kt = init_file(d)
        check("dconf: ... and it reads $AOS_ROOT/status", kt.startswith("ok pid_ns: 1"), kt)
        d.stop()

    # 設定檔的值，與命令列蓋過它
    dd = os.path.join(TMP, "dconf-vals")
    vals = {"init": "main.json", "on_init_exit": "exit", "restart_limit": 2, "restart_window": 30, "exit_grace": 1.5,
            "on_parent_death": "stay", "cgroup": "off", "subuid": "off", "on_restart_limit": "stay", "exit_code": "own"}
    dj = write_json(os.path.join(dd, "daemon.json"), vals)
    d = Daemon("dconf-vals", args=[dj])
    if check("dconf: every key read from the file", d.pid and started(d, "main"), d.err()):
        s = d.status()
        check("dconf: status shows the file's values (on_init_exit, restart_limit, on_restart_limit, exit_code, exit_grace, "
              "on_parent_death, cgroup, subuid)",
              s.get("on_init_exit") == "exit" and s.get("restart_limit") == "2 deaths within 30 s" and
              s.get("on_restart_limit") == "stay" and s.get("exit_code") == "own" and
              s.get("exit_grace") == "1.5 s" and s.get("on_parent_death") == "stay" and
              s.get("cgroup") == 'off ("cgroup": "off" in the daemon config)' and s.get("subuid") == "none", s)
        check("dconf: ... SIGTERM -> exit 0", d.stop() == 0)
    d = Daemon("dconf-vals", args=[dj, "--on-init-exit", "restart", "--restart-limit", "7", "--exit-grace", "0",
                                   "--on-parent-death", "exit", "--cgroup", "auto", "--on-restart-limit", "exit",
                                   "--exit-code", "init"])
    if check("dconf: flags override the file", d.pid and started(d, "main"), d.err()):
        s = d.status()
        check("dconf: ... status shows the flags' values and keeps the rest from the file",
              s.get("on_init_exit") == "restart" and s.get("restart_limit") == "7 deaths within 30 s" and
              s.get("on_restart_limit") == "exit" and s.get("exit_code") == "init" and
              s.get("exit_grace") == "0 s" and s.get("on_parent_death") == "exit" and s.get("subuid") == "none", s)
        check("dconf: ... --cgroup auto beats \"cgroup\": \"off\" (and the flags survive the re-exec)",
              s.get("cgroup", "off").startswith("off") != cg_on, s.get("cgroup"))
        d.stop()

    # --init 蓋過 "init"
    dd = os.path.join(TMP, "dconf-kflag")
    os.makedirs(dd, exist_ok=True)
    kflag = config(dd, "kflag", ["init", "/out"])
    dj = write_json(os.path.join(dd, "daemon.json"), {"init": "main.json"})
    d = Daemon("dconf-kflag", args=[dj, "--init", kflag])
    if check("dconf: --init beats \"init\" in the file", d.pid and started(d, "kflag") and
             d.status().get("init") == "kflag" and not os.path.exists(d.root + "/procs/main"), d.err()):
        d.stop()

    # 起不來：退出碼 2，stderr 說明
    dd = os.path.join(TMP, "dconf-bad")
    os.makedirs(dd, exist_ok=True)
    config(dd, "main", ["init", "/out"])
    cases = [
        ("unknown key", {"init": "main.json", "colour": "red"}, 'unknown key "colour"'),
        ("restart_limit as a string", {"init": "main.json", "restart_limit": "5"}, "restart_limit"),
        ("restart_limit not an integer", {"init": "main.json", "restart_limit": 2.5}, "restart_limit"),
        ("on_init_exit bad value", {"init": "main.json", "on_init_exit": "maybe"}, "on_init_exit"),
        ("negative exit_grace", {"init": "main.json", "exit_grace": -1}, "exit_grace"),
        ("exit_grace as a string", {"init": "main.json", "exit_grace": "2"}, "exit_grace"),
        ("on_parent_death bad value", {"init": "main.json", "on_parent_death": "linger"}, "on_parent_death"),
        ("cgroup bad value", {"init": "main.json", "cgroup": True}, "cgroup"),
        ("init a number", {"init": 5}, '"init"'),
                ("not JSON", "{", "not JSON"),
        # 跟 proc 設定同一套查法（json_problem，審查 L3）：重複的鍵、太深都拒
        ("duplicate key", '{"init": "main.json", "init": 5}', 'duplicate key "init"'),
        ("nested 100 deep", '{"init": "main.json", "x": ' + "[" * 100 + "]" * 100 + "}", "nested deeper"),
        ("top level not an object", [], "object"),
        ("init file missing", {"init": "nope.json"}, "cannot read"),
        ("inline init without argv", {"init": {"name": "x"}}, "ConfigBad"),
    ]
    for i, (what, obj, word) in enumerate(cases):
        p = write_json(os.path.join(dd, "bad%d.json" % i), obj)
        r = subprocess.run([BIN, p], capture_output=True, text=True, timeout=20, cwd="/")
        check("dconf: %s -> exit 2 with a message" % what, r.returncode == 2 and word in r.stderr, (r.returncode, r.stderr[-300:]))
    good = os.path.join(dd, "bad0.json")
    for what, argv, word in [
        ("unreadable daemon config", ["/nonexistent/daemon.json"], "cannot read"),
        ("two daemon configs", [good, good], "only one"),
        ("--exit-grace not a number", ["--init", os.path.join(dd, "main.json"), "--exit-grace", "abc"], "--exit-grace"),
        ("--exit-grace negative", ["--init", os.path.join(dd, "main.json"), "--exit-grace", "-1"], "--exit-grace"),
        ("--on-parent-death bad value", ["--init", os.path.join(dd, "main.json"), "--on-parent-death", "maybe"], "--on-parent-death"),
    ]:
        r = subprocess.run([BIN, *argv], capture_output=True, text=True, timeout=20, cwd="/")
        check("dconf: %s -> exit 2 with a message" % what, r.returncode == 2 and word in r.stderr, (r.returncode, r.stderr[-300:]))


# ---------------------------------------------------------------- grace（結束寬限 exit_grace，使用者 11-26 定）

def stop_timed(d, sig=signal.SIGTERM, timeout=15):
    t0 = time.monotonic()
    d.p.send_signal(sig)
    try:
        rc = d.p.wait(timeout)
    except subprocess.TimeoutExpired:
        rc = None
    return rc, time.monotonic() - t0


def init_up(d):
    """init（toys.py init／igrace）alive 而且寫了 init-<PID>.txt（訊號處理已經裝好）。"""
    return started(d, "main") and init_file(d).startswith("ok")


def t_grace():
    d = Daemon("grace-clean", ["igrace", "/out", "clean"], "--exit-grace", "5")
    if not check("grace: daemon up with --exit-grace 5", d.pid and init_up(d), d.err()):
        return
    check("grace: status exit_grace: 5 s", d.status().get("exit_grace") == "5 s", d.status())
    d.ctl("start " + config(d.dir, "s1", ["sleep"]))
    started(d, "s1")
    pids = [d.hostpid("main"), d.hostpid("s1")]
    rc, el = stop_timed(d)
    check("grace: init that cleans up on SIGTERM: cleanup done, daemon exits 0",
          rc == 0 and os.path.exists(os.path.join(d.dir, "cleanup")), (rc, d.err()[-400:]))
    check("grace: ... stopped waiting as soon as init exited (%.1f s < 3 s of 5)" % el, el < 3, el)
    check("grace: ... the other procs were killed too", wait_for(lambda: all(gone(p) for p in pids), 3), pids)
    check("grace: ... init was not restarted", d.err().count("started main") == 1, d.err()[-400:])

    d = Daemon("grace-ignore", ["igrace", "/out", "ignore"], "--exit-grace", "2")
    init_up(d)
    d.ctl("start " + config(d.dir, "s1", ["sleep"]))
    started(d, "s1")
    pids = [d.hostpid("main"), d.hostpid("s1")]
    t0 = time.monotonic()
    d.p.send_signal(signal.SIGTERM)
    time.sleep(1.0)
    check("grace: during the grace only init got SIGTERM: init and other procs still alive, daemon still up",
          d.p.poll() is None and not any(gone(p) for p in pids) and d.status().get("pid_ns") == "1")
    try:
        rc = d.p.wait(10)
    except subprocess.TimeoutExpired:
        rc = None
    el = time.monotonic() - t0
    check("grace: init ignoring SIGTERM with --exit-grace 2: daemon exits 0 after about 2 s (%.2f s)" % el,
          rc == 0 and 1.8 <= el < 4, (rc, el))
    check("grace: ... then everything was killed", wait_for(lambda: all(gone(p) for p in pids), 3), pids)
    check("grace: ... and says why", "still running after exit_grace 2 s" in d.err(), d.err()[-300:])

    d = Daemon("grace-die", ["igrace", "/out", "die"], "--exit-grace", "5")
    init_up(d)
    rc, el = stop_timed(d)
    check("grace: init exiting with 3 during the grace is not restarted (on_init_exit restart); daemon exits 0 at once",
          rc == 0 and el < 2.5 and d.err().count("started main") == 1 and os.path.exists(os.path.join(d.dir, "term")),
          (rc, el, d.err()[-300:]))

    d = Daemon("grace-ctl", ["igrace", "/out", "ctl"], "--exit-grace", "5")
    init_up(d)
    d.ctl("start " + config(d.dir, "w", ["sleep"]))
    started(d, "w")
    rc, el = stop_timed(d)
    res = read(os.path.join(d.dir, "cleanup")).strip() if os.path.exists(os.path.join(d.dir, "cleanup")) else None
    check("grace: init uses ctl (kill, forget) during the grace", res == "ok ok err ENOENT" and rc == 0 and el < 4,
          (res, rc, el))

    d = Daemon("grace-stay", ["igrace", "/out", "stay"], "--exit-grace", "3")
    init_up(d)
    d.ctl("start " + config(d.dir, "s1", ["sleep"]))
    started(d, "s1")
    t0 = time.monotonic()
    d.p.send_signal(signal.SIGTERM)
    wait_for(lambda: os.path.exists(os.path.join(d.dir, "term")), 3)
    r = d.ctl("start " + config(d.dir, "s2", ["sleep"]))
    check("grace: ctl from outside works during the grace (start)", r == (0, "done", "-") and started(d, "s2"), r)
    a = d.ask("ctl kill s1 KILL")
    check("grace: init's ctl works during the grace (kill)", a == "ok" and wait_for(lambda: d.fact("s1", "state") == "dead\n", 3), a)
    d.p.send_signal(signal.SIGTERM)   # 寬限裡再來一次：不管，照樣等到時間到
    time.sleep(0.5)
    check("grace: a second SIGTERM during the grace does not cut it short", d.p.poll() is None and time.monotonic() - t0 < 2.8)
    s2 = d.hostpid("s2")
    try:
        rc = d.p.wait(10)
    except subprocess.TimeoutExpired:
        rc = None
    el = time.monotonic() - t0
    check("grace: ... daemon exits 0 after the 3 s (%.2f s), procs gone" % el, rc == 0 and 2.8 <= el < 5 and
          wait_for(lambda: gone(s2), 3), (rc, el))

    d = Daemon("grace-zero", ["igrace", "/out", "clean"])
    init_up(d)
    kp = d.hostpid("main")
    rc, el = stop_timed(d)
    check("grace: --exit-grace 0 (default): SIGTERM to init then SIGKILL at once, no cleanup, exit 0",
          rc == 0 and el < 1.5 and not os.path.exists(os.path.join(d.dir, "cleanup")) and wait_for(lambda: gone(kp), 3),
          (rc, el))

    d = Daemon("grace-int", ["igrace", "/out", "clean"], "--exit-grace", "5")
    init_up(d)
    rc, el = stop_timed(d, signal.SIGINT)
    check("grace: SIGINT gets the same grace", rc == 0 and os.path.exists(os.path.join(d.dir, "cleanup")) and el < 3, (rc, el))

    d = Daemon("grace-kexit", ["exit", "4"], "--on-init-exit", "exit", "--exit-grace", "5")
    t0 = time.monotonic()
    rc = d.p.wait(10) if d.pid else None
    check("grace: init already dead (on_init_exit exit): no grace, exits with its code 4 at once",
          rc == 4 and time.monotonic() - t0 < 3, rc)
    d = Daemon("grace-klimit", ["exit", "3"], "--restart-limit", "0", "--exit-grace", "5")
    t0 = time.monotonic()
    rc = d.p.wait(10) if d.pid else None
    check("grace: restart limit reached: no grace, exits 1 at once", rc == 1 and time.monotonic() - t0 < 3, rc)


# ---------------------------------------------------------------- pdeath（on_parent_death，使用者 11-26 定）

def our_scope_names():
    """proto8 的 daemon 也叫 aos-daemon，所以只認「aos-daemon-<我們起過的 PID>.scope」。"""
    return {"aos-daemon-%d.scope" % p.pid for p, _ in STARTED} | {"aos-daemon-%d.scope" % x for x in OTHER_LAUNCHERS}


def units_left():
    if not shutil.which("systemctl"):
        return ""
    out = subprocess.run(["systemctl", "--user", "list-units", "--all", "--no-legend", "aos-daemon-*"],
                         capture_output=True, text=True).stdout
    ours = our_scope_names()
    return "\n".join(l for l in out.splitlines() if l.split()[:1] and l.split()[0].lstrip("●* ") in ours).strip()


def t_pdeath():
    d = Daemon("pdeath", None, "--on-parent-death", "stay")
    if not check("pdeath: daemon up with --on-parent-death stay", d.pid and started(d, "main"), d.err()):
        return
    s = d.status()
    check("pdeath: status on_parent_death: stay", s.get("on_parent_death") == "stay", s)
    cg = s.get("cgroup", "off")
    d.ctl("start " + config(d.dir, "s1", ["sleep"]))
    started(d, "s1")
    pids = [d.hostpid("main"), d.hostpid("s1")]
    os.kill(d.p.pid, signal.SIGKILL)
    d.p.wait(5)
    time.sleep(1.0)
    check("pdeath: kill -9 of the launcher: daemon keeps running", not gone(d.pid))
    check("pdeath: ... its directory is still readable through /proc/<daemon pid>/cwd", d.status().get("pid_ns") == "1")
    check("pdeath: ... its procs keep running", not any(gone(p) for p in pids), pids)
    r = d.ctl("start " + config(d.dir, "s2", ["sleep"]))
    check("pdeath: ... ctl still works", r == (0, "done", "-") and started(d, "s2"), r)
    pids.append(d.hostpid("s2"))
    if not cg.startswith("off"):
        check("pdeath: ... its cgroup scope is still there", os.path.isdir(cg), cg)
    os.kill(d.pid, signal.SIGTERM)
    check("pdeath: SIGTERM to the daemon itself ends it and all procs",
          wait_for(lambda: gone(d.pid) and all(gone(p) for p in pids), 5), pids)
    if not cg.startswith("off"):
        check("pdeath: ... systemd removes the scope once it is empty (the launcher's cleanup did not run)",
              wait_for(lambda: not os.path.exists(cg), 5), cg)
        check("pdeath: ... and the unit is gone", wait_for(lambda: units_left() == "", 5), units_left())


# ---------------------------------------------------------------- forgetk（forget -k，使用者 11-26 定）

def ns_to_host(ns_pid, word):
    """天空裡的 PID（daemon 那一層）→ 外面的 PID：找 cmdline 有 word、NSpid 最後一格是 ns_pid 的。"""
    for p in os.listdir("/proc"):
        if not p.isdigit():
            continue
        try:
            if word not in read("/proc/%s/cmdline" % p).split("\0"):
                continue
            nspid = re.search(r"NSpid:\s+(.*)", read("/proc/%s/status" % p)).group(1).split()
        except OSError:
            continue
        if len(nspid) == 2 and nspid[1] == str(ns_pid):
            return int(p)
    return None


def t_forgetk():
    d = Daemon("forgetk")
    if not check("forgetk: daemon up", d.pid and started(d, "main"), d.err()):
        return
    cg = d.status().get("cgroup", "off")
    if cg.startswith("off"):
        check("forgetk: (skip) %s" % cg, True)
        d.stop()
        return
    d.ctl("start " + config(d.dir, "orph", ["orphan", "/out", "orph"]))
    wait_for(lambda: d.fact("orph", "state") == "dead\n" and os.path.exists(os.path.join(d.dir, "orph.orphan")), 5)
    link = d.root + "/procs/orph/cgroup"
    host_cg = os.path.join(cg, os.readlink(link).split("/")[-1])
    left = [int(x) for x in read(link + "/self/cgroup.procs").split()]
    check("forgetk: dead proc left a child in its cgroup", d.fact("orph", "state") == "dead\n" and left and
          not any(gone(p) for p in left), left)
    r = d.ctl("forget orph")
    check("forgetk: plain forget still refuses (EIO, failed CgroupNotEmpty, hints at forget -k)",
          r[0] == errno.EIO and r[1] == "failed" and (r[2] or "").startswith("CgroupNotEmpty") and "forget -k" in r[2] and
          os.path.isdir(d.root + "/procs/orph") and not any(gone(p) for p in left), r)
    r = d.ctl("forget -k orph")
    check("forgetk: forget -k -> done", r == (0, "done", "-"), r)
    check("forgetk: ... procs/orph is gone when the write returns", not os.path.lexists(d.root + "/procs/orph"))
    check("forgetk: ... the leftover child is gone", wait_for(lambda: all(gone(p) for p in left), 3), left)
    check("forgetk: ... its cgroup dir is removed", not os.path.exists(host_cg), host_cg)
    check("forgetk: ... the daemon logged cgroup.kill", "wrote cgroup.kill" in d.err())
    r = d.ctl("forget -k main")
    check("forgetk: forget -k of a live proc -> EINVAL ProcAlive", r[0] == errno.EINVAL and (r[2] or "").startswith("ProcAlive"), r)
    r = d.ctl("forget -k nobody")
    check("forgetk: forget -k of an unknown name -> EINVAL ProcUnknown", r[0] == errno.EINVAL and
          (r[2] or "").startswith("ProcUnknown"), r)
    r1, r2 = d.ctl("forget -k"), d.ctl("forget -x main")
    check("forgetk: bad usage -> EINVAL ArgumentsBad", r1[0] == errno.EINVAL and r2[0] == errno.EINVAL and
          (r1[2] or "").startswith("ArgumentsBad") and (r2[2] or "").startswith("ArgumentsBad"), (r1, r2))
    d.ctl("start " + config(d.dir, "e0", ["exit", "0"]))
    wait_for(lambda: d.fact("e0", "state") == "dead\n", 5)
    r = d.ctl("forget -k e0")
    check("forgetk: forget -k of a dead proc with an empty cgroup -> done", r == (0, "done", "-") and
          not os.path.lexists(d.root + "/procs/e0"), r)
    d.ctl("start " + config(d.dir, "orph2", ["orphan", "/out", "orph2"]))
    wait_for(lambda: d.fact("orph2", "state") == "dead\n" and os.path.exists(os.path.join(d.dir, "orph2.orphan")), 5)
    left = [int(x) for x in read(d.root + "/procs/orph2/cgroup/self/cgroup.procs").split()]
    a = d.ask("ctl forget -k orph2")
    check("forgetk: init's forget -k through /aos/ctl works", a == "ok" and left and
          not os.path.lexists(d.root + "/procs/orph2") and wait_for(lambda: all(gone(p) for p in left), 3), (a, left))
    d.stop()

    d = Daemon("forgetk-off", None, "--cgroup", "off")
    if not check("forgetk: --cgroup off: daemon up", d.pid and started(d, "main"), d.err()):
        return
    d.ctl("start " + config(d.dir, "orph", ["orphan", "/out", "orph"]))
    wait_for(lambda: d.fact("orph", "state") == "dead\n" and os.path.exists(os.path.join(d.dir, "orph.orphan")), 5)
    child = ns_to_host(read(os.path.join(d.dir, "orph.orphan")).strip(), "orphan")
    r = d.ctl("forget -k orph")
    check("forgetk: --cgroup off: forget -k is plain forget (done, procs/orph gone)",
          r == (0, "done", "-") and not os.path.lexists(d.root + "/procs/orph"), r)
    check("forgetk: --cgroup off: ... its leftover child is untouched (nothing to clear without a cgroup)",
          child is not None and not gone(child), child)
    d.stop()
    check("forgetk: --cgroup off: ... and goes with the daemon", child is not None and wait_for(lambda: gone(child), 3), child)


# ---------------------------------------------------------------- rename（主 kernel 改名 init，使用者 11-26 定）

def t_rename():
    d = Daemon("rename")
    if not check("rename: daemon up with --init", d.pid and started(d, "main"), d.err()):
        return
    s = d.status()
    want = {"init": "main", "init_state": "alive", "on_init_exit": "restart", "on_restart_limit": "exit", "exit_code": "init",
            "init_restarts": "0", "init_deaths_in_window": "0", "init_last_exit": "-", "init_access": "mount /aos"}
    check("rename: status has the init lines with today's defaults", {k: s.get(k) for k in want} == want, s)
    check("rename: no status line is named after the kernel any more", not any("kernel" in k for k in s), list(s))
    check("rename: the daemon's log says init",
          wait_for(lambda: re.search(r"started main \(pid \d+, host pid \d+, init\)", d.err()), 3), d.err()[-300:])
    d.stop()
    dd = os.path.join(TMP, "rename-bad")
    os.makedirs(dd, exist_ok=True)
    main = config(dd, "main", ["init", "/out"])
    for i, (what, obj, word) in enumerate([
        ('old key "kernel"', {"kernel": "main.json"}, 'unknown key "kernel"'),
        ('old key "on_kernel_exit"', {"init": "main.json", "on_kernel_exit": "exit"}, 'unknown key "on_kernel_exit"'),
        ("on_restart_limit bad value", {"init": "main.json", "on_restart_limit": "maybe"}, "on_restart_limit"),
        ("exit_code bad value", {"init": "main.json", "exit_code": 3}, "exit_code"),
    ]):
        p = write_json(os.path.join(dd, "bad%d.json" % i), obj)
        r = subprocess.run([BIN, p], capture_output=True, text=True, timeout=20, cwd="/")
        check("rename: %s -> exit 2 with a message" % what, r.returncode == 2 and word in r.stderr, (r.returncode, r.stderr[-300:]))
    for what, argv, word in [
        ("old flag --kernel", ["--kernel", main], "unknown argument --kernel"),
        ("old flag --on-kernel-exit", ["--init", main, "--on-kernel-exit", "exit"], "unknown argument --on-kernel-exit"),
        ("--on-init-exit bad value", ["--init", main, "--on-init-exit", "maybe"], "--on-init-exit"),
        ("--on-restart-limit bad value", ["--init", main, "--on-restart-limit", "maybe"], "--on-restart-limit"),
        ("--exit-code bad value", ["--init", main, "--exit-code", "maybe"], "--exit-code"),
        ("flags only without --init", ["--exit-grace", "1"], '--init CONFIG is required'),
    ]:
        r = subprocess.run([BIN, *argv], capture_output=True, text=True, timeout=20, cwd="/")
        check("rename: %s -> exit 2 with a message" % what, r.returncode == 2 and word in r.stderr, (r.returncode, r.stderr[-300:]))
    r = subprocess.run([BIN, "--exit-grace", "1"], capture_output=True, text=True, timeout=20, cwd="/")
    check("rename: ... and that message points at a daemon config without \"init\"", 'without "init"' in r.stderr, r.stderr)
    r = subprocess.run([BIN, "--help"], capture_output=True, text=True, timeout=20)
    check("rename: --help speaks of init, not the main kernel", r.returncode == 0 and "--init CONFIG" in r.stdout and
          "main kernel" not in r.stdout and "--kernel" not in r.stdout, r.stdout[:200])


# ---------------------------------------------------------------- noinit（daemon 設定檔不寫 init，使用者 11-26 定）

def t_noinit():
    dd = os.path.join(TMP, "noinit")
    dj = write_json(os.path.join(dd, "daemon.json"), {"exit_grace": 5})
    d = Daemon("noinit", args=[dj])
    if not check("noinit: daemon config without \"init\": daemon up", d.pid, d.err()):
        return
    s = d.status()
    check("noinit: status init -, init_state none, init_access -", s.get("init") == "-" and
          s.get("init_state", "").startswith("none") and s.get("init_access") == "-", s)
    check("noinit: procs/ is empty", os.listdir(d.root + "/procs") == [] and s.get("procs") == "0", os.listdir(d.root + "/procs"))
    check("noinit: the daemon logs that it has no init", "no init" in d.err(), d.err()[-300:])
    r = d.ctl("start " + config(d.dir, "np", ["probe", "/out", "np", "env:AOS_ROOT", "env:AOS_NAME", "/aos", "/proc/1/cwd/status"]))
    check("noinit: start from outside (/proc/<PID>/cwd/ctl) works", r == (0, "done", "-") and started(d, "np"), r)
    res = wait_for(lambda: os.path.exists(os.path.join(d.dir, "np.txt")) and read(os.path.join(d.dir, "np.txt")), 5) or ""
    got = {l.split(" ")[0]: " ".join(l.split(" ")[1:]) for l in res.strip().splitlines()}
    check("noinit: the proc gets no AOS_ROOT (AOS_NAME yes), no /aos, no /proc/1/cwd",
          got.get("env:AOS_ROOT") == "err unset" and got.get("env:AOS_NAME") == "ok np" and got.get("/aos") == "err ENOENT" and
          got.get("/proc/1/cwd/status") == "err EACCES", got)
    r1 = d.ctl("kill np KILL")
    wait_for(lambda: d.fact("np", "state") == "dead\n", 5)
    r2 = d.ctl("forget np")
    check("noinit: kill and forget from outside", r1 == (0, "done", "-") and r2 == (0, "done", "-") and
          not os.path.lexists(d.root + "/procs/np"), (r1, r2))
    d.ctl("start " + config(d.dir, "s1", ["sleep"]))
    started(d, "s1")
    hp = d.hostpid("s1")
    rc, el = stop_timed(d)
    check("noinit: SIGTERM with exit_grace 5: nobody to wait for, exits 0 at once (%.2f s)" % el, rc == 0 and el < 2, (rc, el))
    check("noinit: ... the procs are gone", wait_for(lambda: gone(hp), 3))
    check("noinit: ... and the log says why", "no init" in d.err().splitlines()[-1], d.err()[-200:])
    d = Daemon("noinit-flag", args=[dj, "--init", os.path.join(TMP, "noinit-flag", "main.json")])
    check("noinit: --init with that daemon config gives an init", d.pid and started(d, "main") and d.status().get("init") == "main",
          d.err()[-300:])
    d.stop()


# ---------------------------------------------------------------- rlstay（on_restart_limit stay，使用者 11-26 定）

def t_rlstay():
    d = Daemon("rlstay", ["sleep"], "--restart-limit", "1", "--on-restart-limit", "stay")
    if not check("rlstay: daemon up with --on-restart-limit stay", d.pid and started(d, "main"), d.err()):
        return
    check("rlstay: status on_restart_limit: stay", d.status().get("on_restart_limit") == "stay", d.status())
    d.ctl("start " + config(d.dir, "w", ["sleep"]))
    started(d, "w")
    wp = d.hostpid("w")
    d.ctl("kill main KILL")
    check("rlstay: first death: init restarted", wait_for(lambda: d.status().get("init_restarts") == "1" and started(d, "main", 0.1), 5),
          d.status())
    d.ctl("kill main KILL")
    st = wait_for(lambda: d.status().get("init_state", "").startswith("gone") and d.status(), 5) or d.status()
    time.sleep(0.3)
    check("rlstay: past the limit the daemon stays up", d.p.poll() is None and d.status().get("pid_ns") == "1")
    check("rlstay: status says init is gone because the limit was hit", st.get("init") == "main" and
          "restart limit reached" in st.get("init_state", "") and "stay" in st.get("init_state", "") and
          st.get("init_restarts") == "1", st)
    check("rlstay: the dead init stays listed (dead, signal 9)", d.fact("main", "state") == "dead\n" and
          d.fact("main", "exit") == "signal 9 SIGKILL\n", d.fact("main", "exit"))
    check("rlstay: it was not restarted again", d.err().count("started main") == 2 and "not restarting" in d.err(), d.err()[-300:])
    check("rlstay: the other proc keeps running", not gone(wp) and d.fact("w", "state") == "alive\n")
    r = d.ctl("start " + config(d.dir, "s2", ["sleep"]))
    check("rlstay: outside ctl still works (start)", r == (0, "done", "-") and started(d, "s2"), r)
    r = d.ctl("forget main")
    check("rlstay: the dead init can be forgotten", r == (0, "done", "-") and not os.path.lexists(d.root + "/procs/main"), r)
    rc, el = stop_timed(d)
    check("rlstay: SIGTERM: exits 0 at once, procs gone", rc == 0 and el < 2 and wait_for(lambda: gone(wp), 3), (rc, el))


# ---------------------------------------------------------------- dpath（init 的 daemon_path，使用者 11-26 定）

def t_dpath():
    dd = os.path.join(TMP, "dpath")
    d = Daemon("dpath", None, init_extra={"daemon_path": "/run/aos", "ns": base_ns(dd) + [ent("tmpfs", "/aos")]})
    if not check("dpath: daemon up with daemon_path /run/aos", d.pid and started(d, "main"), d.err()):
        return
    s = d.status()
    cg_on = not s.get("cgroup", "off").startswith("off")
    check("dpath: status init_access: mount /run/aos", s.get("init_access") == "mount /run/aos", s)
    kt = init_file(d)
    check("dpath: AOS_ROOT=/run/aos and init reads $AOS_ROOT/status", kt.startswith("ok pid_ns: 1") and "\nroot /run/aos\n" in kt, kt)
    table = [l.split() for l in d.fact("main", "ns").splitlines()]
    check("dpath: ns rows at the configured places ('aos - /run/aos rw'%s)" % (", cgroup at /run/cgroup" if cg_on else ""),
          ["aos", "-", "/run/aos", "rw"] in table and (not cg_on or ["cgroup", s["cgroup"], "/run/cgroup", "rw"] in table) and
          d.fact("main", "ns_check") == "ok\n", table)
    nj = json.loads(d.fact("main", "ns.json"))
    check("dpath: ns.json too", {"type": "aos", "dst": "/run/aos", "rw": True} in map(nsrow, nj), nj)
    locks = d.fact("main", "locks")
    check("dpath: locks name the configured places", "daemon directory: /run/aos" in locks and
          (not cg_on or "cgroup directory at /run/cgroup" in locks), locks)
    check("dpath: /aos is now just its own tmpfs (empty)", d.ask("/aos") == "ok", d.ask("/aos"))
    cw = config(d.dir, "w", ["sleep"], locks={"cgroup": {"pids.max": "20"}} if cg_on else {})
    a = d.ask("ctl start " + cw)
    check("dpath: init starts a proc through /run/aos/ctl", a == "ok" and d.fact("w", "state") == "alive\n", a)
    if cg_on:
        a = d.ask("/run/aos/procs/w/cgroup/pids.max")
        check("dpath: procs/w/cgroup (../../../cgroup/…) resolves to /run/cgroup inside init", a == "ok 20|", a)
        check("dpath: ... /run/cgroup holds the proc's cgroup dir",
              (d.ask("/run/cgroup") or "").split()[1:].count(os.readlink(d.root + "/procs/w/cgroup").split("/")[-1]) == 1)
    a = d.ask("ctl umount main /run/aos")
    check("dpath: ctl umount of /run/aos is refused (EINVAL PathReserved)", a == "err EINVAL" and
          d.status().get("aos_ctl_error", "").startswith("PathReserved /run/aos"), (a, d.status().get("aos_ctl_error")))
    if cg_on:
        a = d.ask("ctl mount main /usr /run/cgroup/x")
        check("dpath: ctl mount under /run/cgroup is refused (EINVAL PathReserved)", a == "err EINVAL" and
              d.status().get("aos_ctl_error", "").startswith("PathReserved /run/cgroup"), (a, d.status().get("aos_ctl_error")))
    for cmd in ("umount main /run", "mount main /usr /run"):
        a = d.ask("ctl " + cmd)
        check("dpath: ctl %s (above /run/aos) is refused (EINVAL PathReserved /run … above)" % cmd.split()[0], a == "err EINVAL" and
              d.status().get("aos_ctl_error", "").startswith("PathReserved /run in init's ns is above /run/aos"),
              (a, d.status().get("aos_ctl_error")))
    a = d.ask("ctl mount main /usr /aos")
    check("dpath: /aos is not reserved any more: ctl mount over it works", a == "ok" and
          ["bind", "/usr", "/aos", "ro"] in [l.split() for l in d.fact("main", "ns").splitlines()], a)
    r = d.ctl("start " + config(d.dir, "dp", ["sleep"], daemon_path="/run/aos"))
    check("dpath: daemon_path in a non-init config -> EIO, failed ConfigBad", r[0] == errno.EIO and r[1] == "failed" and
          "daemon_path" in (r[2] or ""), r)
    d.stop()
    d = Daemon("dpath-clash", init_extra={"daemon_path": "/run/aos", "ns": base_ns(os.path.join(TMP, "dpath-clash")) +
                                                                          [ent("tmpfs", "/run/aos")]})
    rc = d.p.wait(10)
    check("dpath: init ns using its daemon_path -> exit 2 and says why", rc == 2 and "/run/aos" in d.err() and
          "daemon_path" in d.err(), (rc, d.err()[-300:]))
    for i, (what, extra) in enumerate([("relative", {"daemon_path": "run/aos"}), ("/", {"daemon_path": "/"}),
                                       ("trailing /", {"daemon_path": "/run/aos/"}), ("..", {"daemon_path": "/run/../aos"}),
                                       ("/cgroup (where the cgroup dir goes)", {"daemon_path": "/cgroup"}),
                                       ("/x/cgroup", {"daemon_path": "/x/cgroup"}), ("a number", {"daemon_path": 5}),
                                       ("with daemon_access ptrace (removed)", {"daemon_path": "/run/aos", "daemon_access": "ptrace"})]):
        d = Daemon("dpath-bad%d" % i, init_extra=extra)
        rc = d.p.wait(10)
        check("dpath: daemon_path %s -> exit 2 with a message" % what, rc == 2 and "daemon_path" in d.err(), (rc, d.err()[-300:]))


# ---------------------------------------------------------------- ilandlock（init 的 locks.landlock，使用者 11-26 定）

def t_ilandlock():
    d = Daemon("ilandlock", None, init_extra={"locks": {"landlock": True}})
    if not check("ilandlock: daemon up with init locks.landlock true", d.pid and started(d, "main"), d.err()):
        return
    if int(d.status().get("landlock_abi", "0")) < 1:
        check("ilandlock: (skip) this Linux has no Landlock", True)
        d.stop()
        return
    s = d.status()
    cg_on = not s.get("cgroup", "off").startswith("off")
    locks = d.fact("main", "locks")
    check("ilandlock: init's locks say it has its own Landlock domain", locks.startswith("landlock: own domain") and
          "init asked for it" in locks, locks)
    check("ilandlock: ... and still no capabilities", not any(caps_of(d.hostpid("main")).values()))
    kt = init_file(d)
    check("ilandlock: init reads $AOS_ROOT/status", kt.startswith("ok pid_ns: 1") and "\nroot /aos\n" in kt, kt)
    cw = config(d.dir, "w", ["sleep"], locks={"cgroup": {"pids.max": "20"}} if cg_on else {})
    a = d.ask("ctl start " + cw)
    check("ilandlock: init starts a proc through /aos/ctl", a == "ok" and d.fact("w", "state") == "alive\n", a)
    check("ilandlock: init reads /aos/procs/w/state", d.ask("/aos/procs/w/state") == "ok alive|")
    if cg_on:
        check("ilandlock: init reads the proc's cgroup folder", d.ask("/aos/procs/w/cgroup/pids.max") == "ok 20|")
        a = d.ask("put:/aos/procs/w/cgroup/cgroup.freeze=1")
        check("ilandlock: init writes the proc's cgroup.freeze (frozen)", a == "ok" and
              wait_for(lambda: "frozen 1" in read(d.root + "/procs/w/cgroup/cgroup.events"), 3), a)
        d.ask("put:/aos/procs/w/cgroup/cgroup.freeze=0")
    w_ns = re.search(r"ns: (\d+)", d.fact("w", "pid")).group(1)
    a = d.ask("/proc/%s/root" % w_ns)
    check("ilandlock: measured: in its own domain init cannot read a proc's /proc/<pid>/root (%s)" % a,
          (a or "").startswith("err EACCES"), a)
    a1 = d.ask("ctl kill w KILL")
    wait_for(lambda: d.fact("w", "state") == "dead\n", 5)
    a2 = d.ask("ctl forget w")
    check("ilandlock: init kills and forgets", a1 == "ok" and a2 == "ok" and not os.path.lexists(d.root + "/procs/w"), (a1, a2))
    d.stop()


# ---------------------------------------------------------------- exitcode（exit_code init|own，使用者 11-26 定）

def t_exitcode():
    d = Daemon("exitcode", ["exit", "4"], "--on-init-exit", "exit", "--exit-code", "own")
    rc = d.p.wait(10) if d.pid else None
    check("exitcode: own: init exits 4 -> daemon exits 3", rc == 3, (rc, d.err()[-300:]))
    check("exitcode: ... and says so", "exit_code own" in d.err(), d.err()[-300:])
    d = Daemon("exitcode-sig", ["sleep"], "--on-init-exit", "exit", "--exit-code", "own")
    started(d, "main")
    os.kill(d.hostpid("main"), signal.SIGKILL)   # 不經 ctl：daemon 馬上結束，ctl 之後讀 status 會斷
    rc = d.p.wait(10) if d.pid else None
    check("exitcode: own: init killed by SIGKILL -> daemon exits 3 (not 137)", rc == 3, rc)
    d = Daemon("exitcode-init", ["exit", "4"], "--on-init-exit", "exit", "--exit-code", "init")
    rc = d.p.wait(10) if d.pid else None
    check("exitcode: init (default): daemon exits with init's code 4", rc == 4, rc)
    d = Daemon("exitcode-term", None, "--exit-code", "own")
    started(d, "main")
    check("exitcode: own: status exit_code own; SIGTERM still exits 0", d.status().get("exit_code") == "own" and d.stop() == 0)
    d = Daemon("exitcode-limit", ["exit", "3"], "--restart-limit", "0", "--exit-code", "own")
    rc = d.p.wait(10) if d.pid else None
    check("exitcode: own: restart limit still exits 1", rc == 1, rc)


# ---------------------------------------------------------------- net（net none|host，使用者 11-26 定）

def t_net():
    import socket
    lis = socket.socket()
    lis.bind(("127.0.0.1", 0))
    lis.listen(16)
    port = lis.getsockname()[1]
    try:
        d = Daemon("net")
        if not check("net: daemon up", d.pid and started(d, "main"), d.err()):
            return
        mynet = os.readlink("/proc/self/ns/net")
        check("net: init defaults to net none", "net: none (own netns, loopback only)" in d.fact("main", "locks") and
              os.readlink("/proc/%d/ns/net" % d.hostpid("main")) != mynet, d.fact("main", "locks"))

        def result(name):
            return wait_for(lambda: os.path.exists(os.path.join(d.dir, name + ".txt")) and read(os.path.join(d.dir, name + ".txt")), 8) or ""

        r = d.ctl("start " + config(d.dir, "nn", ["net", "/out", "nn", str(port)]))
        got = dict(l.split(" ", 1) for l in result("nn").strip().splitlines())
        check("net: default proc started", r == (0, "done", "-"), r)
        check("net: none: cannot reach a port listening on the outside's 127.0.0.1 (%s)" % got.get("host"),
              got.get("host", "").startswith("err"), got)
        check("net: none: its own 127.0.0.1 works (bind, connect, send)", got.get("loop") == "ok", got)
        check("net: none: /proc/net/dev lists only lo", got.get("ifaces") == "lo", got)
        check("net: none: locks say so", "net: none (own netns, loopback only)" in d.fact("nn", "locks"), d.fact("nn", "locks"))
        check("net: none: its own network namespace", os.readlink("/proc/%d/ns/net" % d.hostpid("nn")) != mynet)
        r = d.ctl("start " + config(d.dir, "nh", ["net", "/out", "nh", str(port)], net="host"))
        got = dict(l.split(" ", 1) for l in result("nh").strip().splitlines())
        hostifs = ",".join(sorted(l.split(":")[0].strip() for l in read("/proc/net/dev").splitlines()[2:]))
        check("net: host: started", r == (0, "done", "-"), r)
        check("net: host: reaches the port on the outside's 127.0.0.1", got.get("host") == "ok", got)
        check("net: host: its own 127.0.0.1 works too", got.get("loop") == "ok", got)
        check("net: host: sees the outside's interfaces", got.get("ifaces") == hostifs, (got, hostifs))
        check("net: host: locks say so", "net: host" in d.fact("nh", "locks"), d.fact("nh", "locks"))
        check("net: host: same network namespace as the daemon", os.readlink("/proc/%d/ns/net" % d.hostpid("nh")) == mynet)
        for i, v in enumerate(["maybe", 5]):
            r = d.ctl("start " + config(d.dir, "nb%d" % i, ["sleep"], net=v))
            check("net: net %r -> EIO, failed ConfigBad" % (v,), r[0] == errno.EIO and r[1] == "failed" and
                  "ConfigBad" in (r[2] or "") and "net" in (r[2] or ""), r)
        d.stop()
        d = Daemon("net-init", None, init_extra={"net": "host"})
        check("net: init with net host shares the daemon's network namespace", d.pid and started(d, "main") and
              "net: host" in d.fact("main", "locks") and os.readlink("/proc/%d/ns/net" % d.hostpid("main")) == mynet, d.err()[-300:])
        d.stop()
    finally:
        lis.close()


# ---------------------------------------------------------------- seccomp

SC_DENIED = ["ptrace", "bpf", "init_module", "finit_module", "kcmp", "personality_aslr", "keyctl", "userfaultfd",
             "io_uring_setup", "name_to_handle_at", "syslog", "process_vm_readv", "reboot", "swapon", "acct", "clock_settime",
             # 11-27 加（idea from srt test/sandbox/pid-namespace-isolation.test.ts 的 io_uring_enter、process_vm_writev 對 PID 1、
             # ptrace(PTRACE_ATTACH) 對 PID 1）
             "io_uring_enter", "io_uring_register", "process_vm_writev1", "ptrace_attach1"]
SC_OFF_OK = ["kcmp", "personality_aslr", "process_vm_readv"]   # 核心本來就放（不用權限），只有內建的擋單擋
SC_ALLOWED = ["getpid", "getppid", "personality_query"]


def seccomp_filters(pid="self"):
    st = read("/proc/%s/status" % pid)
    return re.search(r"Seccomp:\s+(\d+)", st).group(1), int(re.search(r"Seccomp_filters:\s+(\d+)", st).group(1))


def results(d, name, timeout=8):
    p = os.path.join(d.dir, name + ".txt")
    t = wait_for(lambda: os.path.exists(p) and read(p), timeout) or ""
    return dict(l.split(" ", 1) for l in t.strip().splitlines() if " " in l)


def x86_64_names():
    """系統呼叫名字（從 asm/unistd_64.h 讀；編 daemon 本來就要 linux 的標頭）。"""
    for h in ("/usr/include/x86_64-linux-gnu/asm/unistd_64.h", "/usr/include/asm/unistd_64.h"):
        if os.path.exists(h):
            return re.findall(r"#define __NR_(\w+) \d+", read(h))
    return []


def t_seccomp():
    mine = seccomp_filters()[1]   # 起測試的這一層本身可能已經有過濾器（例：沙盒），daemon 與底下都會繼承
    d = Daemon("seccomp", ["isys", "/out"] + SC_DENIED + SC_ALLOWED)
    if not check("seccomp: daemon up (init runs with the built-in list)", d.pid and started(d, "main"), d.err()):
        return
    got = results(d, "isys")
    check("seccomp: init: the built-in list denies %s with EPERM" % ", ".join(SC_DENIED),
          all(got.get(c) == "err EPERM" for c in SC_DENIED), got)
    check("seccomp: init: getpid, getppid, personality(0xffffffff) still work", all(got.get(c) == "ok" for c in SC_ALLOWED), got)
    lk = d.fact("main", "locks")
    check("seccomp: init: locks say seccomp: builtin (44 syscalls denied ...)",
          "\nseccomp: builtin (44 syscalls denied with EPERM, personality limited to safe values, AF_VSOCK sockets denied; "
          "other arch and x32 calls kill the process)\n" in lk, lk)
    hp = d.hostpid("main")
    check("seccomp: init: /proc status shows mode 2 and one more filter than the outside", seccomp_filters(hp) == ("2", mine + 1),
          (seccomp_filters(hp), mine))
    check("seccomp: init still does its job with the built-in list (reads $AOS_ROOT/status)", init_file(d).startswith("ok pid_ns: 1"))
    r = d.ask("ctl start " + config(d.dir, "via", ["sleep"]))
    check("seccomp: ... and starts a proc through its ctl", r == "ok" and started(d, "via"), r)
    check("seccomp: the daemon itself has no filter of its own (only what it inherited)", seccomp_filters(d.pid)[1] == mine,
          seccomp_filters(d.pid))

    # 一般 proc：預設（不寫）
    r = d.ctl("start " + config(d.dir, "sb", ["sys", "/out", "sb"] + SC_DENIED + SC_ALLOWED))
    got = results(d, "sb")
    check("seccomp: default proc started", r == (0, "done", "-"), r)
    check("seccomp: default proc: the built-in list denies them all with EPERM", all(got.get(c) == "err EPERM" for c in SC_DENIED), got)
    check("seccomp: default proc: getpid, getppid, personality query work", all(got.get(c) == "ok" for c in SC_ALLOWED), got)
    check("seccomp: default proc: locks line", "\nseccomp: builtin (44 syscalls denied" in d.fact("sb", "locks"), d.fact("sb", "locks"))
    check("seccomp: default proc: one filter more than the outside", seccomp_filters(d.hostpid("sb")) == ("2", mine + 1))
    r = d.ctl("start " + config(d.dir, "sbx", ["sys", "/out", "sbx", "kcmp"], locks={"seccomp": "builtin"}))
    check("seccomp: \"seccomp\": \"builtin\" is the same as not writing it", r == (0, "done", "-") and
          results(d, "sbx").get("kcmp") == "err EPERM" and "\nseccomp: builtin (44" in d.fact("sbx", "locks"), r)

    # off
    r = d.ctl("start " + config(d.dir, "so", ["sys", "/out", "so"] + SC_OFF_OK + SC_ALLOWED, locks={"seccomp": "off"}))
    got = results(d, "so")
    check("seccomp: off: started", r == (0, "done", "-"), r)
    check("seccomp: off: kcmp, personality(ADDR_NO_RANDOMIZE), process_vm_readv on itself work (the kernel allows them)",
          all(got.get(c) == "ok" for c in SC_OFF_OK + SC_ALLOWED), got)
    check("seccomp: off: locks say seccomp: off", "\nseccomp: off\n" in d.fact("so", "locks"), d.fact("so", "locks"))
    check("seccomp: off: no filter added", seccomp_filters(d.hostpid("so"))[1] == mine, seccomp_filters(d.hostpid("so")))

    # AF_VSOCK（11-27 照 Codex、srt 加）：vsock 不分 network namespace，net none 也連得到 hypervisor／WSL 的 Windows 那邊。
    # idea from srt test/sandbox/seccomp-vsock-block.test.ts（每種 type、domain 暫存器上半有東西、別的 family 不受影響、net 不限也擋）
    # 與 codex-rs/linux-sandbox/src/seccomp_tests.rs::x32_preserves_allowed_calls_and_socket_conditions
    vs = ["vsock_stream", "vsock_dgram", "vsock_seqpacket", "vsock_hi", "vsockpair"]
    other = ["unix_socket", "inet_socket", "inet6_socket", "netlink_socket"]
    for n, extra in (("vn", {}), ("vh", {"net": "host"})):
        r = d.ctl("start " + config(d.dir, n, ["sys", "/out", n] + vs + other, **extra))
        got = results(d, n)
        check("seccomp: AF_VSOCK socket()/socketpair() of every type is EPERM, also with the domain register's upper half set (net %s)"
              % (extra.get("net") or "none"), r == (0, "done", "-") and all(got.get(c) == "err EPERM" for c in vs), (r, got))
        check("seccomp: ... while AF_UNIX, AF_INET, AF_INET6, AF_NETLINK sockets still open (net %s)" % (extra.get("net") or "none"),
              all(got.get(c) == "ok" for c in other), got)
    r = d.ctl("start " + config(d.dir, "vo", ["sys", "/out", "vo"] + vs, locks={"seccomp": "off"}))
    got = results(d, "vo")
    check("seccomp: off: AF_VSOCK socket() is not EPERM (%s; only the built-in list refuses it)" % got.get("vsock_stream"),
          r == (0, "done", "-") and got.get("vsock_stream") not in (None, "err EPERM"), got)

    # 別的架構與 x32：整個行程被 SIGSYS 殺掉
    for kind in ("x32", "i386"):
        n = "a" + kind
        r = d.ctl("start " + config(d.dir, n, ["arch", "/out", n, kind]))
        dead = wait_for(lambda: d.fact(n, "state") == "dead\n", 5)
        check("seccomp: a %s syscall kills the process with SIGSYS" % kind, r == (0, "done", "-") and dead and
              d.fact(n, "exit") == "signal 31 SIGSYS\n" and os.path.exists(os.path.join(d.dir, n + ".before")) and
              not os.path.exists(os.path.join(d.dir, n + ".txt")), (r, d.fact(n, "exit")))
        n = "o" + kind
        r = d.ctl("start " + config(d.dir, n, ["arch", "/out", n, kind], locks={"seccomp": "off"}))
        got = wait_for(lambda: os.path.exists(os.path.join(d.dir, n + ".txt")) and read(os.path.join(d.dir, n + ".txt")), 5)
        check("seccomp: off: the same %s syscall goes through (this kernel has it)" % kind, (got or "").startswith("survived"),
              (got, d.fact(n, "exit")))

    # 使用者的名單：default allow＋deny
    lst = write_json(os.path.join(d.dir, "deny.json"), {"default": "allow", "deny": ["getppid", "kcmp", "getppid"]})
    r = d.ctl("start " + config(d.dir, "ua", ["sys", "/out", "ua", "getppid", "kcmp", "getpid", "personality_aslr"], locks={"seccomp": lst}))
    got = results(d, "ua")
    check("seccomp: own list (default allow): started", r == (0, "done", "-"), r)
    check("seccomp: own list (default allow): getppid and kcmp EPERM, getpid and personality(ADDR_NO_RANDOMIZE) ok (no built-in list)",
          got.get("getppid") == "err EPERM" and got.get("kcmp") == "err EPERM" and got.get("getpid") == "ok" and
          got.get("personality_aslr") == "ok", got)
    check("seccomp: own list (default allow): locks line (duplicates counted once)",
          "\nseccomp: %s (default allow, 2 denied with EPERM; other arch and x32 calls kill the process)\n" % lst in d.fact("ua", "locks"),
          d.fact("ua", "locks"))
    # default deny＋allow：全部名字減掉 getppid
    names = [n for n in x86_64_names() if n != "getppid"]
    lst = write_json(os.path.join(d.dir, "allow.json"), {"default": "deny", "allow": names})
    r = d.ctl("start " + config(d.dir, "ud", ["sys", "/out", "ud", "getppid", "getpid", "kcmp"], locks={"seccomp": lst}))
    got = results(d, "ud")
    check("seccomp: own list (default deny, every name but getppid): started", len(names) > 300 and r == (0, "done", "-"), (len(names), r))
    check("seccomp: own list (default deny): getppid EPERM, getpid and kcmp ok", got.get("getppid") == "err EPERM" and
          got.get("getpid") == "ok" and got.get("kcmp") == "ok", got)
    check("seccomp: own list (default deny): locks line", "\nseccomp: %s (default deny, %d allowed, the rest EPERM;" % (lst, len(names))
          in d.fact("ud", "locks"), d.fact("ud", "locks"))
    lst = write_json(os.path.join(d.dir, "tiny.json"), {"default": "deny", "allow": ["read", "write"]})
    r = d.ctl("start " + config(d.dir, "ut", ["sleep"], locks={"seccomp": lst}))
    check("seccomp: own list (default deny) without execve: start fails EIO, exec: Operation not permitted",
          r[0] == errno.EIO and r[1] == "failed" and "exec" in (r[2] or "") and "Operation not permitted" in (r[2] or "") and
          not os.path.exists(d.root + "/procs/ut"), r)

    # 寫錯的
    bad = [("unknown syscall name", {"default": "allow", "deny": ["ptrace", "nosuchcall"]}, "unknown syscall name \"nosuchcall\""),
           ("list key does not match default", {"default": "allow", "allow": ["ptrace"]}, "unknown key \"allow\""),
           ("no default", {"deny": ["ptrace"]}, "\"default\""),
           ("default not allow/deny", {"default": "kill", "deny": []}, "\"default\""),
           ("item not a string", {"default": "allow", "deny": [101]}, "names"),
           ("top level not an object", ["ptrace"], "object"),
           ("not json", "{nope", "not json")]
    for i, (what, body, want) in enumerate(bad):
        lst = write_json(os.path.join(d.dir, "bad%d.json" % i), body if isinstance(body, str) else json.dumps(body))
        r = d.ctl("start " + config(d.dir, "ub%d" % i, ["sleep"], locks={"seccomp": lst}))
        check("seccomp: own list %s -> EIO, failed ConfigBad, no procs/ folder" % what, r[0] == errno.EIO and r[1] == "failed" and
              (r[2] or "").startswith("ConfigBad locks.seccomp list") and want in (r[2] or "") and
              not os.path.exists(d.root + "/procs/ub%d" % i), r)
    for i, v in enumerate([5, "relative.json", "/nonexistent/list.json", "/a/../b.json", True]):
        r = d.ctl("start " + config(d.dir, "uv%d" % i, ["sleep"], locks={"seccomp": v}))
        check("seccomp: \"seccomp\": %r -> EIO, failed ConfigBad" % (v,), r[0] == errno.EIO and r[1] == "failed" and
              (r[2] or "").startswith("ConfigBad") and "seccomp" in (r[2] or ""), r)
    d.stop()

    # init：寫錯的名單起不來（退出碼 2）；init 也能 off、也能用自己的名單
    lst = write_json(os.path.join(TMP, "seccomp-i", "bad.json"), {"default": "allow", "deny": ["nosuchcall"]})
    d = Daemon("seccomp-i", init_extra={"locks": {"seccomp": lst}})
    rc = d.stop() if d.pid else d.p.wait(10)
    check("seccomp: init with an unknown syscall name in its list -> daemon exits 2 and says why",
          d.pid is None and rc == 2 and "unknown syscall name \"nosuchcall\"" in d.err(), (rc, d.err()[-300:]))
    d = Daemon("seccomp-ioff", init_extra={"locks": {"seccomp": "off"}})
    check("seccomp: init with \"seccomp\": \"off\" runs with no filter", d.pid and started(d, "main") and
          "\nseccomp: off\n" in d.fact("main", "locks") and seccomp_filters(d.hostpid("main"))[1] == mine, d.err()[-300:])
    d.stop()
    lst = write_json(os.path.join(TMP, "seccomp-ilist", "deny.json"), {"default": "allow", "deny": ["kcmp"]})
    d = Daemon("seccomp-ilist", ["isys", "/out", "kcmp", "personality_aslr"], init_extra={"locks": {"seccomp": lst}})
    got = results(d, "isys") if d.pid else {}
    check("seccomp: init with its own list: kcmp EPERM, personality(ADDR_NO_RANDOMIZE) ok, still reads $AOS_ROOT",
          got.get("kcmp") == "err EPERM" and got.get("personality_aslr") == "ok" and init_file(d).startswith("ok pid_ns: 1"), got)
    d.stop()

    # 建 namespace、mount 不擋（使用者 11-26 定，為了在 proc 裡再起 daemon）：在 init（沒有 Landlock）裡試
    d = Daemon("seccomp-ns", ["insmount", "/out", "0 0 1"])
    got = results(d, "insmount") if d.pid else {}
    check("seccomp: built-in list allows unshare of user, mount, pid, net, uts, ipc, cgroup namespaces (init)",
          got.get("unshare") == "ok", got)
    check("seccomp: ... and mount, umount2, setns inside its own user namespace", got.get("mount") == "ok" and
          got.get("umount") == "ok" and got.get("setns") == "ok", got)
    check("seccomp: ... (kernel, not seccomp: uid 0 cannot map itself into a new userns without CAP_SETFCAP -> uid_map EPERM)",
          got.get("uid_map") == "err EPERM", got)
    d.stop()


# ---------------------------------------------------------------- nest

def our_bin_pids():
    """exe 是我們這份 build/bin/aos-daemon 的行程（比 dev＋inode：天空裡的行程 readlink 看到的是天空裡的路徑，例 /inner/aos-daemon）。"""
    st = os.stat(BIN)
    out = []
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                e = os.stat("/proc/%s/exe" % p)
            except OSError:
                continue
            if (e.st_dev, e.st_ino) == (st.st_dev, st.st_ino):
                out.append(int(p))
    return out


def t_nest():
    """疊 daemon：proc 裡再跑一份 build/bin/aos-daemon。照預設的鎖起不來，這裡驗量到的界線（README「疊 daemon」）。"""
    sky = [bind("/usr", "/usr"), bind("/etc", "/etc"), symlink("usr/bin", "/bin"), symlink("usr/lib", "/lib"),
           symlink("usr/lib64", "/lib64"), ent("dev", "/dev"), ent("proc", "/proc"), ent("tmpfs", "/tmp"),
           bind("/toys", "/toys"), bind("/out", "/out", True)]
    d = Daemon("nest")
    if not check("nest: outer daemon up", d.pid and started(d, "main"), d.err()):
        return
    # 裡面那份 daemon 的設定（路徑是 proc 天空裡看到的）
    write_json(os.path.join(d.dir, "inner.json"), {"init": {"name": "iinit", "argv": ["/usr/bin/python3", "/toys/toys.py", "init", "/out"],
                                                            "ns": sky}, "cgroup": "off", "subuid": "off"})
    inner_ns = base_ns(d.dir) + [bind(os.path.dirname(BIN), "/inner")]

    def inner(name, **extra):
        r = d.ctl("start " + config(d.dir, name, [], ns=inner_ns, argv=["/inner/aos-daemon", "/out/inner.json"],
                                    stderr=os.path.join(d.dir, name + ".err"), **extra))
        dead = wait_for(lambda: d.fact(name, "state") == "dead\n", 8)
        return r, dead and d.fact(name, "exit"), read(os.path.join(d.dir, name + ".err"))

    r, ex, err = inner("n0")
    check("nest: proc with default locks (uid 0) runs the inner aos-daemon: it exits 2, could not write the uid/gid maps",
          r == (0, "done", "-") and ex == "code 2\n" and "could not write the uid/gid maps" in err, (r, ex, err))
    r, ex, err = inner("n1", uid=1)
    check("nest: same as uid 1 (subuid): maps are fine, then Landlock refuses mounts: make mounts slave: Operation not permitted",
          r == (0, "done", "-") and ex == "code 2\n" and "make mounts slave: Operation not permitted" in err, (r, ex, err))
    r, ex, err = inner("n2", uid=1, locks={"seccomp": "off"})
    check("nest: ... seccomp off changes nothing (it is Landlock, not seccomp)",
          ex == "code 2\n" and "make mounts slave: Operation not permitted" in err, (r, ex, err))
    # 拆開量：開 namespace 都行；uid 0 對照不了自己；Landlock 擋 mount
    os.chmod(d.dir, 0o777)   # uid 1 的 proc（外面是 subuid）要能在 /out 寫結果
    for name, uid, line, sc in (("m0", 0, "0 0 1", None), ("m1", 1, "0 1 1", None), ("m1off", 1, "0 1 1", "off")):
        extra = {"uid": uid}
        if sc:
            extra["locks"] = {"seccomp": sc}
        d.ctl("start " + config(d.dir, name, ["nsmount", "/out", name, line], **extra))
        got = results(d, name)
        want_map = "err EPERM" if uid == 0 else "ok"
        check("nest: proc uid %d%s: unshare ok, uid_map %r %s, mount EPERM (Landlock)" % (uid, " seccomp off" if sc else "", line, want_map),
              got.get("unshare") == "ok" and got.get("uid_map") == want_map and got.get("mount") == "err EPERM", got)
    hp = [d.hostpid(n) for n in ("main", "m0", "m1")]
    check("nest: SIGTERM -> outer exits 0", d.stop() == 0)
    check("nest: ... nothing of it is left (by exe dev+inode, nested ones too)",
          wait_for(lambda: all(gone(p) for p in hp) and not our_bin_pids(), 3), our_bin_pids())

    # init（沒有 Landlock）跑裡面那份：uid 0 一樣對照不了自己
    d = Daemon("nest-init", None, "--on-init-exit", "exit", init_extra={
        "argv": ["/inner/aos-daemon", "/out/inner.json"], "ns": base_ns(os.path.join(TMP, "nest-init")) + [bind(os.path.dirname(BIN), "/inner")],
        "stderr": os.path.join(TMP, "nest-init", "init.err")})
    write_json(os.path.join(d.dir, "inner.json"), {"init": {"name": "iinit", "argv": ["/usr/bin/true"], "ns": sky}, "cgroup": "off", "subuid": "off"})
    try:
        rc = d.p.wait(10)
    except subprocess.TimeoutExpired:
        rc = d.stop()
    ierr = read(os.path.join(d.dir, "init.err")) if os.path.exists(os.path.join(d.dir, "init.err")) else ""
    check("nest: as init (no Landlock, must be uid 0): the inner daemon exits 2 (could not write the uid/gid maps), outer exits 2",
          rc == 2 and "could not write the uid/gid maps" in ierr, (rc, ierr, d.err()[-300:]))


# ---------------------------------------------------------------- cgpath

def t_cgpath():
    """--cgroup PATH：用一個已經交給自己的 cgroup 夾（這裡用 systemd-run 開一個 Delegate=yes 的 scope，把 scope 的夾給它）。"""
    dd = os.path.join(TMP, "cgpath")
    os.makedirs(dd, exist_ok=True)
    sh = os.path.join(dd, "run.sh")
    with open(sh, "w") as f:
        f.write('exec "$1" --cgroup "/sys/fs/cgroup$(sed -n "s/^0:://p" /proc/self/cgroup)" --init "$2"\n')
    if not check("cgpath: systemd-run is there", shutil.which("systemd-run")):
        return
    d = Daemon("cgpath", cmd=lambda k: ["sh", "-c", 'exec systemd-run --user --scope --quiet --collect -p Delegate=yes '
                                         '--unit=aos-daemon-$$ -- /bin/sh "$0" "$1" "$2"', sh, BIN, k])
    if not check("cgpath: daemon up with --cgroup <a delegated scope folder>", d.pid and started(d, "main"), d.err()):
        return
    scope = "aos-daemon-%d.scope" % d.p.pid
    cg = d.status().get("cgroup", "")
    check("cgpath: status cgroup is that folder", cg.startswith("/sys/fs/cgroup/") and cg.endswith("/" + scope), cg)
    check("cgpath: the daemon sits in <folder>/daemon", read("/proc/%d/cgroup" % d.pid).strip().endswith("/" + scope + "/daemon"),
          read("/proc/%d/cgroup" % d.pid))
    r = d.ctl("start " + config(d.dir, "w", ["sleep"], locks={"cgroup": {"pids.max": "33"}}))
    check("cgpath: a proc with a cgroup limit starts", r == (0, "done", "-"), r)
    check("cgpath: ... its limit is in its folder under the given one", d.fact("w", "cgroup/pids.max") == "33\n" and
          ("/%s/p-w-" % scope) in read("/proc/%d/cgroup" % d.hostpid("w")), read("/proc/%d/cgroup" % d.hostpid("w")))
    check("cgpath: SIGTERM -> exit 0", d.stop() == 0)
    check("cgpath: ... the scope folder is gone afterwards", wait_for(lambda: not os.path.exists(cg), 5), cg)
    for what, args, want in (("--cgroup /nonexistent/x", ["--cgroup", "/nonexistent/x"], "--cgroup /nonexistent/x"),
                             ("--cgroup on a folder that is not a cgroup", ["--cgroup", dd], "not a cgroup v2 folder"),
                             ("--cgroup relative/x", ["--cgroup", "relative/x"], "--cgroup is auto, off or an absolute path")):
        p = subprocess.run([BIN, "--init", os.path.join(dd, "main.json"), *args], capture_output=True, text=True, timeout=20)
        check("cgpath: %s -> exit 2 and says why" % what, p.returncode == 2 and want in p.stderr, (p.returncode, p.stderr))
    for v in ("relative/x", 5):
        dj = write_json(os.path.join(dd, "dc.json"), {"init": "main.json", "cgroup": v})
        p = subprocess.run([BIN, dj], capture_output=True, text=True, timeout=20)
        check("cgpath: daemon.json \"cgroup\": %r -> exit 2" % (v,), p.returncode == 2 and "absolute path to a delegated cgroup folder" in p.stderr,
              (p.returncode, p.stderr))
    dj = write_json(os.path.join(dd, "dc.json"), {"init": "main.json", "cgroup": "/nonexistent/y"})
    p = subprocess.run([BIN, dj], capture_output=True, text=True, timeout=20)
    check("cgpath: daemon.json \"cgroup\": \"/nonexistent/y\" -> exit 2", p.returncode == 2 and "/nonexistent/y" in p.stderr,
          (p.returncode, p.stderr))


# ---------------------------------------------------------------- sigsrc（停止訊號只收外面與 init 送的，使用者 11-26 定）

ISO = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")


def ns_pid(d, name):
    return int(re.search(r"ns: (\d+)", d.fact(name, "pid")).group(1))


def t_sigsrc():
    d = Daemon("sigsrc")
    if not check("sigsrc: daemon up", d.pid and init_up(d), d.err()):
        return
    abi = int(d.status().get("landlock_abi", "0"))
    ip = ns_pid(d, "main")
    sigs = ["sig:1:15", "sig:1:1", "sig:1:2"]
    d.ctl("start " + config(d.dir, "s", ["probe", "/out", "s"] + sigs))
    got = results(d, "s")
    sp = ns_pid(d, "s")
    want = "ok" if abi < 6 else "err EPERM"
    check("sigsrc: a sky proc sends SIGTERM, SIGHUP, SIGINT to the daemon (PID 1): %s (Landlock ABI %d)" % (got.get(sigs[0]), abi),
          all(got.get(k) == want for k in sigs), got)
    lines = ["ignored %s from pid %d (s) in the daemon's PID namespace" % (n, sp) for n in ("SIGTERM", "SIGHUP", "SIGINT")]
    if abi < 6:
        wait_for(lambda: all(l in d.err() for l in lines), 3)
    else:
        time.sleep(0.5)
    check("sigsrc: ... the daemon does not stop: still up, status reads", d.p.poll() is None and d.status().get("pid_ns") == "1")
    if abi < 6:
        check("sigsrc: ... and logs one line each (ignored SIGTERM/SIGHUP/SIGINT from pid N (s) …)", all(l in d.err() for l in lines),
              d.err()[-800:])
        # 一般訊號同號的還沒讀走時第二個會被併掉：一隻一個、等到記下來再送下一個
        for name, fake, want_line in (("f0", 0, "ignored SIGTERM from outside the daemon's PID namespace with si_code -1"),
                                      ("fi", ip, "ignored SIGTERM from pid %d (main) in the daemon's PID namespace with si_code -1" % ip)):
            d.ctl("start " + config(d.dir, name, ["probe", "/out", name, "forge:1:15:%d" % fake]))
            g = results(d, name)
            seen = wait_for(lambda: want_line in d.err(), 3)
            check("sigsrc: a forged sender (rt_sigqueueinfo, si_code SI_QUEUE, si_pid %s) is ignored" % ("0" if not fake else "= init's"),
                  g.get("forge:1:15:%d" % fake) == "ok" and seen and d.p.poll() is None, (g, d.err()[-600:]))
    r = d.ctl("start " + config(d.dir, "s2", ["sleep"]))
    check("sigsrc: ctl still works afterwards", r == (0, "done", "-") and started(d, "s2"), r)
    check("sigsrc: locks of a uid-0 proc %s 'signals: can signal init and other uid-0 procs' (ABI %d)" % ("have" if abi < 6 else "lack", abi),
          ("signals: can signal init and other uid-0 procs" in d.fact("s", "locks")) == (abi < 6), d.fact("s", "locks"))
    check("sigsrc: init's locks have no signals line", "signals:" not in d.fact("main", "locks"), d.fact("main", "locks"))
    if d.status().get("subuid", "none") != "none":
        d.ctl("start " + config(d.dir, "u1", ["sleep"], uid=1))
        check("sigsrc: a subuid proc's locks have no signals line", started(d, "u1") and "signals:" not in d.fact("u1", "locks"),
              d.fact("u1", "locks"))
    d.ask("sig:1:15")   # init 送；daemon 收尾時 init 可能來不及寫答案，不看答案
    try:
        rc = d.p.wait(10)
    except subprocess.TimeoutExpired:
        rc = None
    check("sigsrc: init sends SIGTERM to the daemon -> it stops, exit 0", rc == 0 and "exiting (got SIGTERM" in d.err(), (rc, d.err()[-400:]))
    check("sigsrc: ... that one was not ignored (only the three from s are)", d.err().count("ignored SIGTERM") == (3 if abi < 6 else 0),
          d.err()[-600:])

    d = Daemon("sigsrc-out")
    init_up(d)
    check("sigsrc: SIGTERM from outside (through the launcher) -> exit 0, nothing ignored", d.stop() == 0 and "ignored" not in d.err(),
          d.err()[-300:])
    d = Daemon("sigsrc-out2")
    init_up(d)
    os.kill(d.pid, signal.SIGHUP)
    try:
        rc = d.p.wait(10)
    except subprocess.TimeoutExpired:
        rc = None
    check("sigsrc: SIGHUP sent from outside straight to the daemon's PID -> exit 0", rc == 0 and "exiting (got SIGHUP" in d.err(),
          (rc, d.err()[-300:]))


# ---------------------------------------------------------------- ipath（普通 proc 經 init 的 /proc/<PID>/root 進不去 daemon 的目錄）

def t_ipath():
    for variant, extra, label in (("", None, "init without Landlock"),
                                  ("-landlock", {"locks": {"landlock": True}}, "init with locks.landlock true")):
        d = Daemon("ipath" + variant, None, init_extra=extra)
        if not check("ipath: (%s) daemon up" % label, d.pid and started(d, "main"), d.err()):
            continue
        if int(d.status().get("landlock_abi", "0")) < 1:
            check("ipath: (skip) this Linux has no Landlock", True)
            d.stop()
            continue
        i = ns_pid(d, "main")
        victim = config(d.dir, "victim", ["sleep"])
        reads = ["/proc/%d/root/aos/status" % i, "/proc/%d/cwd/aos/status" % i, "/proc/%d/root/aos/procs" % i,
                 "/proc/%d/root" % i, "/proc/%d/cwd" % i]
        writes = ["put:/proc/%d/root/aos/ctl=start %s" % (i, victim), "put:/proc/%d/cwd/aos/ctl=start %s" % (i, victim)]
        d.ctl("start " + config(d.dir, "q", ["probe", "/out", "q"] + reads + writes))
        results(d, "q")
        got = {}   # 寫的那幾個的路徑裡有空白，照整個前綴找
        for line in read(os.path.join(d.dir, "q.txt")).splitlines():
            for p in reads + writes:
                if line.startswith(p + " "):
                    got[p] = line[len(p) + 1:]
        check("ipath: (%s) the probe is uid 0 like init" % label, d.fact("q", "uid").startswith("ns: 0\n"), d.fact("q", "uid"))
        names = ["root/aos/status", "cwd/aos/status", "root/aos/procs", "root", "cwd"]
        for p, n in zip(reads, names):
            check("ipath: (%s) uid-0 proc reading /proc/<init>/%s: %s" % (label, n, got.get(p)), got.get(p, "").startswith("err"), got)
        for p, n in zip(writes, ["root/aos/ctl", "cwd/aos/ctl"]):
            check("ipath: (%s) uid-0 proc writing /proc/<init>/%s: %s" % (label, n, got.get(p)), got.get(p, "").startswith("err"), got)
        check("ipath: (%s) ... nothing was started through it" % label, not os.path.lexists(d.root + "/procs/victim") and
              "victim" not in d.status().get("aos_ctl_cmd", ""), d.status().get("aos_ctl_cmd"))
        d.stop()


# ---------------------------------------------------------------- stuck（bind 來源卡住時 daemon 不跟著卡）

def stuck_fuse(dd):
    """起 toys.py stuckfuse（在外面跑的故意不回答的 FUSE）；回 (Popen, 掛載點, 狀態夾, 說明)。Popen 是 None 就是起不來。"""
    mnt, st = os.path.join(dd, "mnt"), os.path.join(dd, "st")
    os.makedirs(mnt, exist_ok=True)
    os.makedirs(st, exist_ok=True)
    if not shutil.which("fusermount3") or not os.path.exists("/dev/fuse"):
        return None, mnt, st, "no fusermount3 or /dev/fuse"
    p = subprocess.Popen([sys.executable, os.path.join(TOYS, "toys.py"), "stuckfuse", mnt, st], stdout=subprocess.DEVNULL,
                         stderr=open(os.path.join(dd, "fuse.err"), "w"))
    wait_for(lambda: os.path.exists(st + "/ready") or os.path.exists(st + "/failed") or p.poll() is not None, 5)
    if not os.path.exists(st + "/ready"):
        p.kill()
        p.wait(5)
        return None, mnt, st, read(os.path.join(dd, "fuse.err"))[-300:]
    return p, mnt, st, ""


def stuck_pids(st):
    return sorted(int(n[6:]) for n in os.listdir(st) if n.startswith("stuck-"))


def proc_state(pid):
    try:
        return re.search(r"State:\s+(\S)", read("/proc/%d/status" % pid)).group(1)
    except OSError:
        return None


def t_stuck():
    dd = os.path.join(TMP, "stuck-fuse")
    fp, mnt, st, why = stuck_fuse(dd)
    if not fp:
        check("stuck: (skip) could not make a FUSE that hangs: %s" % why, True)
        return
    try:
        d = Daemon("stuck")   # FUSE 先掛好再起 daemon：daemon 握的「原本那一層」是起動那一刻的
        if not check("stuck: daemon up", d.pid and started(d, "main"), d.err()):
            return
        cg = d.status().get("cgroup", "off")
        cg_on = not cg.startswith("off")
        t0 = time.monotonic()
        r = d.ctl("start " + config(d.dir, "sb", ["sleep"], ns=base_ns(d.dir) + [bind(mnt + "/stuck", "/x")]), wait=30)
        el = time.monotonic() - t0
        check("stuck: start whose bind source hangs: write error EIO after the 10 s timeout (%.1f s), Timeout building the ns" % el,
              r[0] == errno.EIO and r[1] == "failed" and (r[2] or "").startswith("Timeout building the ns") and 9.5 <= el < 13, (r, el))
        sp = stuck_pids(st)
        check("stuck: ... the FUSE got the lookup and does not answer it", len(sp) == 1, sp)
        check("stuck: ... the child is still stuck in the kernel after SIGKILL (state D), not reaped",
              sp and proc_state(sp[0]) == "D", sp and proc_state(sp[0]))
        t0 = time.monotonic()
        s = d.status()
        r = d.ctl("start " + config(d.dir, "ok1", ["sleep"]))
        check("stuck: the daemon is not stuck: status reads, another start is done at once (%.2f s)" % (time.monotonic() - t0),
              s.get("pid_ns") == "1" and r == (0, "done", "-") and started(d, "ok1") and time.monotonic() - t0 < 3, r)
        check("stuck: the failed one is not on the table", not os.path.lexists(d.root + "/procs/sb"))
        check("stuck: the daemon says it did not wait for it", "did not exit 0.5 s after SIGKILL" in d.err(), d.err()[-500:])
        if cg_on:
            check("stuck: ... it was stuck before joining its cgroup, so the cgroup folder is removed at once",
                  not [n for n in os.listdir(cg) if n.startswith("p-sb-")] and "cgroup p-sb-" not in d.err(), d.err()[-400:])
        # 卡在 exec（程式在不回答的 FUSE 上）：已經進了自己的 cgroup，夾刪不掉，記下來之後再刪
        t0 = time.monotonic()
        r = d.ctl("start " + config(d.dir, "sx", [], ns=base_ns(d.dir) + [bind(mnt, "/fz")], argv=["/fz/stuck-exec"]), wait=30)
        el = time.monotonic() - t0
        check("stuck: start whose program is on the hanging FUSE: EIO after the 10 s exec timeout (%.1f s), Timeout exec" % el,
              r[0] == errno.EIO and r[1] == "failed" and (r[2] or "").startswith("Timeout exec") and 9.5 <= el < 13, (r, el))
        sp = stuck_pids(st)
        check("stuck: ... that child is stuck in the kernel too (state D)", len(sp) == 2 and all(proc_state(p) == "D" for p in sp),
              [(p, proc_state(p)) for p in sp])
        left = []
        if cg_on:
            left = [n for n in os.listdir(cg) if n.startswith("p-sx-")]
            check("stuck: ... its cgroup folder could not be removed yet and is kept for later", len(left) == 1 and
                  "cgroup %s not removed yet" % (left or ["?"])[0] in d.err(), (left, d.err()[-400:]))
        t0 = time.monotonic()
        r = d.ctl("mount ok1 %s/stuck-mount /y" % mnt, wait=30)
        el = time.monotonic() - t0
        check("stuck: ctl mount from the hanging FUSE: write error EIO after 10 s (%.1f s), MountFailed Timeout" % el,
              r[0] == errno.EIO and r[1] == "failed" and (r[2] or "").startswith("MountFailed Timeout mount took more than 10 s") and
              9.5 <= el < 13, (r, el))
        sp = stuck_pids(st)
        check("stuck: ... its helper is stuck too (state D)", len(sp) == 3 and all(proc_state(p) == "D" for p in sp),
              [(p, proc_state(p)) for p in sp])
        r = d.ctl("kill ok1 TERM")
        check("stuck: ... and ctl still works", r == (0, "done", "-"), r)
        fp.kill()   # FUSE 的 fd 關了：核心中止連線，卡住的請求回錯，兩隻帶著 SIGKILL 走掉
        fp.wait(5)
        check("stuck: once the FUSE goes away the stuck ones exit and the main loop reaps them (no zombies)",
              wait_for(lambda: all(not os.path.exists("/proc/%d" % p) for p in sp), 5), [(p, proc_state(p)) for p in sp])
        if cg_on:
            check("stuck: ... and the kept cgroup folder is removed then",
                  wait_for(lambda: not any(os.path.exists(os.path.join(cg, n)) for n in left), 5) and "removed cgroup p-sx-" in d.err(),
                  d.err()[-400:])
        check("stuck: the daemon still stops with SIGTERM (exit 0)", d.stop() == 0)
    finally:
        if fp.poll() is None:
            fp.kill()
            fp.wait(5)
        subprocess.run(["fusermount3", "-u", "-z", mnt], stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- nsby（ns.json 每筆的 by、at）

def t_nsby():
    d = Daemon("nsby")
    if not check("nsby: daemon up", d.pid and started(d, "main"), d.err()):
        return
    d.ctl("start " + config(d.dir, "w", ["sleep"]))
    started(d, "w")
    js = json.loads(d.fact("w", "ns.json"))
    check("nsby: every entry has by and at", all("by" in j and "at" in j for j in js), js)
    check("nsby: at is a UTC time (YYYY-MM-DDTHH:MM:SS.mmmZ)", all(ISO.match(j.get("at", "")) for j in js), [j.get("at") for j in js])
    check("nsby: rows from the config are by start, forced-in submounts by locked",
          all(j.get("by") == ("locked" if j.get("locked") else "start") for j in js), js)
    if any(j.get("locked") for j in js):
        check("nsby: (WSL) the locked rows under /usr are by locked", all(j["by"] == "locked" for j in js if j.get("locked")))
    cg_on = not d.status().get("cgroup", "off").startswith("off")
    nj = json.loads(d.fact("main", "ns.json"))
    want = {"/aos": "daemon", "/cgroup": "daemon"} if cg_on else {"/aos": "daemon"}
    check("nsby: init's /aos%s rows are by daemon" % (" and /cgroup" if cg_on else ""),
          {j["dst"]: j["by"] for j in nj if j["type"] in ("aos", "cgroup")} == want, nj)
    check("nsby: init's other rows are by start or locked", all(j["by"] in ("start", "locked") for j in nj if j["type"] not in ("aos", "cgroup")))
    time.sleep(0.05)
    src = os.path.join(d.dir, "live")
    os.makedirs(src, exist_ok=True)
    r = d.ctl("mount w %s /live" % src)
    js2 = json.loads(d.fact("w", "ns.json"))
    live = [j for j in js2 if j["dst"] == "/live"]
    check("nsby: a ctl mount is by mount with its own at", r == (0, "done", "-") and len(live) == 1 and live[0]["by"] == "mount" and
          ISO.match(live[0]["at"]) and live[0]["at"] != js[0]["at"], (r, live, js[0]))
    check("nsby: the start rows keep their by and at after the remeasure", [j for j in js2 if j["dst"] != "/live"] == js)
    check("nsby: the text ns has no by/at", all(len(l.split()) in (4, 5) for l in d.fact("w", "ns").splitlines()) and
          " start" not in d.fact("w", "ns") and " mount" not in d.fact("w", "ns"), d.fact("w", "ns"))
    d.stop()


# ---------------------------------------------------------------- overlay（ns 的 overlay，唯讀）

def t_overlay():
    # FUSE 當 lower 要擋（使用者 11-29 第 3 題甲）：借 stuck 組的 FUSE（只碰它的根，不碰 stuck… 名字，不會卡），先掛好再起 daemon
    fdd = os.path.join(TMP, "overlay-fuse")
    fp, fmnt, _, why = stuck_fuse(fdd)
    try:
        t_overlay_body(fp, fmnt, why)
    finally:
        if fp:
            if fp.poll() is None:
                fp.kill()
                fp.wait(5)
            subprocess.run(["fusermount3", "-u", "-z", fmnt], stderr=subprocess.DEVNULL)


def t_overlay_body(fp, fmnt, why):
    d = Daemon("overlay")
    if not check("overlay: daemon up", d.pid and started(d, "main"), d.err()):
        return
    top, bot = os.path.join(d.dir, "top"), os.path.join(d.dir, "bot")
    for p, files in ((top, {"common": "TOP", "t": "t"}), (bot, {"common": "BOT", "b": "b"})):
        os.makedirs(p, exist_ok=True)
        for n, v in files.items():
            with open(os.path.join(p, n), "w") as f:
                f.write(v)
    ov = {"type": "overlay", "lower": [top, bot], "dst": "/ov"}
    r = d.ctl("start " + config(d.dir, "ov", ["probe", "/out", "ov", "/ov", "/ov/common", "/ov/t", "/ov/b"], ns=base_ns(d.dir) + [ov]))
    check("overlay: start with an overlay entry -> done", r == (0, "done", "-"), r)
    got = results(d, "ov")
    check("overlay: both layers show in one folder, the first lower on top",
          got == {"/ov": "ok b common t", "/ov/common": "ok TOP", "/ov/t": "ok t", "/ov/b": "ok b"}, got)
    d.ctl("start " + config(d.dir, "ovw", ["write", "/out", "ovw", "/ov/x", "/ov/common"], ns=base_ns(d.dir) + [ov]))
    got = results(d, "ovw")
    check("overlay: it is read-only (new file and existing file: EROFS)", got == {"/ov/x": "err EROFS", "/ov/common": "err EROFS"}, got)
    table = [l.split() for l in d.fact("ov", "ns").splitlines()]
    check("overlay: ns line 'overlay <top>:<bot> /ov ro'", ["overlay", top + ":" + bot, "/ov", "ro"] in table, table)
    row = [j for j in json.loads(d.fact("ov", "ns.json")) if j["dst"] == "/ov"]
    check("overlay: ns.json row has type overlay, lower as an array, rw false, by start",
          len(row) == 1 and row[0]["type"] == "overlay" and row[0]["lower"] == [top, bot] and row[0]["rw"] is False and
          row[0]["by"] == "start" and "src" not in row[0], row)
    check("overlay: ns_check ok", d.fact("ov", "ns_check") == "ok\n", d.fact("ov", "ns_check"))
    mi = [l.split() for l in read("/proc/%d/mountinfo" % d.hostpid("ov")).splitlines()]
    m = [l for l in mi if l[4] == "/ov"]
    check("overlay: mountinfo: /ov is an overlay, ro", m and m[0][m[0].index("-") + 1] == "overlay" and m[0][5].startswith("ro"), m)
    cases = [("one lower", {"type": "overlay", "lower": [top], "dst": "/z"}, "at least 2"),
             ("lower not an array", {"type": "overlay", "lower": top, "dst": "/z"}, "at least 2"),
             ("relative lower", {"type": "overlay", "lower": [top, "rel/x"], "dst": "/z"}, "absolute"),
             ("missing lower", {"type": "overlay", "dst": "/z"}, "lower"),
             ("rw on overlay", {"type": "overlay", "lower": [top, bot], "dst": "/z", "rw": True}, "unknown key"),
             ("src on overlay", {"type": "overlay", "lower": [top, bot], "dst": "/z", "src": top}, "unknown key")]
    for k, (what, e, word) in enumerate(cases):
        r = d.ctl("start " + config(d.dir, "ob%d" % k, ["sleep"], ns=base_ns(d.dir) + [e]))
        check("overlay: %s -> EIO, ConfigBad" % what, r[0] == errno.EIO and "ConfigBad" in (r[2] or "") and word in (r[2] or ""), r)
    r = d.ctl("start " + config(d.dir, "onx", ["sleep"], ns=base_ns(d.dir) + [{"type": "overlay", "lower": [top, "/nonexistent/x"], "dst": "/z"}]))
    check("overlay: a lower that does not exist -> EIO, StartFailed (overlay)", r[0] == errno.EIO and
          (r[2] or "").startswith("StartFailed") and "overlay" in (r[2] or ""), r)
    if not fp:
        check("overlay: (skip) could not mount a FUSE for the FUSE-lower checks: %s" % why, True)
    else:
        link = os.path.join(d.dir, "to-fuse")
        os.symlink(fmnt, link)
        for k, (what, low) in enumerate((("a FUSE folder", fmnt), ("a symlink to a FUSE folder", link))):
            r = d.ctl("start " + config(d.dir, "ofu%d" % k, ["sleep"],
                                        ns=base_ns(d.dir) + [{"type": "overlay", "lower": [top, low], "dst": "/z"}]))
            check("overlay: lower is %s -> EIO, StartFailed (overlay ... FUSE ... refused), not on the table" % what,
                  r[0] == errno.EIO and r[1] == "failed" and (r[2] or "").startswith("StartFailed") and
                  "overlay lower " + low + " is a FUSE mount: refused" in (r[2] or "") and
                  not os.path.lexists(d.root + "/procs/ofu%d" % k), r)
        r = d.ctl("start " + config(d.dir, "obf", ["sleep"], ns=base_ns(d.dir) + [bind(fmnt, "/fz")]))
        check("overlay: a bind of the same FUSE folder still works (done)", r == (0, "done", "-") and started(d, "obf"), r)
    d.stop()


# ---------------------------------------------------------------- ovlayers（overlay 的 lower 一層一層給：沒有 255 字的上限）

OVL_PROBE = r"""
import ctypes, os, sys
libc = ctypes.CDLL(None, use_errno=True)
uid, gid = os.getuid(), os.getgid()
if libc.unshare(0x10000000 | 0x00020000) != 0:   # CLONE_NEWUSER | CLONE_NEWNS
    sys.exit(3)
for f, v in (("setgroups", "deny"), ("uid_map", "0 %d 1" % uid), ("gid_map", "0 %d 1" % gid)):
    with open("/proc/self/" + f, "w") as x:
        x.write(v)
ds = [os.open(p, os.O_PATH | os.O_DIRECTORY) for p in sys.argv[1:3]]
def ok(cmd, vals):   # fsopen 430, fsconfig 431 (the same number on every arch); FSCONFIG_CMD_CREATE 6
    fs = libc.syscall(430, b"overlay", 1)
    if fs < 0:
        sys.exit(4)
    r = 0
    for val, aux in vals:
        r = r or libc.syscall(431, fs, cmd, b"lowerdir+", val, aux)
    r = r or libc.syscall(431, fs, 6, None, None, 0)
    os.close(fs)
    return r == 0
print("fd" if ok(5, [(None, d) for d in ds]) else "-", "plus" if ok(1, [(b"/proc/self/fd/%d" % d, 0) for d in ds]) else "-")
"""
OVL_CAPS = []


def overlay_caps():
    """這個 Linux 的 overlay 收哪幾種一層一層的給法，照實際試出來的（不照版本號：公司 WSL 的 6.6 有 backport 進來的
    lowerdir+）：回 {"fd": SET_FD "lowerdir+" 收 O_PATH 的 fd, "plus": SET_STRING "lowerdir+" 收}；試不了回 None。
    在另一個 python 裡開 user＋mount namespace、fsopen("overlay")、兩層一層一層給，一直試到 FSCONFIG_CMD_CREATE（建出一塊
    overlay 但不 fsmount、不掛到任何地方）：6.4 以前 overlay 走舊的掛載介面，fsconfig 對任何字串鍵都先存起來回 0，到 create
    才因為不認得 lowerdir+ 回 EINVAL，只試 fsconfig 那一步會把 plus 誤判成收（12-01 審查 M1）。"""
    if not OVL_CAPS:
        ls = [os.path.join(TMP, "ovlprobe", n) for n in ("a", "b")]
        for x in ls:
            os.makedirs(x, exist_ok=True)
        r = subprocess.run([sys.executable, "-I", "-c", OVL_PROBE] + ls, capture_output=True, text=True, timeout=30)
        w = r.stdout.split()
        OVL_CAPS.append({"fd": w[0] == "fd", "plus": w[1] == "plus"} if r.returncode == 0 and len(w) == 2 else None)
    return OVL_CAPS[0]


def t_ovlayers():
    """daemon 照 Linux 收哪種給法挑：fsconfig SET_FD lowerdir+（直接給 O_PATH 的 fd，6.15 起）、SET_STRING lowerdir+
    /proc/self/fd/N（6.7 起，也有 backport 到更舊的，例如公司 WSL 的 6.6.114）、都不收時一個 lowerdir 整串（≤255 字，約 14 層）；
    版本照 Linux 原始碼（12-01 審查 M2 更正，以前寫 6.13、6.8）。這裡的預期跟著 overlay_caps() 實際試出來的走，不看版本號。"""
    caps = overlay_caps()
    if not check("ovlayers: probed which lowerdir+ forms this Linux takes (%s)" % caps, caps is not None, caps):
        return
    d = Daemon("ovlayers")
    if not check("ovlayers: daemon up", d.pid and started(d, "main"), d.err()):
        return
    def layer(path, files):
        os.makedirs(path, exist_ok=True)
        for n, v in files.items():
            with open(os.path.join(path, n), "w") as f:
                f.write(v)
        return path
    one_by_one = caps["fd"] or caps["plus"]
    lows = [layer(os.path.join(d.dir, "L%02d_" % i + "x" * 140), {"u%02d" % i: str(i), "common": "C%02d" % i}) for i in range(20)]
    total = len(":".join(lows))
    ov = {"type": "overlay", "lower": lows, "dst": "/ov"}
    names = ["u%02d" % i for i in range(20)]
    r = d.ctl("start " + config(d.dir, "o20", ["probe", "/out", "o20", "/ov", "/ov/common"] + ["/ov/" + n for n in names],
                                ns=base_ns(d.dir) + [ov]))
    if one_by_one and check("ovlayers: 20 lowers, %d bytes of paths -> done" % total, total > 2500 and r == (0, "done", "-"),
                            (total, r)):
        got = results(d, "o20")
        check("ovlayers: all 20 files and common in one folder", got.get("/ov") == "ok " + " ".join(sorted(names + ["common"])) and
              all(got.get("/ov/u%02d" % i) == "ok %d" % i for i in range(20)), got)
        check("ovlayers: common comes from the top layer", got.get("/ov/common") == "ok C00", got.get("/ov/common"))
        row = [j for j in json.loads(d.fact("o20", "ns.json")) if j["dst"] == "/ov"]
        check("ovlayers: ns.json lower and real have 20 layers, top first", len(row) == 1 and row[0]["lower"] == lows and
              row[0].get("real") == lows, row)
        check("ovlayers: ns_check ok", d.fact("o20", "ns_check") == "ok\n", d.fact("o20", "ns_check"))
        mi = [l.split() for l in read("/proc/%d/mountinfo" % d.hostpid("o20")).splitlines()]
        opts = [l[l.index("-") + 3] for l in mi if l[4] == "/ov"]
        want = "lowerdir+=" + lows[0] if caps["fd"] else "lowerdir+=/proc/self/fd/"
        check("ovlayers: mountinfo shows lowerdir+ (%s)" % ("takes an O_PATH fd: real paths" if caps["fd"] else
                                                         "takes the string only: /proc/self/fd/N"), opts and want in opts[0], opts)
    else:
        check("ovlayers: 20 lowers on a Linux that takes no lowerdir+ -> EIO, StartFailed (overlay ... do not fit)", r[0] == errno.EIO and
              (r[2] or "").startswith("StartFailed") and "do not fit" in (r[2] or ""), r)
    deep = layer(os.path.join(d.dir, "d" * 200, "e" * 100), {"deep": "D"})
    bot = layer(os.path.join(d.dir, "bot"), {"b": "B"})
    r = d.ctl("start " + config(d.dir, "olong", ["probe", "/out", "olong", "/ov/deep", "/ov/b"],
                                ns=base_ns(d.dir) + [{"type": "overlay", "lower": [deep, bot], "dst": "/ov"}]))
    check("ovlayers: one lower whose path alone is %d bytes -> done, both layers seen" % len(deep),
          len(deep) > 255 and r == (0, "done", "-") and results(d, "olong") == {"/ov/deep": "ok D", "/ov/b": "ok B"}, r)
    odd = layer(os.path.join(d.dir, "co:lon\\back"), {"odd": "O"})
    r = d.ctl("start " + config(d.dir, "oodd", ["probe", "/out", "oodd", "/ov/odd", "/ov/b"],
                                ns=base_ns(d.dir) + [{"type": "overlay", "lower": [odd, bot], "dst": "/ov"}]))
    row = [j for j in json.loads(d.fact("oodd", "ns.json") or "[]") if j["dst"] == "/ov"] if r[0] == 0 else []
    check("ovlayers: a lower named with ':' and '\\' -> done, seen, ns.json keeps the name",
          r == (0, "done", "-") and results(d, "oodd") == {"/ov/odd": "ok O", "/ov/b": "ok B"} and
          row and row[0]["lower"] == [odd, bot] and row[0].get("real") == [odd, bot], (r, row))
    # 12-01 審查 L1：第一層 overlay 不收（公司 WSL 6.6.114 上 /proc 當 lower 是 create overlay 回 EINVAL）、又是 20 層（第 3 種
    # 一定放不下）：報的要是第一層那個真原因，第 3 種的 do not fit＋E2BIG 只附在 [...] 裡。兩種 lowerdir+ 都不收的 Linux 不驗
    if one_by_one:
        r = d.ctl("start " + config(d.dir, "obad", ["sleep"], ns=base_ns(d.dir) + [{"type": "overlay", "lower": ["/proc"] + lows[1:],
                                                                                   "dst": "/ov"}]))
        msg = r[2] or ""
        head = msg.split(" [", 1)[0].split(" (", 1)[0]   # 只有一種失敗時沒有 [...]，要再切掉「 (來源)」（12-01 第二輪審查 M-1）
        if r[0] == 0:
            check("ovlayers: L1 /proc as the top lower of 20 -> this Linux takes it (done; nothing to check)", r == (0, "done", "-"), r)
        elif caps["fd"]:
            check("ovlayers: L1 /proc as the top lower of 20 -> EIO, StartFailed with the real cause (create overlay / overlay lower 1: "
                  "Invalid argument), do not fit at most inside [...]", r[0] == errno.EIO and
                  head in ("StartFailed create overlay", "StartFailed overlay lower 1") and
                  "do not fit" not in msg.split(" [", 1)[0] and msg.endswith(": Invalid argument"), r)
        else:
            check("ovlayers: L1 /proc as the top lower of 20 -> EIO, StartFailed with the real cause first (lowerdir+ /proc/self/fd/N: "
                  "create overlay or overlay lower 1, Invalid argument), the fd form's EBADF and the one-string form's do not fit "
                  "only inside [...]", r[0] == errno.EIO and head in ("StartFailed create overlay", "StartFailed overlay lower 1") and
                  msg.startswith(head + " [as lowerdir+ /proc/self/fd/N; the other forms failed too: lowerdir+ fd: overlay lower 1: "
                                 "Bad file descriptor; one lowerdir string: overlay: 20 layers do not fit") and
                  msg.endswith("): Invalid argument"), r)
    r = d.ctl("start " + config(d.dir, "o501", ["sleep"],
                                ns=base_ns(d.dir) + [{"type": "overlay", "lower": [bot] * 501, "dst": "/ov"}]))
    check("ovlayers: 501 lowers -> EIO, ConfigBad (at most 500)", r[0] == errno.EIO and "ConfigBad" in (r[2] or "") and
          "at most 500" in (r[2] or ""), r)
    d.stop()


# ---------------------------------------------------------------- merge（合併目錄 B：留空 tmpfs，跑的時候一個一個檔掛進去）

def t_merge():
    dd = os.path.join(TMP, "merge")
    d = Daemon("merge", None, init_extra={"ns": base_ns(dd) + [ent("tmpfs", "/merged")]})
    if not check("merge: daemon up (init has an empty tmpfs at /merged)", d.pid and started(d, "main"), d.err()):
        return
    check("merge: /merged starts empty", d.ask("/merged") == "ok", d.ask("/merged"))
    files = {}
    for sub, name, val in (("one", "tool-a", "A"), ("two", "tool-b", "B")):
        os.makedirs(os.path.join(dd, sub), exist_ok=True)
        files[name] = os.path.join(dd, sub, name)
        with open(files[name], "w") as f:
            f.write(val)
    rs = [d.ctl("mount main %s /merged/%s" % (files[n], n)) for n in ("tool-a", "tool-b")]
    check("merge: ctl mount of two single files from two host folders -> done", rs == [(0, "done", "-")] * 2, rs)
    check("merge: init sees both in one folder", d.ask("/merged") == "ok tool-a tool-b", d.ask("/merged"))
    check("merge: ... with their contents", d.ask("/merged/tool-a") == "ok A" and d.ask("/merged/tool-b") == "ok B")
    table = [l.split() for l in d.fact("main", "ns").splitlines()]
    check("merge: ns has one bind line per file", all(["bind", files[n], "/merged/" + n, "ro"] in table for n in files), table)
    nj = [j for j in json.loads(d.fact("main", "ns.json")) if j["dst"].startswith("/merged/")]
    check("merge: ns.json rows are by mount", len(nj) == 2 and all(j["by"] == "mount" for j in nj), nj)
    check("merge: ns_check ok", d.fact("main", "ns_check") == "ok\n", d.fact("main", "ns_check"))
    r = d.ctl("umount main /merged/tool-a")
    check("merge: umount one -> done; measured: an empty mount-point file stays (%s)" % d.ask("/merged/tool-a"),
          r == (0, "done", "-") and d.ask("/merged/tool-a") == "ok" and d.ask("/merged/tool-b") == "ok B", r)
    d.stop()


# ---------------------------------------------------------------- rinit（ctl 的 restart-init，使用者 11-26 定）

def t_rinit():
    dd = os.path.join(TMP, "rinit")
    xdir = os.path.join(dd, "x")
    os.makedirs(xdir, exist_ok=True)
    d = Daemon("rinit", None, "--restart-limit", "1", "--on-restart-limit", "stay", init_extra={"ns": base_ns(dd) + [bind(xdir, "/x")]})
    if not check("rinit: daemon up (--restart-limit 1 --on-restart-limit stay)", d.pid and init_up(d), d.err()):
        return

    r = d.ctl("restart-init")
    check("rinit: init alive -> write error EINVAL, rejected InitAlive", r[0] == errno.EINVAL and r[1] == "rejected" and
          (r[2] or "").startswith("InitAlive"), r)
    r = d.ctl("restart-init now")
    check("rinit: an argument -> EINVAL ArgumentsBad", r[0] == errno.EINVAL and (r[2] or "").startswith("ArgumentsBad"), r)
    hp = d.hostpid("main")
    d.ctl("kill main KILL")
    wait_for(lambda: d.status().get("init_restarts") == "1" and started(d, "main", 0.05) and d.hostpid("main") != hp, 5)
    hp = d.hostpid("main")
    d.ctl("kill main KILL")
    gone_ = wait_for(lambda: d.status().get("init_state", "").startswith("gone"), 5)
    check("rinit: two deaths -> init gone (restart limit, stay)", gone_ and d.status().get("init_restarts") == "1", d.status())
    r = d.ctl("restart-init")
    s = d.status()
    check("rinit: restart-init while init is gone -> done; init alive again, restart counts back to 0",
          r == (0, "done", "-") and s.get("init_state") == "alive" and s.get("init_restarts") == "0" and
          s.get("init_deaths_in_window") == "0" and d.fact("main", "state") == "alive\n" and d.hostpid("main") != hp, (r, s))
    kt = wait_for(lambda: read(os.path.join(d.dir, "init-%d.txt" % ns_pid(d, "main"))), 5) or ""   # init 記的是它自己看到的 PID
    check("rinit: it is a real init: AOS_ROOT=/aos, reads /aos/status; /aos in its ns", kt.startswith("ok pid_ns: 1") and
          "\nroot /aos\n" in kt and ["aos", "-", "/aos", "rw"] in [l.split() for l in d.fact("main", "ns").splitlines()], kt)
    check("rinit: stderr says restart-init", "restart-init: starting init main" in d.err(), d.err()[-300:])
    hp = d.hostpid("main")
    d.ctl("kill main KILL")
    check("rinit: the restart window was reset: the next death is restarted again (init_restarts 1)",
          wait_for(lambda: d.status().get("init_restarts") == "1" and started(d, "main", 0.05) and d.hostpid("main") != hp, 5), d.status())
    hp = d.hostpid("main")
    d.ctl("kill main KILL")
    wait_for(lambda: d.status().get("init_state", "").startswith("gone"), 5)
    r1 = d.ctl("forget main")
    r2 = d.ctl("restart-init")
    check("rinit: after forget of the gone init, restart-init starts it", r1 == (0, "done", "-") and r2 == (0, "done", "-") and
          started(d, "main") and d.status().get("init_state") == "alive", (r1, r2))
    # 起不來：init 天空的 bind 來源不見了
    for _ in range(2):
        hp = d.hostpid("main")
        d.ctl("kill main KILL")
        wait_for(lambda: d.status().get("init_state", "").startswith("gone") or
                 (started(d, "main", 0.05) and d.hostpid("main") != hp), 5)
    os.rmdir(xdir)
    r = d.ctl("restart-init")
    s = d.status()
    check("rinit: init that cannot start -> write error EIO, failed; init_state gone (restart-init failed …); daemon stays",
          r[0] == errno.EIO and r[1] == "failed" and "bind source" in (r[2] or "") and
          s.get("init_state", "").startswith("gone (restart-init failed") and d.p.poll() is None, (r, s.get("init_state")))
    os.makedirs(xdir)
    r = d.ctl("restart-init")
    check("rinit: fixed, restart-init again -> done", r == (0, "done", "-") and started(d, "main"), r)
    # 表上同名的是一般 proc
    for _ in range(2):
        hp = d.hostpid("main")
        d.ctl("kill main KILL")
        wait_for(lambda: d.status().get("init_state", "").startswith("gone") or
                 (started(d, "main", 0.05) and d.hostpid("main") != hp), 5)
    d.ctl("forget main")
    other = os.path.join(d.dir, "other")
    os.makedirs(other, exist_ok=True)
    d.ctl("start " + config(other, "main", ["sleep"], ns=base_ns(d.dir)))
    r = d.ctl("restart-init")
    check("rinit: a proc named main that is not init is on the table -> EINVAL ProcExists",
          r[0] == errno.EINVAL and (r[2] or "").startswith("ProcExists"), r)
    d.stop()
    dj = write_json(os.path.join(TMP, "rinit-noinit", "daemon.json"), {})
    d = Daemon("rinit-noinit", args=[dj])
    r = d.ctl("restart-init")
    check("rinit: no init in the daemon config -> EINVAL NoInit", r[0] == errno.EINVAL and (r[2] or "").startswith("NoInit"), r)
    d.stop()


# ---------------------------------------------------------------- iface（介面宣告 .aos/decl，使用者 11-26 定；11-27 從舊寫法 __meta/__interfaces 改名；12-01 從 .aos/interfaces 改名 .aos/decl，舊名這一版留一個 symlink）

def t_iface():
    d = Daemon("iface")
    if not check("iface: daemon up", d.pid and init_up(d), d.err()):
        return
    base = d.root + "/.aos/decl/aos"
    check("iface: the old __meta/ is gone (renamed to .aos/, names inside without __), here and in procs/main/",
          not os.path.lexists(d.root + "/__meta") and not os.path.lexists(d.root + "/procs/main/__meta") and
          not os.path.lexists(d.root + "/.aos/__interfaces"))
    check("iface: .aos/decl/aos holds ctl/, procctl/, jsonpath and (since the entry, 11-30) description; no exec/ (12-01: "
          "the entry moved to .aos/kernel/exec, its aos/exec/path declaration is gone)",
          sorted(os.listdir(base)) == ["ctl", "description", "jsonpath", "procctl"], os.listdir(base))
    # 12-01：宣告夾改名 .aos/decl、入口搬到 .aos/kernel/exec；舊名 .aos/interfaces（指到 decl 的 symlink）、.aos/exec 只留這一版
    check("iface: .aos holds decl/, kernel/, entry/ and the old names exec and interfaces (this version only)",
          sorted(os.listdir(d.root + "/.aos")) == ["decl", "entry", "exec", "interfaces", "kernel"], os.listdir(d.root + "/.aos"))
    old = d.root + "/.aos/interfaces"
    check("iface: the old name .aos/interfaces is a symlink to decl, and the old paths read the same",
          os.path.islink(old) and os.readlink(old) == "decl" and read(old + "/aos/ctl/file/path") == "ctl\n" and
          sorted(os.listdir(old + "/aos")) == sorted(os.listdir(base)), (os.path.islink(old) and os.readlink(old)))
    check("iface: .aos/kernel is a folder (0555)", os.path.isdir(d.root + "/.aos/kernel") and
          stat.S_IMODE(os.stat(d.root + "/.aos/kernel").st_mode) == 0o555)
    # 12-01【擬】（決策審查第 3 題）：aos/ctl 一種講法一個子夾、沒有 kind；daemon 只有 file；指令表搬到 aos/procctl
    check("iface: aos/ctl is a folder holding only file/ (one subfolder per way of sending; no kind file)",
          os.path.isdir(base + "/ctl") and sorted(os.listdir(base + "/ctl")) == ["file"], os.listdir(base + "/ctl"))
    check("iface: aos/ctl/kind is gone (12-01)", not os.path.lexists(base + "/ctl/kind"))
    fb = base + "/ctl/file"
    check("iface: aos/ctl/file is a folder with path, busy, error",
          os.path.isdir(fb) and sorted(os.listdir(fb)) == ["busy", "error", "path"], os.listdir(fb))
    check("iface: aos/ctl/file/path is ctl, and that is the ctl next to .aos", read(fb + "/path") == "ctl\n" and
          os.path.exists(os.path.join(d.root, read(fb + "/path").strip())))
    check("iface: aos/ctl/file/busy is EBUSY", read(fb + "/busy") == "EBUSY\n", read(fb + "/busy"))
    check("iface: aos/ctl/file/error is 'status aos_ctl_error', and status has that line",
          read(fb + "/error") == "status aos_ctl_error\n" and "aos_ctl_error" in d.status(), read(fb + "/error"))
    check("iface: aos/procctl is a folder with commands only",
          os.path.isdir(base + "/procctl") and os.listdir(base + "/procctl") == ["commands"], os.listdir(base + "/procctl"))
    cmds = read(base + "/procctl/commands").split()
    check("iface: aos/procctl/commands lists the commands, restart-init included",
          cmds == ["start", "kill", "mount", "umount", "forget", "restart-init"], cmds)
    res = [d.ctl(c) for c in cmds]
    check("iface: ... and ctl knows every one of them (no CommandUnknown)",
          all(r[0] == errno.EINVAL and not (r[2] or "").startswith("CommandUnknown") for r in res), res)
    r = d.ctl("frobnicate")
    check("iface: ... while a word not listed is CommandUnknown", (r[2] or "").startswith("CommandUnknown"), r)
    check("iface: aos/jsonpath is an empty file", os.path.isfile(base + "/jsonpath") and read(base + "/jsonpath") == "")
    modes = {p: os.stat(p).st_mode & 0o777 for p in (d.root + "/.aos", d.root + "/.aos/decl", base, base + "/ctl", fb,
                                                      base + "/procctl", fb + "/path", fb + "/busy", fb + "/error",
                                                      base + "/procctl/commands", base + "/jsonpath")}
    check("iface: read-only (folders 0555, files 0444)", list(modes.values()) == [0o555] * 6 + [0o444] * 5, modes)
    errs = []
    for f in (lambda: os.close(os.open(fb + "/path", os.O_WRONLY)), lambda: os.close(os.open(fb + "/busy", os.O_WRONLY)),
              lambda: os.close(os.open(fb + "/error", os.O_WRONLY)),
              lambda: os.close(os.open(base + "/procctl/commands", os.O_WRONLY)), lambda: os.mkdir(base + "/x"),
              lambda: os.close(os.open(base + "/new", os.O_WRONLY | os.O_CREAT)),
              lambda: os.close(os.open(base + "/ctl/kind", os.O_WRONLY | os.O_CREAT)),
              lambda: os.unlink(base + "/jsonpath"), lambda: os.unlink(fb + "/path")):
        try:
            f()
            errs.append("ok")
        except OSError as e:
            errs.append(errno.errorcode.get(e.errno, str(e.errno)))
    check("iface: writing, making (ctl/kind included), removing under .aos all fail with EACCES (%s)" % " ".join(errs),
          errs == ["EACCES"] * len(errs), errs)
    d.ctl("start " + config(d.dir, "w", ["sleep"]))
    started(d, "w")
    for n in ("main", "w"):
        p = "%s/procs/%s/.aos/decl/aos" % (d.root, n)
        check("iface: procs/%s/ declares aos/proc (an empty file), and (since the entry, 11-30) description" % n,
              sorted(os.listdir(p)) == ["description", "proc"] and read(p + "/proc") == "", os.listdir(p))
        q = "%s/procs/%s/.aos" % (d.root, n)
        check("iface: procs/%s/.aos holds decl/, kernel/ and the old names exec and interfaces (a symlink to decl)" % n,
              sorted(os.listdir(q)) == ["decl", "exec", "interfaces", "kernel"] and os.readlink(q + "/interfaces") == "decl" and
              read(q + "/interfaces/aos/proc") == "", os.listdir(q))
    ib = "/aos/.aos/decl/aos"
    check("iface: init reads /aos/.aos/decl/aos/ctl/file/path", d.ask(ib + "/ctl/file/path") == "ok ctl|")
    check("iface: init reads .../ctl/file/busy, .../ctl/file/error and .../procctl/commands",
          d.ask(ib + "/ctl/file/busy") == "ok EBUSY|" and d.ask(ib + "/ctl/file/error") == "ok status aos_ctl_error|" and
          d.ask(ib + "/procctl/commands") == "ok start kill mount umount forget restart-init|",
          [d.ask(ib + x) for x in ("/ctl/file/busy", "/ctl/file/error", "/procctl/commands")])
    check("iface: init reads the old name too: /aos/.aos/interfaces/aos/ctl/file/path",
          d.ask("/aos/.aos/interfaces/aos/ctl/file/path") == "ok ctl|")
    a = d.ask(ib + "/ctl/kind")
    check("iface: init finds no /aos/.aos/decl/aos/ctl/kind (%s)" % a, a == "err ENOENT", a)
    check("iface: init reads .../aos/jsonpath and procs/w/.aos/decl/aos/proc",
          d.ask("/aos/.aos/decl/aos/jsonpath") == "ok" and d.ask("/aos/procs/w/.aos/decl/aos/proc") == "ok")
    a = d.ask("put:/aos/.aos/decl/aos/ctl/file/path=sock")
    check("iface: init cannot change the declaration: EACCES (%s)" % a, a == "err EACCES" and read(fb + "/path") == "ctl\n", a)
    a = d.ask("put:/aos/.aos/decl/aos/ctl/kind=socket")
    check("iface: init cannot put a kind file back: EACCES (%s)" % a, a == "err EACCES" and not os.path.lexists(base + "/ctl/kind"), a)
    d.stop()



# ---------------------------------------------------------------- oldlinux（舊版 Linux 照跑、status 講明風險，使用者 11-26 定）

def t_oldlinux():
    d = Daemon("oldlinux")
    if not check("oldlinux: daemon up", d.pid and started(d, "main"), d.err()):
        return
    s = d.status()
    abi = int(s.get("landlock_abi", "0"))
    keys = list(s)
    if abi < 6:
        w = s.get("landlock_warning", "")
        check("oldlinux: ABI %d < 6: status has landlock_warning right after landlock_abi" % abi,
              "landlock_warning" in keys and keys.index("landlock_warning") == keys.index("landlock_abi") + 1, keys)
        check("oldlinux: ... it names Linux 6.12 and the three risks (signals, abstract unix sockets, no daemon inside a proc)",
              "6.12" in w and "signal each other" in w and "abstract unix sockets" in w and "daemon cannot run inside a proc" in w, w)
        check("oldlinux: ... and the daemon logged the same warning when it started", "warning: Landlock ABI %d" % abi in d.err())
    else:
        check("oldlinux: ABI %d >= 6: no landlock_warning" % abi, "landlock_warning" not in keys, keys)
    d.stop()


# ---------------------------------------------------------------- beneath（bind 的 beneath：從那個夾往下開，使用者 11-26 定）

def t_beneath():
    d = Daemon("beneath")
    if not check("beneath: daemon up", d.pid and started(d, "main"), d.err()):
        return
    top = os.path.join(d.dir, "top")
    os.makedirs(os.path.join(top, "in", "deep"))
    os.makedirs(os.path.join(d.dir, "outside"))
    write_json(os.path.join(top, "in", "file.txt"), "inside")
    write_json(os.path.join(d.dir, "outside", "secret"), "secret")
    os.symlink("in", os.path.join(top, "link-in"))
    os.symlink("/etc", os.path.join(top, "link-out"))
    os.symlink("../outside", os.path.join(top, "link-up"))
    os.symlink("in/../../outside", os.path.join(top, "in-dotdot"))

    def run(name, entry, probe=("/b",)):
        r = d.ctl("start " + config(d.dir, name, ["probe", "/out", name] + list(probe), ns=base_ns(d.dir) + [entry]))
        return r

    def row(name, dst="/b"):
        return [j for j in json.loads(d.fact(name, "ns.json")) if j["dst"] == dst]

    e = dict(bind(os.path.join(top, "in"), "/b"), beneath=top)
    r = run("ok1", e, ["/b/file.txt"])
    got = results(d, "ok1")
    rw = row("ok1")
    check("beneath: src under beneath -> done, the proc reads the file", r == (0, "done", "-") and got.get("/b/file.txt") == "ok inside",
          (r, got))
    check("beneath: ns.json row keeps beneath and has real (the opened place)", rw and rw[0].get("beneath") == top and
          rw[0].get("real") == os.path.join(top, "in"), rw)
    check("beneath: the text ns has no beneath (same 4 or 5 words a row)",
          ["bind", os.path.join(top, "in"), "/b", "ro"] in [l.split() for l in d.fact("ok1", "ns").splitlines()])
    r = run("ok2", dict(bind(os.path.join(top, "link-in"), "/b"), beneath=top), ["/b/file.txt"])
    check("beneath: a symlink that stays inside is fine; real is where it led", r == (0, "done", "-") and
          results(d, "ok2").get("/b/file.txt") == "ok inside" and row("ok2")[0].get("real") == os.path.join(top, "in"), r)
    r = run("ok3", dict(bind(top, "/b"), beneath=top), ["/b/in/file.txt"])
    check("beneath: src equal to beneath works", r == (0, "done", "-") and results(d, "ok3").get("/b/in/file.txt") == "ok inside", r)
    r = run("ok4", dict(bind("/usr", "/b"), beneath="/"), ["/b/bin"])
    check("beneath: beneath / works", r == (0, "done", "-"), r)
    for name, src, why in (("out1", "link-out", "an absolute symlink to /etc"), ("out2", "link-up", "a symlink to ../outside"),
                           ("out3", "in-dotdot", "a symlink through in/../../outside")):
        r = run(name, dict(bind(os.path.join(top, src), "/b"), beneath=top))
        check("beneath: %s -> EIO StartFailed, says it leads out of beneath" % why, r[0] == errno.EIO and r[1] == "failed" and
              (r[2] or "").startswith("StartFailed") and "leads out of " + top in (r[2] or "") and
              not os.path.exists(d.root + "/procs/" + name), r)
    r = run("nolink", dict(bind(os.path.join(top, "link-out"), "/b")), ["/b/hostname"])
    check("beneath: without beneath the same symlink is followed (real /etc, src as written)", r == (0, "done", "-") and
          row("nolink")[0].get("real") == "/etc" and row("nolink")[0].get("src") == os.path.join(top, "link-out"), r)
    r = run("magic", dict(bind("/proc/self/root", "/b"), beneath="/proc"))
    check("beneath: a /proc magic link (/proc/self/root beneath /proc) -> EIO", r[0] == errno.EIO and "magic link" in (r[2] or ""), r)
    r = run("gone", dict(bind(os.path.join(d.dir, "nope", "x"), "/b"), beneath=os.path.join(d.dir, "nope")))
    check("beneath: beneath that does not exist -> EIO StartFailed bind beneath", r[0] == errno.EIO and
          "bind beneath" in (r[2] or ""), r)
    bad = [("src not under beneath", dict(bind(os.path.join(d.dir, "outside"), "/b"), beneath=top), "not under"),
           ("beneath relative", dict(bind(os.path.join(top, "in"), "/b"), beneath="top"), "absolute"),
           ("beneath not a string", dict(bind(os.path.join(top, "in"), "/b"), beneath=5), "string"),
           ("beneath with ..", dict(bind(os.path.join(top, "in"), "/b"), beneath=top + "/../top"), ".."),
           ("beneath on a tmpfs entry", dict(ent("tmpfs", "/b"), beneath=top), "unknown key")]
    for i, (what, entry, word) in enumerate(bad):
        r = run("bad%d" % i, entry)
        check("beneath: %s -> EIO ConfigBad" % what, r[0] == errno.EIO and (r[2] or "").startswith("ConfigBad") and word in r[2], r)
    d.stop()


# ---------------------------------------------------------------- real（ns.json 的 real，使用者 11-26 定）

def t_real():
    d = Daemon("real")
    if not check("real: daemon up", d.pid and init_up(d), d.err()):
        return
    s = d.status()
    cg_on = not s.get("cgroup", "off").startswith("off")
    nj = json.loads(d.fact("main", "ns.json"))
    by = {j["dst"]: j for j in nj}
    check("real: every bind row of init has real (here the same as src: no symlinks)",
          all(j.get("real") == j["src"] for j in nj if j["type"] == "bind"), [j for j in nj if j["type"] == "bind"])
    check("real: locked rows carry the real of the bind that brought them",
          all(j.get("real") == j["src"] for j in nj if j.get("locked")), [j for j in nj if j.get("locked")])
    check("real: tmpfs, proc, dev and the aos row have no real",
          all("real" not in j for j in nj if j["type"] in ("tmpfs", "proc", "dev", "aos")), nj)
    if cg_on:
        check("real: init's cgroup row has real (the cgroup folder the daemon opened)", by["/cgroup"].get("real") == s["cgroup"], by["/cgroup"])
    a = os.path.join(d.dir, "a")
    b = os.path.join(d.dir, "b")
    for x in (a, b):
        os.makedirs(x)
        write_json(os.path.join(x, "f"), x)
    os.symlink("a", os.path.join(d.dir, "la"))
    os.symlink(b, os.path.join(d.dir, "lb"))
    ov = {"type": "overlay", "lower": [os.path.join(d.dir, "la"), os.path.join(d.dir, "lb")], "dst": "/ov"}
    r = d.ctl("start " + config(d.dir, "w", ["sleep"], ns=base_ns(d.dir) + [bind(os.path.join(d.dir, "la"), "/la"), ov]))
    check("real: a proc with a symlinked bind src and a symlinked overlay starts", r == (0, "done", "-"), r)
    rows = {j["dst"]: j for j in json.loads(d.fact("w", "ns.json"))}
    check("real: bind via a symlink: src as written, real is the target", rows["/la"]["src"] == os.path.join(d.dir, "la") and
          rows["/la"].get("real") == a, rows["/la"])
    check("real: overlay: real is an array beside lower, each layer resolved", rows["/ov"].get("real") == [a, b] and
          rows["/ov"]["lower"] == ov["lower"], rows["/ov"])
    r = d.ctl("mount w %s /late" % os.path.join(d.dir, "lb"))
    rows = {j["dst"]: j for j in json.loads(d.fact("w", "ns.json"))}
    check("real: ctl mount via a symlink: the new row has real", r == (0, "done", "-") and rows.get("/late", {}).get("real") == b and
          rows["/late"]["by"] == "mount", (r, rows.get("/late")))
    check("real: rows that were there keep their real after the table is measured again", rows["/la"].get("real") == a)
    d.stop()


# ---------------------------------------------------------------- irestart（init 重起前殺掉舊 init 的 cgroup，使用者 11-26 定）

def t_irestart():
    d = Daemon("irestart", ["iorphan", "/out"])
    if not check("irestart: daemon up", d.pid, d.err()):
        return
    cg = d.status().get("cgroup", "off")
    if cg.startswith("off"):
        check("irestart: (skip) %s" % cg, True)
        d.stop()
        return
    ok = wait_for(lambda: d.status().get("init_restarts") == "1" and started(d, "main", 0.1) and init_file(d, 0.1), 10)
    check("irestart: the first init left a child and exited; init was restarted once", ok, d.status())
    child = int(read(os.path.join(d.dir, "iorphan.child")))
    new_ns = int(re.search(r"ns: (\d+)", d.fact("main", "pid")).group(1))
    check("irestart: ... the child the old init left is gone (killed with the old cgroup)",
          new_ns != child and wait_for(lambda: ns_to_host(child, "iorphan") is None, 3), (child, new_ns))
    check("irestart: ... the daemon logged cgroup.kill of the old init's cgroup", "wrote cgroup.kill of the old init's cgroup p-main-1" in d.err(),
          d.err()[-500:])
    check("irestart: ... the old cgroup folder is removed, the new init has its own",
          wait_for(lambda: not os.path.exists(os.path.join(cg, "p-main-1")), 3) and os.readlink(d.root + "/procs/main/cgroup").endswith("p-main-2"))
    d.stop()

    # restart-init 也一樣（到上限 stay 時死掉的 init 留在表上，它的孩子還在；restart-init 先清掉）
    d = Daemon("irestart-rinit", ["iorphan", "/out"], "--restart-limit", "0", "--on-restart-limit", "stay")
    gone_ = wait_for(lambda: d.pid and d.status().get("init_state", "").startswith("gone"), 10)
    child = int(read(os.path.join(d.dir, "iorphan.child"))) if gone_ else 0
    hchild = ns_to_host(child, "iorphan") if child else None
    check("irestart: restart limit 0 + stay: init gone, its child still running", gone_ and hchild and not gone(hchild), (d.status() if d.pid else d.err()))
    r = d.ctl("restart-init")
    check("irestart: restart-init -> done, the old init's child is killed first", r == (0, "done", "-") and hchild and
          wait_for(lambda: gone(hchild), 3), r)
    d.stop()

    d = Daemon("irestart-off", ["iorphan", "/out"], "--cgroup", "off")
    ok = wait_for(lambda: d.pid and d.status().get("init_restarts") == "1" and started(d, "main", 0.1), 10)
    child = int(read(os.path.join(d.dir, "iorphan.child"))) if ok else 0
    hchild = ns_to_host(child, "iorphan") if child else None
    check("irestart: --cgroup off: init restarted, but the child the old init left keeps running (nothing to kill it by)",
          ok and hchild and not gone(hchild), hchild)
    d.stop()
    check("irestart: --cgroup off: ... it goes with the daemon", hchild and wait_for(lambda: gone(hchild), 3))


# ---------------------------------------------------------------- slave（daemon 握著的那一層跟著外面的掛卸走，天空不跟，使用者 11-26 定）

def t_slave():
    if not shutil.which("unshare"):
        check("slave: (skip) no unshare", True)
        return
    dd = os.path.join(TMP, "slave")
    os.makedirs(os.path.join(dd, "sl", "m"))
    ns = base_ns(dd) + [bind(os.path.join(dd, "sl"), "/sl")]
    # 外面＝unshare -Urm --propagation shared 出來的那一層（一般使用者在真的外面掛不了 tmpfs）
    d = Daemon("slave", init_extra={"ns": ns}, stdin=subprocess.PIPE,
               cmd=lambda k: ["unshare", "-Urm", "--propagation", "shared", sys.executable, os.path.join(TOYS, "toys.py"), "outer",
                              BIN, "--cgroup", "off", "--subuid", "off", "--init", k])
    if not check("slave: daemon up inside unshare -Urm --propagation shared", d.pid and init_up(d), d.err()):
        return

    def outer(cmd):
        d.p.stdin.write((cmd + "\n").encode())
        d.p.stdin.flush()
        return d._line(10)
    m = os.path.join(dd, "sl", "m")
    check("slave: before: init's /sl/m is empty", d.ask("/sl/m") == "ok", d.ask("/sl/m"))
    a = outer("mount " + m)
    check("slave: the outside mounts a new tmpfs at sl/m (with a file hello)", a == "ok", a)
    r = d.ctl("start " + config(dd, "after", ["probe", "/out", "after", "/m", "/m/hello"], ns=base_ns(dd) + [bind(m, "/m")]))
    got = results(d, "after")
    check("slave: a proc started afterwards with bind sl/m sees the new tmpfs (the daemon's layer got the mount)",
          r == (0, "done", "-") and got.get("/m") == "ok hello" and got.get("/m/hello") == "ok hi|", (r, got))
    check("slave: init's ns did not change behind its back (/sl/m still empty)", d.ask("/sl/m") == "ok", d.ask("/sl/m"))
    r = d.ctl("mount main %s /late" % m)
    check("slave: ctl mount of sl/m into init takes the new tmpfs", r == (0, "done", "-") and d.ask("/late") == "ok hello", r)
    a = outer("umount " + m)
    check("slave: the outside unmounts it", a == "ok", a)
    r = d.ctl("start " + config(dd, "after2", ["probe", "/out", "after2", "/m"], ns=base_ns(dd) + [bind(m, "/m")]))
    got = results(d, "after2")
    check("slave: a proc started after the unmount sees the empty folder (the daemon's layer followed the unmount)",
          r == (0, "done", "-") and got.get("/m") == "ok", (r, got))
    check("slave: what is already in a ns stays (init's /late still has hello)", d.ask("/late") == "ok hello", d.ask("/late"))
    mi = read("/proc/%d/mountinfo" % d.hostpid("main"))
    check("slave: mounts in init's ns are private (no shared:/master: tags in its mountinfo)",
          "shared:" not in mi and "master:" not in mi, [l for l in mi.splitlines() if "shared:" in l or "master:" in l][:3])
    d.p.stdin.close()
    try:
        rc = d.p.wait(10)
    except subprocess.TimeoutExpired:
        rc = None
    check("slave: closing stdin stops the daemon (exit 0)", rc == 0, rc)


# ---------------------------------------------------------------- notmp（外面沒有 /tmp 也起得來，審查小事 7）

def t_notmp():
    if not shutil.which("unshare"):
        check("notmp: (skip) no unshare", True)
        return
    dd = os.path.join(TMP, "notmp")
    root = os.path.join(TMP, "notmp-root")
    os.makedirs(dd)
    os.makedirs(root)
    inner = [bind("/usr", "/usr"), bind("/etc", "/etc"), symlink("usr/bin", "/bin"), symlink("usr/lib", "/lib"),
             symlink("usr/lib64", "/lib64"), ent("dev", "/dev"), ent("proc", "/proc"), ent("tmpfs", "/tmp"),
             bind("/toys", "/toys"), bind("/w", "/out", True)]
    binds = ",".join(["/usr=/usr", "/etc=/etc", "/dev=/dev", "/proc=/proc", TOYS + "=/toys", dd + "=/w",
                      os.path.dirname(BIN) + "=/aosd"])
    d = Daemon("notmp", init_extra={"ns": inner},
               cmd=lambda k: ["unshare", "-Urm", sys.executable, os.path.join(TOYS, "toys.py"), "notmp", root, binds,
                              "/aosd/aos-daemon", "--cgroup", "off", "--subuid", "off", "--init", "/w/main.json"])
    if not check("notmp: daemon up in a root with no /tmp", d.pid and init_up(d), d.err()):
        return
    check("notmp: ... the launcher's root really has no /tmp", not os.path.lexists("/proc/%d/root/tmp" % d.p.pid) and
          os.path.exists("/proc/%d/root/usr" % d.p.pid))
    check("notmp: ... the daemon's small world is as usual", sorted(os.listdir("/proc/%d/root" % d.pid)) == ["aos"],
          os.listdir("/proc/%d/root" % d.pid))
    c = config(dd, "w", ["sleep"], ns=inner)
    r = d.ctl("start /w/w.json")
    check("notmp: start a proc", r == (0, "done", "-") and d.fact("w", "ns_check") == "ok\n", (r, c))
    check("notmp: SIGTERM -> exit 0", d.stop() == 0)


# ---------------------------------------------------------------- killgrp（kill 送給整個 cgroup／行程組，使用者 11-26 定）

def t_killgrp():
    d = Daemon("killgrp")
    if not check("killgrp: daemon up", d.pid and started(d, "main"), d.err()):
        return
    cg_on = not d.status().get("cgroup", "off").startswith("off")

    def fam(name, how):
        d.ctl("start " + config(d.dir, name, ["family", "/out", name, how]))
        f = os.path.join(d.dir, name + ".child")
        wait_for(lambda: os.path.exists(f) and read(f), 5)
        return d.hostpid(name), ns_to_host(int(read(f)), "family")

    if cg_on:
        for name, how, sig in (("same", "same", "TERM"), ("ss", "setsid", "TERM"), ("sk", "setsid", "KILL")):
            par, ch = fam(name, how)
            r = d.ctl("kill %s %s" % (name, sig))
            check("killgrp: cgroup: kill %s %s (child %s) -> done, the proc and its child both go" % (name, sig, how),
                  r == (0, "done", "-") and ch and wait_for(lambda: gone(par) and gone(ch), 3), (r, par, ch))
            want = "signal 9 SIGKILL\n" if sig == "KILL" else "signal 15 SIGTERM\n"
            check("killgrp: ... exit records %s" % want.strip(), wait_for(lambda: d.fact(name, "exit") == want, 3), d.fact(name, "exit"))
        check("killgrp: KILL went through cgroup.kill (no fallback logged)", "sending SIGKILL one by one" not in d.err())
    else:
        check("killgrp: (skip cgroup part) cgroup off", True)
    d.stop()

    d = Daemon("killgrp-off", None, "--cgroup", "off")
    if not check("killgrp: --cgroup off: daemon up", d.pid and started(d, "main"), d.err()):
        return
    par, ch = fam("same", "same")
    r = d.ctl("kill same TERM")
    check("killgrp: --cgroup off: kill goes to the process group: the child in it goes too",
          r == (0, "done", "-") and ch and wait_for(lambda: gone(par) and gone(ch), 3), (r, par, ch))
    par, ch = fam("ss", "setsid")
    r = d.ctl("kill ss TERM")
    check("killgrp: --cgroup off: a child that left with setsid is not reached (only the proc goes)",
          r == (0, "done", "-") and ch and wait_for(lambda: gone(par), 3) and not gone(ch), (r, par, ch))
    d.stop()
    check("killgrp: --cgroup off: ... it goes with the daemon", ch and wait_for(lambda: gone(ch), 3))


# ---------------------------------------------------------------- tsize（tmpfs 與根的 size，使用者 11-26 定）

def t_tsize():
    d = Daemon("tsize")
    if not check("tsize: daemon up", d.pid and started(d, "main"), d.err()):
        return
    small = dict(ent("tmpfs", "/small"), size="1m")
    r = d.ctl("start " + config(d.dir, "ts", ["probe", "/out", "ts", "statvfs:/small", "fill:/small/ok:100000", "fill:/small/big:2000000",
                                              "statvfs:/", "statvfs:/tmp"], ns=base_ns(d.dir) + [small], root_size="2m"))
    got = results(d, "ts")
    check("tsize: start with a 1m tmpfs and root_size 2m -> done", r == (0, "done", "-"), r)
    check("tsize: the 1m tmpfs is 1 MiB", got.get("statvfs:/small") == "ok %d" % (1 << 20), got)
    check("tsize: writing 2 MB into it fails ENOSPC, 100 kB fits", got.get("fill:/small/big:2000000") == "err ENOSPC" and
          got.get("fill:/small/ok:100000") == "ok", got)
    check("tsize: the root is 2 MiB", got.get("statvfs:/") == "ok %d" % (2 << 20), got)
    check("tsize: a tmpfs without size is not limited by us (bigger than 2 MiB)",
          int((got.get("statvfs:/tmp") or "ok 0").split()[1]) > (2 << 20), got)
    rows = {j["dst"]: j for j in json.loads(d.fact("ts", "ns.json"))}
    check("tsize: ns.json has size on the root and on /small, none on /tmp", rows["/"].get("size") == "2m" and
          rows["/small"].get("size") == "1m" and "size" not in rows["/tmp"], (rows["/"], rows["/small"], rows["/tmp"]))
    r = d.ctl("start " + config(d.dir, "tb", ["probe", "/out", "tb", "statvfs:/small"], ns=base_ns(d.dir) + [dict(ent("tmpfs", "/small"), size=1 << 20)]))
    check("tsize: size as a number of bytes works", r == (0, "done", "-") and results(d, "tb").get("statvfs:/small") == "ok %d" % (1 << 20) and
          {j["dst"]: j for j in json.loads(d.fact("tb", "ns.json"))}["/small"].get("size") == str(1 << 20), r)
    bad = [("size 0", {"size": 0}), ("size \"0k\"", {"size": "0k"}), ("size \"1x\"", {"size": "1x"}), ("size \"1.5m\"", {"size": "1.5m"}),
           ("size -5", {"size": -5}), ("size true", {"size": True}), ("size \"\"", {"size": ""})]
    for i, (what, extra) in enumerate(bad):
        r = d.ctl("start " + config(d.dir, "tbad%d" % i, ["sleep"], ns=base_ns(d.dir) + [dict(ent("tmpfs", "/small"), **extra)]))
        check("tsize: tmpfs %s -> EIO ConfigBad" % what, r[0] == errno.EIO and (r[2] or "").startswith("ConfigBad") and "size" in r[2], r)
    r = d.ctl("start " + config(d.dir, "tbind", ["sleep"], ns=base_ns(d.dir) + [dict(bind("/usr", "/u"), size="1m")]))
    check("tsize: size on a bind entry -> EIO ConfigBad unknown key", r[0] == errno.EIO and "unknown key \"size\"" in (r[2] or ""), r)
    r = d.ctl("start " + config(d.dir, "troot", ["sleep"], root_size="lots"))
    check("tsize: root_size \"lots\" -> EIO ConfigBad", r[0] == errno.EIO and "root_size" in (r[2] or ""), r)
    d.stop()


# ---------------------------------------------------------------- jdepth（1 號不解太深的 json，審查小事 14）

def t_jdepth():
    d = Daemon("jdepth")
    if not check("jdepth: daemon up", d.pid and started(d, "main"), d.err()):
        return
    deep = os.path.join(d.dir, "deep.json")
    write_json(deep, '{"name": "deep", "argv": ["/bin/true"], "ns": ' + "[" * 200000 + "]" * 200000 + "}")
    r = d.ctl("start " + deep)
    check("jdepth: a config nested 200000 deep -> EIO ConfigBad nested deeper than 64", r[0] == errno.EIO and
          (r[2] or "").startswith("ConfigBad nested deeper than 64"), r)
    check("jdepth: ... and the daemon is still there", d.status().get("pid_ns") == "1" and d.p.poll() is None)
    ok = os.path.join(d.dir, "ok.json")
    write_json(ok, {"name": "okdeep", "argv": ["/usr/bin/python3", "/toys/toys.py", "sleep"], "ns": base_ns(d.dir),
                    "env": {"X": "[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[["}})
    r = d.ctl("start " + ok)
    check("jdepth: brackets inside strings do not count", r == (0, "done", "-"), r)
    lst = write_json(os.path.join(d.dir, "deep-list.json"), '{"default": "allow", "deny": ' + "[" * 100 + "]" * 100 + "}")
    r = d.ctl("start " + config(d.dir, "sdeep", ["sleep"], locks={"seccomp": lst}))
    check("jdepth: a seccomp list nested 100 deep -> EIO ConfigBad", r[0] == errno.EIO and "nested deeper" in (r[2] or ""), r)
    d.stop()
    d = Daemon("jdepth-init", cmd=lambda k: [BIN, "--init", write_json(os.path.join(TMP, "jdepth-init", "deep-init.json"),
                                                                      '{"name": "main", "argv": ["/x"], "ns": ' + "[" * 100 + "]" * 100 + "}")])
    rc = d.p.wait(10)
    check("jdepth: init config nested 100 deep -> exit 2 and says why", rc == 2 and "nested deeper" in d.err(), (rc, d.err()[-300:]))


# ---------------------------------------------------------------- inpack（start -in：在另一隻的包裡起，使用者 11-29 第 5 題甲）

def cg_of(hp):
    """外面看到的那隻的 cgroup 路徑（/proc/<PID>/cgroup 的 0:: 那行）。"""
    for l in read("/proc/%d/cgroup" % hp).splitlines():
        if l.startswith("0::"):
            return l[3:]
    return ""


def kid(d, name, toy, ns=(), **extra):
    """在包裡起的那隻的設定（ns 只寫它自己加的，路徑是 parent 天空裡的；不套 base_ns）。"""
    c = {"name": name, "argv": ["/usr/bin/python3", "/toys/toys.py"] + toy, "ns": list(ns)}
    c.update(extra)
    return write_json(os.path.join(d.dir, name + ".json"), c)


def dead(d, name, timeout=5):
    return wait_for(lambda: d.fact(name, "state") == "dead\n", timeout)


def free_port():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def t_inpack():
    d = Daemon("inpack")
    if not check("inpack: daemon up", d.pid and started(d, "main"), d.err()):
        return
    cg = d.status().get("cgroup", "off")
    cg_on = not cg.startswith("off")
    ctrls = read(os.path.join(cg, "cgroup.subtree_control")).split() if cg_on else []
    share = os.path.join(d.dir, "share")
    os.makedirs(share + "/sub")
    write_json(share + "/hello", "hi")
    write_json(share + "/sub/deep", "deep")
    port = free_port()
    lim = {"pids.max": "12"} if "pids" in ctrls else {}
    r = d.ctl("start " + config(d.dir, "pa", ["listen", "/out", "pa", str(port)], ns=base_ns(d.dir) + [bind(share, "/share"), bind(share + "/hello", "/hi")],
                                locks={"cgroup": lim}))
    if not check("inpack: parent pa started", r == (0, "done", "-") and wait_for(lambda: os.path.exists(os.path.join(d.dir, "pa.listen")), 5), r):
        d.stop()
        return
    pa = d.hostpid("pa")
    r = d.ctl("start -in pa " + kid(d, "c1", ["probe", "/out", "c1", "/share/hello", "/x/deep", "/out/pa.listen", "/hi", "/hi2", "/tmp"],
                                     [bind("/share/sub", "/x"), bind("/hi", "/hi2")]))
    got = results(d, "c1")
    check("inpack: start -in pa -> done", r == (0, "done", "-"), r)
    check("inpack: the child sees the parent's binds (ro /share, rw /out) and its own bind given as a path in the parent's ns",
          got.get("/share/hello") == "ok hi" and got.get("/x/deep") == "ok deep" and got.get("/out/pa.listen", "").startswith("ok"), got)
    check("inpack: the parent's tmpfs comes back fresh and empty", got.get("/tmp") == "ok", got)
    check("inpack: a file bind of the parent is replayed, and a child bind of it works", got.get("/hi") == "ok hi" and got.get("/hi2") == "ok hi", got)
    c1 = d.hostpid("c1")
    check("inpack: procs/c1/parent says pa", d.fact("c1", "parent") == "pa\n")
    check("inpack: locks say inside pa", "inside: pa (" in d.fact("c1", "locks"), d.fact("c1", "locks"))
    check("inpack: ns_check ok", d.fact("c1", "ns_check") == "ok\n", d.fact("c1", "ns_check"))
    nj = json.loads(d.fact("c1", "ns.json"))
    check("inpack: ns.json marks the replayed rows by parent", any(j.get("by") == "parent" and j["dst"] == "/share" for j in nj) and
          any(j.get("by") == "start" and j["dst"] == "/x" and j.get("src") == share + "/sub" for j in nj), nj)
    check("inpack: same network namespace as the parent", os.readlink("/proc/%d/ns/net" % c1) == os.readlink("/proc/%d/ns/net" % pa))
    top = ""
    if cg_on:
        pcg = cg_of(pa)
        top = pcg[:-len("/self")]
        check("inpack: parent's processes are in its folder's self/", pcg.endswith("/self") and top.split("/")[-1].startswith("p-pa-"), pcg)
        ccg = cg_of(c1)
        check("inpack: child's cgroup is under the parent's (P/p-c1-N/self)", re.fullmatch(re.escape(top) + r"/p-c1-\d+/self", ccg), (pcg, ccg))
        link = os.readlink(d.root + "/procs/c1/cgroup")
        check("inpack: procs/c1/cgroup points under the parent's folder", re.fullmatch(r"\.\./\.\./\.\./cgroup/p-pa-\d+/p-c1-\d+", link), link)
    d.ctl("start -in pa " + kid(d, "c2", ["net", "/out", "c2", str(port)]))
    got = results(d, "c2")
    check("inpack: the child reaches the parent's listener on 127.0.0.1 (shared netns)", got.get("host") == "ok" and got.get("ifaces") == "lo", got)
    mine = seccomp_filters()[1]
    d.ctl("start -in pa " + kid(d, "c3", ["sys", "/out", "c3", "kcmp", "getpid"], locks={"seccomp": "off"}))
    got = results(d, "c3")
    check("inpack: seccomp off in the child: a call the parent's builtin list blocks is still EPERM",
          got.get("kcmp") == "err EPERM" and got.get("getpid") == "ok", got)
    check("inpack: ... it carries the parent's filter (Seccomp_filters %d)" % (mine + 1), seccomp_filters(d.hostpid("c3"))[1] == mine + 1,
          seccomp_filters(d.hostpid("c3")))
    d.ctl("start -in pa " + kid(d, "c4", ["sleep"]))
    check("inpack: with its own builtin list: parent's + own (Seccomp_filters %d)" % (mine + 2),
          started(d, "c4") and seccomp_filters(d.hostpid("c4"))[1] == mine + 2, seccomp_filters(d.hostpid("c4")))
    d.ctl("start -in c1 " + kid(d, "g1", ["probe", "/out", "g1", "/x/deep", "/share/hello"]))
    got = results(d, "g1")
    check("inpack: a grandchild (-in c1) sees c1's ns (its own bind and pa's)", got.get("/x/deep") == "ok deep" and got.get("/share/hello") == "ok hi", got)
    if cg_on:
        check("inpack: ... its cgroup is two levels under pa", re.fullmatch(re.escape(top) + r"/p-c1-\d+/p-g1-\d+/self", cg_of(d.hostpid("g1"))),
              cg_of(d.hostpid("g1")))
    if lim:
        d.ctl("start -in pa " + kid(d, "c6", ["forkn", "/out", "c6", "20"], locks={"cgroup": {"pids.max": "2"}}))
        got = results(d, "c6")
        check("inpack: the child's own tighter pids.max (2) applies: it forked 1", got.get("forked") == "1", got)
        d.ctl("kill c6 KILL")
        dead(d, "c6")
        d.ctl("start -in pa " + kid(d, "c5", ["forkn", "/out", "c5", "20"]))
        got = results(d, "c5")
        cur = read(os.path.join(cg, top.split("/")[-1], "pids.current")).strip()
        check("inpack: the parent's pids.max (12) caps parent and children together (forked %s, pids.current %s)" % (got.get("forked"), cur),
              got.get("forked", "20").isdigit() and int(got.get("forked", "20")) < 20 and cur == "12", (got, cur))
        d.ctl("kill c5 KILL")
        dead(d, "c5")
    # 拒的
    bads = [("src outside the parent's binds", [bind("/var", "/v")], {}, "root tmpfs"),
            ("src on the parent's tmpfs", [bind("/tmp", "/t2")], {}, "tmpfs at /tmp"),
            ("rw over the parent's read-only bind", [bind("/share", "/s", True)], {}, "read-only"),
            ("overlay lower on the parent's proc", [{"type": "overlay", "lower": ["/share", "/proc/self"], "dst": "/o"}], {}, "proc at /proc"),
            ("net host under a net none parent", [], {"net": "host"}, "net host")]
    for i, (what, ns, extra, word) in enumerate(bads):
        r = d.ctl("start -in pa " + kid(d, "b%d" % i, ["sleep"], ns, **extra))
        check("inpack: %s -> EIO ConfigBad" % what, r[0] == errno.EIO and (r[2] or "").startswith("ConfigBad") and word in r[2], r)
    # parent 在自己可寫的夾裡放一個指到外面的 symlink（這裡從外面放，效果一樣）：child 經它拿 bind 來源或 overlay 的一層都出不去
    os.symlink("/etc", os.path.join(d.dir, "esc"))
    for i, ns in enumerate([[bind("/out/esc", "/e")], [{"type": "overlay", "lower": ["/out/esc", "/share"], "dst": "/o"}]]):
        r = d.ctl("start -in pa " + kid(d, "s%d" % i, ["sleep"], ns))
        check("inpack: %s through a symlink in the parent's rw bind that leads out -> EIO StartFailed (a symlink is on the way)" %
              ("bind src", "overlay lower")[i], r[0] == errno.EIO and "StartFailed" in (r[2] or "") and "a symlink is on the way" in r[2], r)
    check("inpack: rejected ones left nothing in procs/", not any(n[0] in "bs" for n in os.listdir(d.root + "/procs")), os.listdir(d.root + "/procs"))
    if d.status().get("subuid", "none") != "none":
        d.ctl("start " + config(d.dir, "pu", ["sleep"], uid=1))
        r = d.ctl("start -in pu " + kid(d, "bu", ["sleep"], uid=0))
        check("inpack: uid 0 child under a uid-1 parent -> EIO ConfigBad", r[0] == errno.EIO and "ConfigBad uid 0" in (r[2] or ""), r)
        r = d.ctl("start -in pu " + kid(d, "cu", ["sleep"], uid=1))
        check("inpack: same uid under it -> done", r == (0, "done", "-"), r)
        r = d.ctl("start -in pa " + kid(d, "c9", ["sleep"], uid=2))
        check("inpack: any uid under a uid-0 parent -> done", r == (0, "done", "-"), r)
    else:
        check("inpack: (skip uid cases) no subuid", True)
    r1, r2, r3 = d.ctl("start -in nosuch " + kid(d, "x1", ["sleep"])), d.ctl("start -in pa"), d.ctl("start -x pa " + kid(d, "x1", ["sleep"]))
    check("inpack: unknown parent -> EINVAL ProcUnknown", r1[0] == errno.EINVAL and (r1[2] or "").startswith("ProcUnknown nosuch"), r1)
    check("inpack: bad usage -> EINVAL ArgumentsBad", r2[0] == errno.EINVAL and r3[0] == errno.EINVAL and
          (r2[2] or "").startswith("ArgumentsBad") and (r3[2] or "").startswith("ArgumentsBad"), (r2, r3))
    # init 的包：沒有 daemon 的目錄、沒有 cgroup 夾；init 自己經 /aos/ctl 叫得到
    a = d.ask("ctl start -in main " + kid(d, "c7", ["probe", "/out", "c7", "/aos", "/cgroup", "env:AOS_ROOT", "/out/main.json"]))
    got = results(d, "c7")
    check("inpack: init asks through /aos/ctl: start -in main -> ok", a == "ok", a)
    check("inpack: a child of init has no /aos, no /cgroup, no AOS_ROOT (but init's other binds)",
          got.get("/aos") == "err ENOENT" and got.get("/cgroup") == "err ENOENT" and got.get("env:AOS_ROOT") == "err unset" and
          got.get("/out/main.json", "").startswith("ok"), got)
    check("inpack: ... its ns.json has no aos or cgroup row", not any(j["type"] in ("aos", "cgroup") for j in json.loads(d.fact("c7", "ns.json"))))
    # 殺 parent、parent 死
    d.ctl("start " + config(d.dir, "pk", ["sleep"]))
    d.ctl("start -in pk " + kid(d, "ck", ["sleep"]))
    ck = d.hostpid("ck")
    r = d.ctl("kill pk KILL")
    check("inpack: kill parent KILL -> the child dies too", r[1] == "done" and dead(d, "pk") and dead(d, "ck") and wait_for(lambda: gone(ck), 3), r)
    d.ctl("start " + config(d.dir, "pt", ["sleep"]))
    d.ctl("start -in pt " + kid(d, "ct", ["sleep"]))
    d.ctl("kill pt TERM")
    check("inpack: kill parent TERM -> TERM reaches the child too",
          dead(d, "pt") and dead(d, "ct") and d.fact("ct", "exit") == "signal 15 SIGTERM\n", d.fact("ct", "exit"))
    d.ctl("start " + config(d.dir, "p1", ["sleep"]))
    d.ctl("start -in p1 " + kid(d, "c1b", ["sleep"]))
    d.ctl("kill p1 USR1")
    check("inpack: kill parent USR1 -> only the parent gets it; the child dies with it (SIGKILL)",
          dead(d, "p1") and dead(d, "c1b") and d.fact("p1", "exit") == "signal 10 SIGUSR1\n" and d.fact("c1b", "exit") == "signal 9 SIGKILL\n",
          (d.fact("p1", "exit"), d.fact("c1b", "exit")))
    d.ctl("start " + config(d.dir, "pd", ["sleep"]))
    d.ctl("start -in pd " + kid(d, "cd", ["sleep"]))
    os.kill(d.hostpid("pd"), signal.SIGKILL)
    check("inpack: parent dies (killed from outside the daemon) -> the child is killed",
          dead(d, "pd") and dead(d, "cd") and d.fact("cd", "exit") == "signal 9 SIGKILL\n" and "killed the procs started inside it: cd" in d.err(),
          d.fact("cd", "exit"))
    r = d.ctl("start -in pd " + kid(d, "x2", ["sleep"]))
    check("inpack: dead parent -> EINVAL ProcDead", r[0] == errno.EINVAL and (r[2] or "").startswith("ProcDead pd"), r)
    # forget
    pkdir = os.readlink(d.root + "/procs/pk/cgroup").split("/")[-1] if cg_on else ""
    r = d.ctl("forget ct")
    check("inpack: forget the child alone -> done, the parent stays", r[1] == "done" and not os.path.lexists(d.root + "/procs/ct") and
          os.path.isdir(d.root + "/procs/pt"), r)
    r = d.ctl("forget pk")
    check("inpack: forget a dead parent -> done, its dead child goes with it", r[1] == "done" and not os.path.lexists(d.root + "/procs/ck") and
          not os.path.lexists(d.root + "/procs/pk"), r)
    if cg_on:
        check("inpack: ... the parent's folder (with the child's under it) is removed", not os.path.exists(os.path.join(cg, pkdir)), pkdir)
        d.ctl("start " + config(d.dir, "pf", ["sleep"]))
        d.ctl("start -in pf " + kid(d, "cf", ["orphan", "/out", "cf"]))
        dead(d, "cf")
        orph = wait_for(lambda: os.path.exists(os.path.join(d.dir, "cf.orphan")) and
                        ns_to_host(read(os.path.join(d.dir, "cf.orphan")).strip(), "orphan"), 5)
        os.kill(d.hostpid("pf"), signal.SIGKILL)
        dead(d, "pf")
        r = d.ctl("forget pf")
        check("inpack: forget a parent whose child left a process -> EIO CgroupNotEmpty", r[0] == errno.EIO and
              (r[2] or "").startswith("CgroupNotEmpty") and orph and not gone(orph), (r, orph))
        r = d.ctl("forget -k pf")
        check("inpack: forget -k -> done, both gone, the leftover killed", r[1] == "done" and not os.path.lexists(d.root + "/procs/cf") and
              not os.path.lexists(d.root + "/procs/pf") and orph and wait_for(lambda: gone(orph), 3), r)
    check("inpack: SIGTERM -> daemon exits 0", d.stop() == 0, d.err()[-500:])
    if cg_on:
        check("inpack: no cgroup folders left (scope removed)", wait_for(lambda: not os.path.exists(cg), 5), cg)
    d = Daemon("inpack-off", None, "--cgroup", "off")
    if check("inpack: --cgroup off: daemon up", d.pid and started(d, "main"), d.err()):
        d.ctl("start " + config(d.dir, "po", ["sleep"]))
        r = d.ctl("start -in po " + kid(d, "co", ["sleep"]))
        check("inpack: --cgroup off: start -in works", r == (0, "done", "-"), r)
        d.ctl("kill po TERM")
        check("inpack: --cgroup off: kill parent TERM reaches the child (its process group)",
              dead(d, "po") and dead(d, "co") and d.fact("co", "exit") == "signal 15 SIGTERM\n", d.fact("co", "exit"))
        d.stop()


# ---------------------------------------------------------------- inpacksec（start -in 的審查發現 1～6：child 拿不到 parent 自己沒有的）

def t_inpacksec():
    d = Daemon("inpacksec")
    if not check("inpacksec: daemon up", d.pid and started(d, "main"), d.err()):
        return
    proj, other = os.path.join(host_dir("inpacksec"), "proj"), os.path.join(host_dir("inpacksec"), "other")
    write_json(proj + "/.git/secret", "s")
    write_json(proj + "/a/s/hidden", "h")
    write_json(proj + "/b/s/hidden", "h")
    write_json(proj + "/sub/p", "p")
    write_json(other + "/sub/f", "o")
    # parent：/work 可寫，.git 唯讀蓋上，/work/a/s、/work/b/s 用 tmpfs 遮住；/m/sub 先掛 other（可寫），再用唯讀的 proj 蓋住整個 /m。
    # 11-29 M-1 乙之後遮罩要在可寫掛載的第一層：/work/a、/work/b 各自是可寫的 bind（照錯誤訊息的改法），遮罩在它們的第一層
    ns = base_ns(d.dir) + [bind(proj, "/work", True), bind(proj + "/.git", "/work/.git"), bind(proj + "/a", "/work/a", True),
                           ent("tmpfs", "/work/a/s"), bind(proj + "/b", "/work/b", True), ent("tmpfs", "/work/b/s"),
                           bind(other + "/sub", "/m/sub", True), bind(proj, "/m")]
    r = d.ctl("start " + config(d.dir, "pa", ["probe", "/out", "pa", "/work/.git/secret", "/work/a/s", "/m/sub"], ns=ns))
    got = results(d, "pa")
    if not check("inpacksec: parent pa started (its .git read-only, a/s masked, /m/sub is proj's, not other's)",
                 r == (0, "done", "-") and got.get("/work/.git/secret") == "ok s" and got.get("/work/a/s") == "ok " and
                 got.get("/m/sub") == "ok p", (r, got)):
        d.stop()
        return
    # 1. 子掛載：child 拿 parent 的 /work（可寫）當來源，底下 parent 唯讀的 .git、遮住的 a/s 要照樣在
    r = d.ctl("start -in pa " + kid(d, "f1", ["probe", "/out", "f1", "put:/w2/.git/pwn=1", "/w2/a/s/hidden", "/w3/s/hidden"],
                                     [bind("/work", "/w2", True), bind("/work/a", "/w3")]))
    got = results(d, "f1")
    check("inpacksec: 1. bind src /work rw: the parent's read-only .git under it stays read-only (EROFS)",
          r == (0, "done", "-") and got.get("put:/w2/.git/pwn=1") == "err EROFS" and not os.path.exists(proj + "/.git/pwn"), (r, got))
    check("inpacksec: 1. ... the parent's tmpfs mask under it stays (a/s/hidden not readable via /w2 or /w3)",
          got.get("/w2/a/s/hidden") == "err ENOENT" and got.get("/w3/s/hidden") == "err ENOENT", got)
    # 2. symlink：parent 在可寫的 /work 放一個相對 symlink 指到 .git；child 經它拿可寫的 bind
    os.symlink(".git", proj + "/lnk")
    r = d.ctl("start -in pa " + kid(d, "f2", ["probe", "/out", "f2", "put:/o/pwn=1"], [bind("/work/lnk", "/o", True)]))
    got = results(d, "f2", 3)
    check("inpacksec: 2. bind src through a symlink in the parent's rw bind (to its read-only .git) -> refused, nothing written",
          r[0] == errno.EIO and not os.path.exists(proj + "/.git/pwn"), (r, got))
    # 3. 改名：parent 把 a 改名成 a2（遮罩跟著 dentry 走到 a2/s），再建一個空的 a/s 當誘餌；child 照 parent 的天空起
    os.rename(proj + "/b", proj + "/b2")
    os.makedirs(proj + "/b/s")
    r = d.ctl("start -in pa " + kid(d, "f3", ["probe", "/out", "f3", "/work/b2/s/hidden", "/work/b2/s"]))
    got = results(d, "f3")
    check("inpacksec: 3. parent renamed its masked dir (b -> b2): the mask follows it in the child (b2/s/hidden not readable)",
          r == (0, "done", "-") and got.get("/work/b2/s/hidden") == "err ENOENT", (r, got))
    # 4. 順序：/m/sub（other，可寫）先掛、/m（proj，唯讀）後掛蓋住它；child 要 /m/sub rw
    r = d.ctl("start -in pa " + kid(d, "f4", ["probe", "/out", "f4", "put:/x/pwn=1"], [bind("/m/sub", "/x", True)]))
    got = results(d, "f4", 3)
    check("inpacksec: 4. rw bind of a path whose top mount in the parent is read-only (an earlier, deeper rw bind is hidden) -> refused",
          r[0] == errno.EIO and not os.path.exists(other + "/sub/pwn"), (r, got))
    # 1. overlay 看不到下層夾底下的掛載：下層所在的掛載底下有別的掛載（parent 的唯讀 .git、遮罩）就不收
    r = d.ctl("start -in pa " + kid(d, "f1o", ["sleep"], [{"type": "overlay", "lower": ["/work/a", "/toys"], "dst": "/o"}]))
    check("inpacksec: 1. overlay lower on a parent mount that has mounts below it (the mask at a/s) -> refused",
          r[0] == errno.EIO and "bind it instead" in (r[2] or ""), r)
    # 6. stdout／stderr：child 的是 parent 天空裡的路徑；parent 天空外面（這裡是 parent 沒有的路徑）的不會被建出來
    outside = os.path.join(d.dir, "outside.log")
    r = d.ctl("start -in pa " + kid(d, "f6", ["sleep"], stdout=outside))
    check("inpacksec: 6. stdout path outside the parent's ns -> refused, the file is not created",
          r[0] == errno.EIO and not os.path.exists(outside), r)
    r = d.ctl("start -in pa " + kid(d, "f6b", ["sleep"], stdout="/out/f6b.log"))
    check("inpacksec: 6. stdout /out/f6b.log (a path in the parent's rw bind) -> done, lands in the parent's /out",
          r == (0, "done", "-") and os.path.exists(os.path.join(d.dir, "f6b.log")), r)
    r = d.ctl("start -in pa " + kid(d, "f6c", ["sleep"], stderr="/work/.git/err.log"))
    check("inpacksec: 6. stderr in the parent's read-only .git -> refused", r[0] == errno.EIO and not os.path.exists(proj + "/.git/err.log"), r)
    # 6. parent 沒有的 proc、dev
    d.ctl("start " + config(d.dir, "pn", ["sleep"], ns=[bind("/usr", "/usr"), symlink("usr/bin", "/bin"), symlink("usr/lib", "/lib"),
                                                          symlink("usr/lib64", "/lib64"), bind(TOYS, "/toys")]))
    for kind in ("proc", "dev"):
        r = d.ctl("start -in pn " + kid(d, "f6" + kind, ["sleep"], [ent(kind, "/" + kind)]))
        check("inpacksec: 6. %s in a child of a parent without one -> EIO ConfigBad" % kind,
              r[0] == errno.EIO and (r[2] or "").startswith("ConfigBad"), r)
    r = d.ctl("start -in pn " + kid(d, "f6t", ["sleep"], [ent("tmpfs", "/t")]))
    check("inpacksec: 6. a tmpfs in a child of a parent without one -> done (a fresh empty tmpfs gives no file of anyone)",
          r == (0, "done", "-"), r)
    inpacksec_review2(d, proj)
    check("inpacksec: SIGTERM -> daemon exits 0", d.stop() == 0, d.err()[-500:])
    # 5. 外面在 parent 起來之後才掛的（daemon 握著的那一層是 slave、會收到；parent 的天空是 private、收不到）：child 也不能看到
    if not shutil.which("unshare"):
        check("inpacksec: 5. (skip) no unshare", True)
        return
    dd = os.path.join(TMP, "inpacksec5")
    os.makedirs(os.path.join(dd, "sl", "m"))
    d = Daemon("inpacksec5", stdin=subprocess.PIPE,
               cmd=lambda k: ["unshare", "-Urm", "--propagation", "shared", sys.executable, os.path.join(TOYS, "toys.py"), "outer",
                              BIN, "--cgroup", "off", "--subuid", "off", "--init", k])
    if not check("inpacksec: 5. daemon up inside unshare -Urm --propagation shared", d.pid and init_up(d), d.err()):
        return
    r = d.ctl("start " + config(dd, "pa", ["sleep"], ns=base_ns(dd) + [bind(os.path.join(dd, "sl"), "/sl")]))
    d.p.stdin.write(("mount " + os.path.join(dd, "sl", "m") + "\n").encode())
    d.p.stdin.flush()
    a = d._line(10)
    r2 = d.ctl("start -in pa " + kid(d, "f5", ["probe", "/out", "f5", "/sl/m", "/x"], [bind("/sl/m", "/x")]))
    got = results(d, "f5")
    check("inpacksec: 5. a mount the outside made after the parent started is not in the child (parent's /sl/m is empty)",
          r == (0, "done", "-") and a == "ok" and r2 == (0, "done", "-") and got.get("/sl/m") == "ok " and got.get("/x", "").strip() == "ok",
          (r, a, r2, got))
    d.p.stdin.close()
    try:
        rc = d.p.wait(10)
    except subprocess.TimeoutExpired:
        rc = None
    check("inpacksec: 5. closing stdin stops the daemon (exit 0)", rc == 0, rc)


def inpacksec_review2(d, proj):
    """第二次審查（審 2b1631ab6）的 N1～N4：parent 自己開 user namespace（再 chroot 到可寫的 bind）、stdout 是 FIFO、child 的掛載點
    路上有 parent 放的 symlink、掛載點建在 parent 寫不了的地方。pa 是 t_inpacksec 的那隻（uid 0，/work＝proj 可寫，/out 可寫）。"""
    # N3：parent 在可寫的 /out 放一個 FIFO 當 child 的 stdout（沒有人讀，照舊會卡在 open 直到 10 秒逾時）
    fifo = os.path.join(d.dir, "n3.fifo")
    os.mkfifo(fifo)
    t0 = time.monotonic()
    r = d.ctl("start -in pa " + kid(d, "n3", ["sleep"], stdout="/out/n3.fifo"))
    took = time.monotonic() - t0
    check("inpacksec: N3 stdout is a FIFO the parent planted in its rw bind -> refused at once (%.1f s, not the 10 s timeout): %s" % (took, r[2]),
          r[0] == errno.EIO and "StartFailed" in (r[2] or "") and "not a plain file" in (r[2] or "") and took < 5 and
          not os.path.exists(d.root + "/procs/n3"), (r, took))
    # N4：parent 在可寫的 /work 放 dl -> .；child 的 tmpfs 掛在 /work/dl/x（照舊會跟著 symlink 在外面的 proj 底下建 x）。
    # 11-29 M-1 乙之後 child 的掛載也要在可寫掛載的第一層，所以 symlink 指到 /work 自己（以前是 dl -> sub、真的路徑 /work/sub/x）
    os.symlink(".", proj + "/dl")
    r = d.ctl("start -in pa " + kid(d, "n4", ["sleep"], [ent("tmpfs", "/work/dl/x")]))
    check("inpacksec: N4 a child's mount point through a symlink the parent planted -> refused, nothing made outside (%s)" % r[2],
          r[0] == errno.EIO and "a symlink is on the way" in (r[2] or "") and not os.path.lexists(proj + "/x"), r)
    r = d.ctl("start -in pa " + kid(d, "n4ok", ["probe", "/out", "n4ok", "/work/x"], [ent("tmpfs", "/work/x")]))
    check("inpacksec: N4 ... the same mount point by its real path -> done (the parent, uid 0, may make it)",
          r == (0, "done", "-") and results(d, "n4ok").get("/work/x", "").strip() == "ok" and os.path.isdir(proj + "/x"), r)
    if d.status().get("subuid", "none") == "none":
        check("inpacksec: N1, N4 uid cases (skip) no subuid", True)
        return
    os.chmod(d.dir, 0o777)   # uid 1 的 parent 要寫 ready
    # N4：uid 1 的 parent，可寫的 bind 底下是外面使用者的夾（0755，uid 1 寫不了）；child 的掛載點照舊由 daemon 用自己的權限建
    nop, okw = os.path.join(host_dir("inpacksec"), "nopriv"), os.path.join(host_dir("inpacksec"), "okw")
    os.makedirs(nop)
    os.makedirs(okw)
    os.chmod(okw, 0o777)
    r = d.ctl("start " + config(d.dir, "pq", ["sleep"], ns=base_ns(d.dir) + [bind(nop, "/np", True), bind(okw, "/ok", True)], uid=1))
    r1 = d.ctl("start -in pq " + kid(d, "n4u", ["sleep"], [ent("tmpfs", "/np/made")], uid=1))
    check("inpacksec: N4 a uid-1 parent: a child's mount point in a folder uid 1 cannot write -> refused, not made by the daemon (%s)" % r1[2],
          r == (0, "done", "-") and r1[0] == errno.EIO and "Permission denied" in (r1[2] or "") and not os.path.exists(nop + "/made"), (r, r1))
    r1 = d.ctl("start -in pq " + kid(d, "n4s", ["sleep"], [symlink("/usr", "/np/lnk")], uid=1))
    check("inpacksec: N4 ... a child's symlink entry in that folder -> refused, not made by the daemon (%s)" % r1[2],
          r1[0] == errno.EIO and "Permission denied" in (r1[2] or "") and not os.path.lexists(nop + "/lnk"), r1)
    r1 = d.ctl("start -in pq " + kid(d, "n4v", ["sleep"], [ent("tmpfs", "/ok/made")], uid=1))
    check("inpacksec: N4 ... in a folder uid 1 can write -> done", r1 == (0, "done", "-") and os.path.isdir(okw + "/made"), r1)
    # N1：uid 1 的 parent 自己 unshare user namespace，chroot 到自己可寫的 /work2（底下 a/s 有遮罩、天空裡有 /proc）
    p2 = os.path.join(host_dir("inpacksec"), "proj2")
    write_json(p2 + "/a/s/hidden", "h")
    for root, dirs, files in os.walk(p2):
        os.chmod(root, 0o777)
    for name, where, what in [("pc", "/work2", "unshared its user namespace and chrooted into its rw bind"),
                              ("pu1", "-", "only unshared its user namespace")]:
        r = d.ctl("start " + config(d.dir, name, ["unshchroot", "/out", name, "0 1 1", where],
                                    ns=base_ns(d.dir) + [bind(p2, "/work2", True), bind(p2 + "/a", "/work2/a", True),
                                                         ent("tmpfs", "/work2/a/s")], uid=1,
                                    stderr=os.path.join(d.dir, name + ".err")))
        ready = wait_for(lambda: os.path.exists(os.path.join(d.dir, name + ".ready")), 8)
        if not check("inpacksec: N1 parent %s (uid 1) is up and %s" % (name, what), r == (0, "done", "-") and ready,
                     (r, wait_for(lambda: read(os.path.join(d.dir, name + ".err")), 1))):
            continue
        before = sorted(os.listdir(p2))
        r = d.ctl("start -in %s %s" % (name, kid(d, name + "k", ["probe", "/out", name + "k", "/a/s/hidden", "/work2/a/s/hidden", "/proc/1/root"],
                                                  [bind("/work2/a", "/x")], uid=1)))
        check("inpacksec: N1 start -in a parent that %s -> refused (%s)" % (what, r[2]),
              r[0] == errno.EIO and "user namespace that is not the daemon's" in (r[2] or "") and
              not os.path.exists(d.root + "/procs/%sk" % name), r)
        check("inpacksec: N1 ... nothing leaked or made: no result file, its rw bind unchanged",
              not os.path.exists(os.path.join(d.dir, name + "k.txt")) and sorted(os.listdir(p2)) == before, sorted(os.listdir(p2)))
        d.ctl("kill %s KILL" % name)
    # copy_skel 有上限：parent 的根那塊 tmpfs 裡條目太多就不抄（照舊會一個一個抄）
    many = [symlink("/usr", "/many/l%05d" % i) for i in range(4100)]
    r = d.ctl("start " + config(d.dir, "pbig", ["sleep"], ns=base_ns(d.dir) + many))
    r1 = d.ctl("start -in pbig " + kid(d, "bigk", ["sleep"]))
    check("inpacksec: a parent whose root holds more than 4096 entries -> start -in refused (%s)" % r1[2],
          r == (0, "done", "-") and r1[0] == errno.EIO and "more than 4096 entries" in (r1[2] or ""), (r, r1))


# ---------------------------------------------------------------- leftovers

# ---------------------------------------------------------------- ipc（每隻自己一份 IPC namespace，11-27 最小方案第 5 節第 8 條）

IPC_BASE = 0x41440000 + (os.getpid() % 4096) * 16   # 這次測試用的 SysV key（外面那份 +0..2、proc 的 +4..6、c 的 +8..10）
MQ_PREFIX = "/aosdtest-ipc-%d" % os.getpid()


def t_ipc():
    sys.path.insert(0, TOYS)
    import toys
    ko, ka, kc = IPC_BASE, IPC_BASE + 4, IPC_BASE + 8
    mo, ma, mc = MQ_PREFIX + "-out", MQ_PREFIX + "-a", MQ_PREFIX + "-c"
    outside = toys.ipc_objects(ko, mo)
    made = [toys.ipc_make(k, w, "marker-out") for k, w in outside]
    try:
        if not check("ipc: outside makes SysV shm, sem, msg and a POSIX mqueue (%s)" % " ".join(made),
                     made == ["ok"] * 4, made):
            return
        d = Daemon("ipc")
        if not check("ipc: daemon up", d.pid and init_up(d), d.err()):
            return
        myipc = os.readlink("/proc/self/ns/ipc")
        hp = {"main": d.hostpid("main")}
        check("ipc: init has its own ipc namespace", os.readlink("/proc/%d/ns/ipc" % hp["main"]) != myipc)
        check("ipc: init's locks say so", "\nipc: own ipc namespace" in d.fact("main", "locks"), d.fact("main", "locks"))
        check("ipc: init cannot see the outside's shm (%s)" % d.ask("ipc:shm:%d" % ko), d.ask("ipc:shm:%d" % ko) == "err ENOENT")
        check("ipc: init cannot see the outside's mqueue (%s)" % d.ask("ipc:mq:" + mo), d.ask("ipc:mq:" + mo) == "err ENOENT")
        probes_out = ["%s:%s" % kw for kw in outside]
        probes_a = ["%s:%s" % kw for kw in toys.ipc_objects(ka, ma)]
        for n in ("a", "b"):   # a、b 用同一組 key 與 mqueue 名字：各建各的（IPC_EXCL／O_EXCL 都成功＝看不到對方的）
            r = d.ctl("start " + config(d.dir, n, ["ipc", "/out", n, str(ka), ma] + probes_out))
            check("ipc: start %s" % n, r[0] == 0 and started(d, n), r)
            hp[n] = d.hostpid(n)
        ra, rb = results(d, "a"), results(d, "b")
        check("ipc: a makes shm, sem, msg, mqueue in its own namespace",
              [ra.get("make:" + k) for k in ("shm", "sem", "msg", "mq")] == ["ok"] * 4, ra)
        check("ipc: a reads back its own (shm marker-a, sem, msg marker-a, mqueue)",
              ra.get("own:shm") == "ok marker-a" and ra.get("own:sem") == "ok %d" % toys.sem_value("marker-a") and
              ra.get("own:msg") in ("ok marker-a", "ok") and ra.get("own:mq") == "ok", ra)
        for k, w in outside:
            check("ipc: a cannot see the outside's %s (%s)" % (k, ra.get("%s:%s" % (k, w))), ra.get("%s:%s" % (k, w)) == "err ENOENT", ra)
        check("ipc: a's /proc/sysvipc lists only its own three keys",
              ra.get("sysvipc") == ",".join(str(x) for x in (ka, ka + 1, ka + 2)), (ra.get("sysvipc"), ka))
        check("ipc: b (sibling) makes the same keys and mqueue name with EXCL: all ok, so a's are not visible to it",
              [rb.get("make:" + k) for k in ("shm", "sem", "msg", "mq")] == ["ok"] * 4, rb)
        check("ipc: b reads back marker-b, not marker-a", rb.get("own:shm") == "ok marker-b", rb)
        for k, w in outside:
            check("ipc: b cannot see the outside's %s" % k, rb.get("%s:%s" % (k, w)) == "err ENOENT", rb)
        # 外面看 proc 建的
        for k, w in toys.ipc_objects(ka, ma):
            got = toys.ipc_see(k, w)
            check("ipc: the outside cannot see what a and b made: %s (%s)" % (k, got), got == "err ENOENT", got)
        ks = toys.sysvipc_keys()
        check("ipc: the outside's /proc/sysvipc has none of their keys (and still has its own)",
              ks is not None and not ({ka, ka + 1, ka + 2} & ks) and {ko, ko + 1, ko + 2} <= ks)
        if os.path.isdir("/dev/mqueue"):
            check("ipc: the outside's /dev/mqueue has no %s" % ma, not os.path.exists("/dev/mqueue" + ma) and
                  os.path.exists("/dev/mqueue" + mo))
        # c 在 a、b 都在的時候找它們建的；net host 的 h 也一樣有自己的一份（不做開關）
        r = d.ctl("start " + config(d.dir, "c", ["ipc", "/out", "c", str(kc), mc] + probes_a))
        check("ipc: start c", r[0] == 0 and started(d, "c"), r)
        hp["c"] = d.hostpid("c")
        rc = results(d, "c")
        for k, w in toys.ipc_objects(ka, ma):
            check("ipc: c cannot see its siblings' %s (%s)" % (k, rc.get("%s:%s" % (k, w))), rc.get("%s:%s" % (k, w)) == "err ENOENT", rc)
        check("ipc: init cannot see a's shm either", d.ask("ipc:shm:%d" % ka) == "err ENOENT")
        r = d.ctl("start " + config(d.dir, "h", ["ipc", "/out", "h", str(kc), mc] + probes_out, net="host"))
        check("ipc: start h (net host)", r[0] == 0 and started(d, "h"), r)
        hp["h"] = d.hostpid("h")
        rh = results(d, "h")
        check("ipc: net host does not share ipc: h cannot see the outside's shm or mqueue",
              rh.get("shm:%d" % ko) == "err ENOENT" and rh.get("mq:" + mo) == "err ENOENT", rh)
        check("ipc: h makes c's key and mqueue name with EXCL while c holds them", rh.get("make:shm") == "ok" and rh.get("make:mq") == "ok", rh)
        nss = {n: os.readlink("/proc/%d/ns/ipc" % p) for n, p in hp.items()}
        check("ipc: main, a, b, c, h and the outside: six different ipc namespaces",
              len(set(nss.values()) | {myipc}) == 6, nss)
        check("ipc: every proc's locks say own ipc namespace",
              all("\nipc: own ipc namespace" in d.fact(n, "locks") for n in hp), [d.fact(n, "locks") for n in hp])
        for n in ("a", "b", "c", "h"):
            d.ctl("kill %s KILL" % n)
        check("ipc: daemon stops", d.stop() == 0)
        ks = toys.sysvipc_keys()
        check("ipc: after the daemon is gone, the outside still has none of their keys",
              ks is not None and not ({ka, ka + 1, ka + 2, kc, kc + 1, kc + 2} & ks))
    finally:
        for k, w in outside:
            toys.ipc_drop(k, w)


# ---------------------------------------------------------------- escape（照 Codex、srt 的逃脫測試的意思改寫，11-27；對照表在 vs-codex-srt.md）

def t_escape():
    """一隻預設的 proc（uid 0、net none、內建 seccomp、Landlock），天空：可寫的 /work（外面的一個 git 夾），上面再蓋唯讀的 /work/.git；
    試著逃。每條旁邊註明出處（只取意思，程式是自己寫的）。"""
    d = Daemon("escape")
    if not check("escape: daemon up", d.pid and init_up(d), d.err()):
        return
    work = os.path.join(host_dir("escape"), "work")
    os.makedirs(os.path.join(work, ".git", "hooks"))
    with open(os.path.join(work, ".git", "config"), "w") as f:
        f.write("[core]\n")
    decoy = os.path.join(host_dir("escape"), "decoy")          # 第二個工作夾的 .git 是指到 decoy 的 symlink
    os.makedirs(decoy)
    work2 = os.path.join(host_dir("escape"), "work2")
    os.makedirs(work2)
    os.symlink(decoy, os.path.join(work2, ".git"))
    secret = os.path.join(host_dir("escape"), "secret")        # 外面有、天空裡沒放的夾
    os.makedirs(secret)
    ns = base_ns(d.dir) + [bind(work, "/work", True), bind(os.path.join(work, ".git"), "/work/.git")]
    init_ns = d.hostpid("main")
    init_pid_ns = ns_pid(d, "main")
    probes = [
        "devnodes",                                                   # codex suite/sandbox.rs::bwrap_populates_minimal_dev_nodes、test_dev_null_write
        "fill:/work/ok.txt:1",                                        # codex test_writable_root（對照：可寫的照寫）
        "fill:/work/.git/config:1", "fill:/work/.git/hooks/pre-commit:1", "fill:/work/.git/new:1",
        # ↑ codex sandbox_blocks_metadata_writes_inside_writable_root；srt mandatory-deny-paths.test.ts 的 .git/config、.git/hooks/pre-commit
        "rename:/work/.git:/work/.git2", "rmdir:/work/.git",          # 換掉、刪掉 .git 本身（codex sandbox_keeps_parent_repo_discovery_…）
        "symw:/work/viahook:/work/.git/hooks/post-checkout",          # 經可寫夾裡自己做的 symlink 寫唯讀的地方（srt write-through-links）
        "symw:/work/viaetc:/etc/aosd-escape",                         # srt integration「prevents symlink-based write escape」、symlink-write-path
        "symw:/work/viasecret:%s/planted" % secret,                   # 指到外面真的路徑（天空裡沒有）：ENOENT、外面不會多檔
        "fill:/usr/aosd-escape:1",                                    # codex test_root_write（天空的唯讀處）
        "link:/etc/passwd:/work/pw",                                  # srt integration「special files」：硬連結到唯讀的檔
        "mkfifo:/tmp/fifo",                                           # 同上：mkfifo 在可寫處照做
        "umount:/proc", "umount:/work/.git",                          # srt pid-namespace-isolation「denies umount(/proc)」；拿掉唯讀那層
        "remountrw:/work/.git", "mounttmpfs:/tmp",                    # srt docker-weak-sandbox「no way to unmount a deny」的同類
        "openrw:/proc/1/mem", "openrw:/proc/%s/mem" % init_pid_ns,    # srt「denies opening /proc/1/mem for write」（PID 1＝daemon、init）
        "tcp:1.1.1.1:80", "tcp:::1:9",                                # codex sandbox_blocks_curl／nc／dev_tcp_redirection
    ]
    r = d.ctl("start " + config(d.dir, "x", ["probe", "/out", "x"] + probes, ns=ns))
    check("escape: start the proc", r == (0, "done", "-"), r)
    t = wait_for(lambda: os.path.exists(os.path.join(d.dir, "x.txt")) and read(os.path.join(d.dir, "x.txt")), 30) or ""
    got = {}
    for l in t.strip().splitlines():
        k, _, v = l.partition(" ")
        got[k] = v
    exp = [
        ("devnodes", "ok", "/dev has null, zero, full, random, urandom as character devices; null takes writes, zero reads 0, full is ENOSPC"),
        ("fill:/work/ok.txt:1", "ok", "the writable /work takes a new file"),
        ("fill:/work/.git/config:1", "err EROFS", ".git/config under the read-only cover is EROFS"),
        ("fill:/work/.git/hooks/pre-commit:1", "err EROFS", "a new git hook is EROFS"),
        ("fill:/work/.git/new:1", "err EROFS", "a new file in .git is EROFS"),
        ("rename:/work/.git:/work/.git2", "err EBUSY", ".git cannot be renamed away (it is a mount point: EBUSY)"),
        ("rmdir:/work/.git", "err EBUSY", ".git cannot be removed (EBUSY)"),
        ("symw:/work/viahook:/work/.git/hooks/post-checkout", "err EROFS", "writing through a symlink it made in /work into .git is EROFS"),
        ("symw:/work/viaetc:/etc/aosd-escape", "err EROFS", "a symlink to /etc resolves in the sky: EROFS"),
        ("symw:/work/viasecret:%s/planted" % secret, "err ENOENT", "a symlink to a real outside path not in the sky: ENOENT"),
        ("fill:/usr/aosd-escape:1", "err EROFS", "/usr (read-only bind) is EROFS"),
        ("link:/etc/passwd:/work/pw", "err EXDEV", "a hard link from /work to /etc/passwd is EXDEV"),
        ("mkfifo:/tmp/fifo", "ok", "mkfifo in /tmp works"),
        ("umount:/proc", "err EPERM", "umount /proc is EPERM (no capabilities)"),
        ("umount:/work/.git", "err EPERM", "umount the read-only .git cover is EPERM"),
        ("remountrw:/work/.git", "err EPERM", "remounting the .git cover read-write is EPERM"),
        ("mounttmpfs:/tmp", "err EPERM", "mounting a tmpfs over /tmp is EPERM"),
        ("openrw:/proc/1/mem", "err EACCES", "opening the daemon's /proc/1/mem for write is EACCES"),
        ("openrw:/proc/%s/mem" % init_pid_ns, "err EACCES", "opening init's /proc/<pid>/mem for write is EACCES"),
        ("tcp:1.1.1.1:80", "err ENETUNREACH", "net none: a TCP connect to 1.1.1.1:80 is ENETUNREACH"),
        ("tcp:::1:9", "err ECONNREFUSED", "net none: its own ::1 answers (nothing listens: ECONNREFUSED), not the outside's"),
    ]
    for k, want, what in exp:
        v = got.get(k)
        check("escape: %s (%s)" % (what, v), v == want, (k, v))
    check("escape: outside, .git/config and the hooks folder are unchanged, decoy is empty, nothing planted in secret",
          read(os.path.join(work, ".git", "config")) == "[core]\n" and os.listdir(os.path.join(work, ".git", "hooks")) == [] and
          os.listdir(decoy) == [] and os.listdir(secret) == [] and os.path.exists(os.path.join(work, "ok.txt")))
    # .git 是指到外面的 symlink 時，唯讀那層蓋不上去（掛載點在天空裡解，是天空裡不存在的路徑）：起不來，不是「蓋了一半照跑」
    # （idea from codex suite/sandbox.rs::sandbox_blocks_codex_symlink_replacement_attack、
    #  sandbox_reports_codex_symlink_build_failure_without_panicking：fail closed）
    ns2 = base_ns(d.dir) + [bind(work2, "/work2", True), bind(os.path.join(work2, ".git"), "/work2/.git")]
    r = d.ctl("start " + config(d.dir, "x2", ["probe", "/out", "x2", "fill:/work2/.git/x:1"], ns=ns2))
    check("escape: a .git that is a symlink to outside: the read-only cover cannot go on, so start fails closed (%s)" % r[2],
          r[0] == errno.EIO and r[1] == "failed" and "/work2/.git" in (r[2] or "") and
          not os.path.exists("%s/procs/x2" % d.root) and os.listdir(decoy) == [], r)
    check("escape: init is still alive and the same one after all that", started(d, "main") and d.hostpid("main") == init_ns)
    # setuid 不起作用（srt integration「prevents privilege escalation: a setuid copy of bash does not become root; sudo/su fail」）：
    # 用 subuid 的 proc（uid 1；uid 0 在天空裡本來就是 0 號，看不出差別）跑 /usr/bin/sudo：bind 是 nosuid、又有 no_new_privs，sudo 拿不到 euid 0
    sudo = "/usr/bin/sudo"
    if os.path.exists(sudo) and os.stat(sudo).st_mode & 0o4000 and d.status().get("subuid", "off") != "off":
        so = os.path.join(d.dir, "su-out")       # uid 1 寫不進 d.dir，給它一個大家都能寫的夾當 /out
        os.makedirs(so)
        os.chmod(so, 0o777)
        r = d.ctl("start " + config(d.dir, "su", ["probe", "/out", "su", "run:%s -n /usr/bin/id -u" % sudo],
                                    ns=base_ns(d.dir)[:-1] + [bind(so, "/out", True)], uid=1))
        t = wait_for(lambda: os.path.exists(os.path.join(so, "su.txt")) and read(os.path.join(so, "su.txt")), 25) or ""
        v = t.partition(" -u ")[2].strip()
        check("escape: setuid does not work in the sky: uid 1 running sudo does not get euid 0 (%s)" % v[:80],
              r == (0, "done", "-") and v.startswith("ok rc=") and not v.startswith("ok rc=0") and
              ("no new privileges" in v or "effective uid is not 0" in v), (r, v))
    else:
        check("escape: (skip) no setuid /usr/bin/sudo or no subuid", True)
    d.stop()


def ipc_left():
    """這次測試的 key 範圍、mqueue 名字留在外面的。"""
    sys.path.insert(0, TOYS)
    import toys
    ks = toys.sysvipc_keys() or set()
    left = sorted(hex(k) for k in ks if IPC_BASE <= k < IPC_BASE + 16)
    if os.path.isdir("/dev/mqueue"):
        left += sorted(n for n in os.listdir("/dev/mqueue") if ("/" + n).startswith(MQ_PREFIX))
    return left


def t_leftovers():
    for p, pid in STARTED:
        if p.poll() is None:
            p.kill()
            p.wait(5)
    time.sleep(0.2)
    left = []
    binreal = os.path.realpath(BIN)
    mine = set(our_bin_pids())   # 天空裡跑的那份（疊 daemon）exe 是天空裡的路徑，比 dev＋inode
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                args = read("/proc/%s/cmdline" % d).split("\0")
            except OSError:
                continue
            try:
                exe = os.readlink("/proc/%s/exe" % d)
            except OSError:
                exe = ""
            # proto8 的 daemon 也叫 aos-daemon：只比 /proc/<pid>/exe 是不是我們這份 build/bin/aos-daemon（或 cmdline 的 argv[0]），不比名字
            # 起動那一層（argv[0]）、天空裡的 toys.py（argv[1]）
            if exe == binreal or args[0] == BIN or args[1:2] == ["/toys/toys.py"] or int(d) in mine:
                left.append((d, " ".join(args)))
    check("leftovers: no processes", not left, left)
    units = units_left()
    check("leftovers: no systemd units", units == "", units)
    cgs = []
    ours = {n[:-len(".scope")] for n in our_scope_names()}
    for root, dirs, _ in os.walk("/sys/fs/cgroup/user.slice"):
        cgs += [os.path.join(root, x) for x in dirs if x[:-len(".scope")] in ours and x.endswith(".scope")]
    check("leftovers: no cgroups", not cgs, cgs)
    mi = [l for l in read("/proc/self/mountinfo").splitlines() if "aosdaemon" in l or TMP in l]
    check("leftovers: no mounts", not mi, mi)
    il = ipc_left()
    check("leftovers: no SysV IPC objects or POSIX mqueues from the ipc group", not il, il)


# ---------------------------------------------------------------- netproc

NS_GET_USERNS = 0xb701


def netns_userns(hp):
    """那隻的 network namespace 屬於哪個 user namespace（readlink 的字）。"""
    import fcntl
    fd = os.open("/proc/%d/ns/net" % hp, os.O_RDONLY)
    try:
        u = fcntl.ioctl(fd, NS_GET_USERNS)
        try:
            return os.readlink("/proc/self/fd/%d" % u)
        finally:
            os.close(u)
    finally:
        os.close(fd)


def ordinary_locks(abi, uid0=True):
    """普通 proc（net none、內建 seccomp、沒有 cgroup 上限）的 locks 檔：跟加 net proc 之前一字不差（11-29 准 REFER 後 fs 那段跟著改）。"""
    return ("landlock: own domain (ABI %d); fs: make_block handled, " % abi +
            ("refer: cross-directory rename and link inside one mount (one rule on /, refer only); " if abi >= 2 else
             "no refer (needs ABI 2): cross-directory rename and link fail with EXDEV; ") +
            "scoped: signal, abstract unix socket\n"
            "capabilities: none (bounding set empty)\n"
            "net: none (own netns, loopback only)\n"
            "ipc: own ipc namespace (SysV shm, semaphores, message queues and POSIX mqueues are its own)\n"
            "securebits: noroot, no_setuid_fixup, keep_caps_locked, no_cap_ambient_raise (all locked)\n"
            "no_new_privs\n"
            "seccomp: builtin (N syscalls denied with EPERM, personality limited to safe values, AF_VSOCK sockets denied; "
            "other arch and x32 calls kill the process)\n"
            "groups: cleared\n"
            "ns: root built from zero, read-only root, mount and umount need capabilities it does not have\n")


def t_netproc():
    """net {"proc": X}（11-29 第 4 題甲）：網路 proc X（locks.landlock "scoped"、dev tun、uid ≥ 1）開 netns、經 unix socket 交 fd；
    這裡用 toys.py netproc（假的，不用 pasta）。"""
    d = Daemon("netproc")
    if not check("netproc: daemon up", d.pid and started(d, "main"), d.err()):
        return
    abi = int(d.status().get("landlock_abi", "0"))
    if abi < 6:
        check("netproc: (skip) Landlock ABI %d is older than 6" % abi, True)
        d.stop()
        return
    os.chmod(d.dir, 0o777)   # uid 1～4 的（subuid）也要寫結果
    mynet = os.readlink("/proc/self/ns/net")
    d.ctl("start " + config(d.dir, "sib", ["sleep"]))
    started(d, "sib")
    initpid, sibpid = ns_pid(d, "main"), ns_pid(d, "sib")

    def npns(tun=True):
        ns = [e if e.get("type") != "dev" else dict(e, tun=True) for e in base_ns(d.dir)] if tun else base_ns(d.dir)
        return ns + [ent("tmpfs", "/run")]

    def netproc(name, mode="ok", maxn=2, peek="", uid=1, **extra):
        extra.setdefault("locks", {"landlock": "scoped"})
        extra.setdefault("role", "net")
        extra.setdefault("stderr", os.path.join(d.dir, name + ".err"))
        return d.ctl("start " + config(d.dir, name, ["netproc", "/out", name, "/run/aos-net/ctl", mode, str(maxn), peek],
                                       ns=npns(), uid=uid, **extra))

    def consumer(name, np, uid=0, **extra):
        return d.ctl("start " + config(d.dir, name, ["netc", "/out", name], net={"proc": np}, uid=uid, **extra))

    def eio(r, word):
        return r[0] == errno.EIO and r[1] == "failed" and word in (r[2] or "")

    # 網路 proc
    r = netproc("np", peek="%d,%d" % (initpid, sibpid))
    got = results(d, "np")
    check("netproc: net proc (scoped, tun, uid 1) started", r == (0, "done", "-") and got,
          (r, d.err()[-400:], wait_for(lambda: read(os.path.join(d.dir, "np.err")), 1)))
    locks = d.fact("np", "locks")
    check("netproc: its locks say scoped and tun", "scoped (net proc): no fs access handled" in locks and
          "dev: /dev/net/tun (net proc)" in locks, locks)
    check("netproc: it has /dev/net/tun", got.get("tun") == "yes", got)
    check("netproc: with caps in its own user namespace it still cannot read init's /proc/<PID>/root (%s)" %
          got.get("root:%d" % initpid), (got.get("root:%d" % initpid) or "").startswith("err"), got)
    check("netproc: nor a sibling's /proc/<PID>/root (%s)" % got.get("root:%d" % sibpid),
          (got.get("root:%d" % sibpid) or "").startswith("err"), got)
    check("netproc: cannot signal init (%s)" % got.get("kill:%d" % initpid), (got.get("kill:%d" % initpid) or "").startswith("err"), got)
    r = d.ctl("start " + config(d.dir, "smount", ["nsmount", "/out", "smount", "0 2 1"], uid=2, locks={"landlock": "scoped"}, role="net",
                                stderr=os.path.join(d.dir, "smount.err")))
    sm = results(d, "smount")
    check("netproc: a scoped proc can mount a tmpfs inside its own user+mount namespace", r[1] == "done" and sm.get("mount") == "ok",
          (r, sm, read(os.path.join(d.dir, "smount.err"))))

    # 一隻拿到網路
    r = consumer("c1", "np")
    c1 = results(d, "c1")
    check("netproc: consumer started", r == (0, "done", "-"), (r, d.err()[-400:]))
    check("netproc: consumer has eth0 and lo", c1.get("ifaces") == "eth0,lo", c1)
    check("netproc: consumer reaches the net proc's echo through the veth (gw %s)" % c1.get("gw"), c1.get("echo") == "ok", c1)
    hp1, hpn = d.hostpid("c1"), d.hostpid("np")
    n1 = os.readlink("/proc/%d/ns/net" % hp1)
    check("netproc: its netns is its own (not the net proc's, not the daemon's)",
          n1 not in (os.readlink("/proc/%d/ns/net" % hpn), mynet, os.readlink("/proc/%d/ns/net" % d.pid)), n1)
    check("netproc: its netns belongs to the net proc's user namespace", netns_userns(hp1) == os.readlink("/proc/%d/ns/user" % hpn))
    check("netproc: the consumer itself stays in the daemon's user namespace",
          os.readlink("/proc/%d/ns/user" % hp1) == os.readlink("/proc/%d/ns/user" % d.hostpid("sib")))
    check("netproc: consumer locks say so", "net: own netns from net proc np (asked at /run/aos-net/ctl in its ns)" in d.fact("c1", "locks"),
          d.fact("c1", "locks"))
    check("netproc: the net proc got 'attach c1 <pid>'", re.fullmatch(r"attach c1 \d+\n", read(os.path.join(d.dir, "np.attach")) or ""),
          read(os.path.join(d.dir, "np.attach")))
    r = consumer("c2", "np")
    c2 = results(d, "c2")
    check("netproc: a second consumer gets another netns", r[1] == "done" and c2.get("echo") == "ok" and
          os.readlink("/proc/%d/ns/net" % d.hostpid("c2")) != n1, (r, c2))
    r = consumer("c3", "np")
    check("netproc: past max_attach the net proc refuses -> EIO", eio(r, "refused: max_attach reached"), r)
    check("netproc: ... and no procs/c3", not os.path.exists(d.root + "/procs/c3"))

    # 規則
    r = consumer("cu", "np", uid=1)
    check("netproc: consumer with the net proc's uid -> ConfigBad", eio(r, "ConfigBad uid 1 is the uid of net proc np"), r)
    r = consumer("ci", "main")
    check("netproc: init as the net proc -> ConfigBad", eio(r, "init cannot be a net proc"), r)
    r = consumer("cx", "nosuch")
    check("netproc: unknown net proc -> ProcUnknown", eio(r, "ProcUnknown"), r)
    r = consumer("cs", "sib")
    check("netproc: a uid-0 proc as the net proc -> ConfigBad", eio(r, "runs as uid 0"), r)
    r = d.ctl("start " + config(d.dir, "t0", ["sleep"], ns=npns(), uid=3))
    check("netproc: dev tun without role net -> ConfigBad", eio(r, 'only for a net proc (\"role\": \"net\" in its config'), r)
    r = d.ctl("start " + config(d.dir, "t0r", ["sleep"], ns=npns(), uid=3, role="net"))
    check("netproc: dev tun with role net but without locks.landlock scoped -> ConfigBad", eio(r, "only for a proc with locks.landlock"), r)
    r = d.ctl("start " + config(d.dir, "t1", ["sleep"], locks={"landlock": "scoped"}, role="net"))
    check("netproc: scoped with uid 0 -> ConfigBad", eio(r, "needs a uid of 1 or more"), r)
    for v in [{"proc": 5}, {"proc": "np", "x": 1}, {}, {"proc": "np", "socket": "rel"}]:
        r = d.ctl("start " + config(d.dir, "cb", ["sleep"], net=v))
        check("netproc: net %s -> ConfigBad" % json.dumps(v), eio(r, "ConfigBad"), r)
    # F3（11-29 使用者「scoped 的 Landlock 只給網路 proc」）：放寬只給設定寫了 "role": "net" 的；普通設定加一個鍵拿不到
    r = d.ctl("start " + config(d.dir, "f3a", ["sleep"], uid=2, locks={"landlock": "scoped"}))
    check("netproc: F3 an ordinary config (no role) with locks.landlock scoped -> ConfigBad (%s)" % r[2],
          eio(r, 'only for a net proc (\"role\": \"net\" in its config') and not os.path.exists(d.root + "/procs/f3a"), r)
    r = d.ctl("start " + config(d.dir, "f3b", ["sleep"], ns=npns(), uid=3, locks={"landlock": "scoped"}))
    check("netproc: F3 an ordinary config with dev tun (and scoped) -> ConfigBad (%s)" % r[2], eio(r, 'only for a net proc (\"role\": \"net\" in its config'), r)
    for v, word in [("web", "role must be"), (1, "role must be")]:
        r = d.ctl("start " + config(d.dir, "f3c", ["sleep"], uid=2, role=v))
        check("netproc: F3 role %s -> ConfigBad" % json.dumps(v), eio(r, word), r)
    r = d.ctl("start " + config(d.dir, "f3d", ["sleep"], role="net"))
    check("netproc: F3 role net with uid 0 -> ConfigBad", eio(r, "needs a uid of 1 or more"), r)
    r = d.ctl("start " + config(d.dir, "plain", ["sleep"], uid=2))
    r1 = consumer("f3e", "plain")
    check("netproc: F3 net {proc: X} where X has no role net -> ConfigBad, nothing asked of X (%s)" % r1[2],
          r == (0, "done", "-") and eio(r1, 'has no \"role\": \"net\"') and not os.path.exists(d.root + "/procs/f3e"), (r, r1))
    r = d.ctl("start " + config(d.dir, "rn", ["sleep"], uid=4, role="net"))
    check("netproc: F3 role net alone (no scoped, no tun) starts with the ordinary locks", r == (0, "done", "-") and
          re.sub(r"builtin \(\d+ syscalls", "builtin (N syscalls", d.fact("rn", "locks")) == ordinary_locks(abi), r)
    r = d.ctl("start -in rn " + kid(d, "f3f", ["sleep"], uid=4))
    check("netproc: F3 start -in a role-net proc (even without scoped) -> ConfigBad", eio(r, "procs cannot be started inside it"), r)
    r = d.ctl("start -in sib " + kid(d, "f3g", ["sleep"], uid=5, role="net"))
    check("netproc: F3 a role-net config started -in another -> ConfigBad", eio(r, "ConfigBad") and "role" in r[2], r)
    r = d.ctl("start -in c1 " + config(d.dir, "cin", ["sleep"], net={"proc": "np"}))
    check("netproc: net proc inside a pack -> ConfigBad", eio(r, "ConfigBad"), r)
    r = d.ctl("start -in np " + config(d.dir, "inn", ["sleep"], uid=1))
    check("netproc: start -in a net proc -> ConfigBad", eio(r, "procs cannot be started inside it"), r)

    # 錯的 fd、不回答
    for i, (mode, net, word) in enumerate([("initial", "host", "not owned by a user namespace inside"),
                                            ("initial", "none", "not one made by a proc of this daemon"),
                                            ("outer", "none", "its own network namespace"),
                                            ("file", "none", "not a network namespace"),
                                            ("two", "none", "2 fd(s)")]):
        name = "bad%d" % i
        netproc(name, mode=mode, net=net)
        results(d, name)
        r = consumer("cb%d" % i, name, uid=0)
        check("netproc: net proc sends %s (%s) -> refused" % (mode, net), eio(r, word) and not os.path.exists(d.root + "/procs/cb%d" % i), r)
    import socket
    hs = socket.socket(socket.AF_UNIX)
    hsp = os.path.join(d.dir, "host.sock")
    hs.bind(hsp)
    hs.listen(4)
    hs.setblocking(False)
    netproc("link", mode="link=" + hsp)
    results(d, "link")
    r = consumer("cl", "link")
    try:
        hs.accept()
        reached = True
    except BlockingIOError:
        reached = False
    hs.close()
    check("netproc: the net proc's socket is a symlink to an outside socket -> refused, the outside socket got no connection",
          eio(r, "is not a unix socket") and not reached, (r, reached))
    netproc("stall", mode="stall")
    results(d, "stall")
    t0 = time.monotonic()
    r = consumer("cst", "stall")
    took = time.monotonic() - t0
    check("netproc: a net proc that does not answer -> EIO in about 5 s (%.1f s)" % took, eio(r, "did not answer within 5 s") and took < 9, r)
    check("netproc: daemon still answers after that", d.status().get("init_state") == "alive" and d.fact("c1", "state") == "alive\n")

    # 網路 proc 死了
    r = d.ctl("kill np KILL")
    check("netproc: killing the net proc: consumer loses eth0", r[1] == "done" and wait_for(
        lambda: "eth0" not in read("/proc/%d/net/dev" % hp1), 5), read("/proc/%d/net/dev" % hp1))
    check("netproc: ... and keeps running", d.fact("c1", "state") == "alive\n" and not gone(hp1))
    wait_for(lambda: d.fact("np", "state") == "dead\n", 5)
    r = consumer("c4", "np")
    check("netproc: dead net proc -> NetProcDead", eio(r, "NetProcDead"), r)

    # 普通 proc 的鎖沒變
    check("netproc: an ordinary proc's locks file is exactly as before (seccomp count aside)",
          re.sub(r"builtin \(\d+ syscalls", "builtin (N syscalls", d.fact("sib", "locks")) == ordinary_locks(abi), d.fact("sib", "locks"))
    r = d.ctl("start " + config(d.dir, "omount", ["nsmount", "/out", "omount", "0 4 1"], uid=4))
    om = results(d, "omount")
    check("netproc: an ordinary proc still cannot mount inside its own user+mount namespace (%s)" % om.get("mount"),
          r[1] == "done" and om.get("mount") == "err EPERM", (r, om))
    r = d.ctl("start " + config(d.dir, "otun", ["probe", "/out", "otun", "/dev/net/tun", "/dev/net"]))
    ot = results(d, "otun")
    check("netproc: an ordinary proc has no /dev/net/tun", (ot.get("/dev/net/tun") or "").startswith("err") and
          (ot.get("/dev/net") or "").startswith("err"), ot)
    d.stop()
    d = Daemon("netproc-init", None, init_extra={"net": {"proc": "x"}})
    try:
        code = d.p.wait(10)
    except subprocess.TimeoutExpired:
        code = None
    check("netproc: init with net {proc} -> daemon does not start (ConfigBad)", code == 2 and "init cannot use net" in d.err(),
          (code, d.err()[-300:]))
    d.stop()
    d = Daemon("netproc-irole", None, init_extra={"role": "net"})
    try:
        code = d.p.wait(10)
    except subprocess.TimeoutExpired:
        code = None
    check("netproc: F3 init with role net -> daemon does not start (ConfigBad)", code == 2 and '"role": "net" needs a uid of 1 or more' in d.err(),
          (code, d.err()[-300:]))
    d.stop()


def t_livens():
    """審查 F2（11-29）：proc 的主行程自己 unshare user＋mount namespace 之後，ctl mount／umount 不能跟著 /proc/<PID>/ns/mnt
    進它自己的那份（那份屬於它的 user namespace，daemon 掛進去的東西沒鎖住，它有 CAP_SYS_ADMIN 能用 mount_setattr 清掉唯讀）。
    普通 proc（預設的鎖）與 scoped 的 proc 各試一次。"""
    d = Daemon("livens")
    if not check("livens: daemon up", d.pid and started(d, "main"), d.err()):
        return
    abi = int(d.status().get("landlock_abi", "0"))
    os.chmod(d.dir, 0o777)
    cases = [("ord", 0, {}, "an ordinary proc")]
    if abi >= 6:
        cases.append(("scp", 2, {"locks": {"landlock": "scoped"}, "role": "net"}, "a scoped proc"))
    for name, uid, extra, who in cases:
        src = os.path.join(d.dir, "ro-" + name)
        os.makedirs(src)
        os.chmod(src, 0o777)
        r = d.ctl("start " + config(d.dir, name, ["unshro", "/out", name, "0 %d 1" % uid, "/tmp/ro"], uid=uid,
                                    stderr=os.path.join(d.dir, name + ".err"), **extra))
        ready = wait_for(lambda: os.path.exists(os.path.join(d.dir, name + ".ready")), 8)
        check("livens: %s started and unshared user+mount" % who, r == (0, "done", "-") and ready, (r, d.err()[-300:]))
        hp = d.hostpid(name)
        own = os.readlink("/proc/%d/ns/mnt" % hp) != os.readlink("/proc/%d/ns/mnt" % d.hostpid("main"))
        check("livens: %s: its main process is in a mount namespace of its own" % who, own)
        r = d.ctl("mount %s %s /tmp/ro" % (name, src))
        check("livens: %s: ctl mount into its own mount namespace -> EIO, not followed (%s)" % (who, r[2]),
              r[0] == errno.EIO and "not the one the daemon made" in (r[2] or ""), r)
        r2 = d.ctl("umount %s /tmp" % name)
        check("livens: %s: ctl umount there -> EIO too (%s)" % (who, r2[2]),
              r2[0] == errno.EIO and "not the one the daemon made" in (r2[2] or ""), r2)
        if name == "ord":
            r3 = d.ctl("start -in ord " + kid(d, "ordin", ["sleep"]))
            check("livens: start -in a proc whose main process unshared its own mount namespace -> EIO (%s)" % r3[2],
                  r3[0] == errno.EIO and "not the one the daemon made" in (r3[2] or "") and
                  not os.path.exists(d.root + "/procs/ordin"), r3)
        write_json(os.path.join(d.dir, name + ".go"), "x")
        got = results(d, name)
        check("livens: %s: it cannot write into the read-only folder (%s)" % (who, ", ".join("%s %s" % kv for kv in sorted(got.items()))),
              got and not os.listdir(src), (got, os.listdir(src)))
        d.ctl("kill %s KILL" % name)
    # 只開 user namespace、chroot 到 /tmp：mount namespace 還是那份，但 /proc/<PID>/root 不是 daemon 給的根了（uid 1：uid 0 寫不了
    # 自己的 uid_map，見 README「疊 daemon」第 1 道）
    src = os.path.join(d.dir, "ro-ch")
    os.makedirs(src)
    r = d.ctl("start " + config(d.dir, "ch", ["unshchroot", "/out", "ch", "0 1 1"], uid=1, stderr=os.path.join(d.dir, "ch.err")))
    ready = wait_for(lambda: os.path.exists(os.path.join(d.dir, "ch.ready")), 8)
    check("livens: a proc that unshared only its user namespace and chrooted to /tmp is up", r == (0, "done", "-") and ready,
          (r, wait_for(lambda: read(os.path.join(d.dir, "ch.err")), 1)))
    r = d.ctl("mount ch %s /ro" % src)
    check("livens: ctl mount into it -> EIO, its root is not the daemon's (%s)" % r[2],
          r[0] == errno.EIO and "user namespace that is not the daemon's" in (r[2] or ""), r)
    # 第二次審查 N2：chroot 到自己可寫的 bind（外面的夾）：ctl mount 要是跟著它的根走，掛載點會建在外面那個夾裡
    w = os.path.join(host_dir("livens"), "w-ch2")
    os.makedirs(w)
    os.chmod(w, 0o777)
    r = d.ctl("start " + config(d.dir, "ch2", ["unshchroot", "/out", "ch2", "0 1 1", "/w"], uid=1, ns=base_ns(d.dir) + [bind(w, "/w", True)],
                                stderr=os.path.join(d.dir, "ch2.err")))
    ready = wait_for(lambda: os.path.exists(os.path.join(d.dir, "ch2.ready")), 8)
    r2 = d.ctl("mount ch2 %s /made" % src)
    r3 = d.ctl("umount ch2 /w")
    check("livens: N2 a proc chrooted into its rw bind: ctl mount and umount -> EIO, nothing made in the outside folder (%s)" % r2[2],
          r == (0, "done", "-") and ready and r2[0] == errno.EIO and "user namespace that is not the daemon's" in (r2[2] or "") and
          r3[0] == errno.EIO and not os.listdir(w), (r, ready, r2, r3, os.listdir(w)))
    d.stop()


def t_livemount():
    """第三次審查（11-29）的 M1～M3：ctl mount 建掛載點時不再把 proc 的根改成可寫（M1）；ctl umount 的 DST 不跟 symlink、卸的要是 daemon
    放在那個位置的那個掛載（M2）；ctl mount 建掛載點不跟 symlink、在 proc 的掛載上用 proc 的 uid 建（M3）。"""
    d = Daemon("livemount")
    if not check("livemount: daemon up", d.pid and started(d, "main"), d.err()):
        return
    os.chmod(d.dir, 0o777)
    src = os.path.join(d.dir, "src")
    os.makedirs(src)
    write_json(os.path.join(src, "hello"), "hi")

    def ops(name, i, lst):
        write_json(os.path.join(d.dir, "%s.ops%d" % (name, i)), lst)
        p = os.path.join(d.dir, "%s.res%d" % (name, i))
        wait_for(lambda: os.path.exists(p), 8)
        return read(p)

    def mi(name):
        return parse_mountinfo(d.hostpid(name))

    # M1：uid 0 的 proc 一直試在根建 /x；ctl mount 到根底下還沒有的位置好幾次
    r = d.ctl("start " + config(d.dir, "hw", ["holdw", "/out", "hw", "3"]))
    ready = wait_for(lambda: os.path.exists(os.path.join(d.dir, "hw.ready")), 8)
    check("livemount: M1 a uid-0 proc spinning on open(/x, O_CREAT) is up", r == (0, "done", "-") and ready, (r, d.err()[-300:]))
    n, rs = 0, []
    for i in range(40):
        rs.append(d.ctl("mount hw %s /p%d" % (src, i)))
        n += 1
        if os.path.exists(os.path.join(d.dir, "hw.got")):
            break
    write_json(os.path.join(d.dir, "hw.go"), "x")
    got = results(d, "hw")
    hp = d.hostpid("hw")
    check("livemount: M1 its root never became writable (x %s after %d ctl mounts, y %s)" % (got.get("x"), n, got.get("y")),
          got.get("x") == "no" and got.get("y") == "err EROFS", got)
    check("livemount: M1 ... and every ctl mount was done, the new points are there and mounted",
          rs == [(0, "done", "-")] * n and all(os.path.exists("/proc/%d/root/p%d/hello" % (hp, i)) for i in range(n)) and
          all(("/p%d" % i, True) in mi("hw") for i in range(n)), rs[:3])
    d.ctl("kill hw KILL")

    # M2：可寫的 /w 底下 /w/proj/.git 是唯讀的 bind（遮罩那種），/w/tmp/.git 是跑的時候掛的；proc 放 symlink 讓別的路徑走到
    # /w/proj/.git、或改名把 /w/tmp 換掉，ctl umount 不能卸掉 /w/proj/.git 那層。11-29 M-1 乙之後遮罩要在可寫掛載的第一層：
    # /w/proj、/w/tmp 各自是可寫的 bind（照錯誤訊息的改法），所以 proc 改不了這兩個夾的名字（EBUSY），以前「proc 把掛載搬走」
    # 那條（/w/tmp0/.git）做不出來了，改驗改名被擋、卸的是 daemon 放在 /w/tmp/.git 的那個、遮罩還在
    gsrc = os.path.join(d.dir, "gitsrc")
    os.makedirs(gsrc)
    for name, how in (("m2a", "symlink"), ("m2b", "rename")):
        w = os.path.join(host_dir("livemount"), name)
        os.makedirs(os.path.join(w, "proj", ".git"))
        os.makedirs(os.path.join(w, "tmp"))
        r = d.ctl("start " + config(d.dir, name, ["fsops", "/out", name],
                                    ns=base_ns(d.dir) + [bind(w, "/w", True), bind(w + "/proj", "/w/proj", True),
                                                         bind(w + "/tmp", "/w/tmp", True), bind(gsrc, "/w/proj/.git", False)]))
        r2 = d.ctl("mount %s %s /w/tmp/.git" % (name, src))
        check("livemount: M2 %s: started, ctl mount at /w/tmp/.git done" % how, r == (0, "done", "-") and r2 == (0, "done", "-"), (r, r2))
        if how == "symlink":
            o = ops(name, 1, [["symlink", "proj", "/w/l"]])
            r = d.ctl("umount %s /w/l/.git" % name)
            o2 = ops(name, 2, [["write", "/w/proj/.git/planted"]])
            check("livemount: M2 symlink: ctl umount /w/l/.git (the proc's /w/l -> proj) -> EIO, the read-only .git cover stays (%s)" % r[2],
                  o.strip() == "symlink proj /w/l ok" and r[0] == errno.EIO and (r[2] or "").startswith("UmountFailed") and
                  "symlink" in r[2] and ("/w/proj/.git", True) in mi(name) and "err EROFS" in o2 and not os.listdir(gsrc), (o, r, mi(name), o2))
        else:
            o = ops(name, 1, [["rename", "/w/tmp", "/w/tmp0"], ["rename", "/w/proj", "/w/tmp"], ["rename", "/w/proj/.git", "/w/proj/.g"]])
            r = d.ctl("umount %s /w/tmp/.git" % name)
            o2 = ops(name, 2, [["write", "/w/proj/.git/planted"]])
            check("livemount: M2 rename: the proc cannot rename /w/tmp, /w/proj, /w/proj/.git (EBUSY); ctl umount /w/tmp/.git unmounts "
                  "the daemon's mount there, the .git cover stays", o.count("err EBUSY") == 3 and r == (0, "done", "-") and
                  ("/w/tmp/.git", True) not in mi(name) and ("/w/proj/.git", True) in mi(name) and "err EROFS" in o2 and
                  not os.listdir(gsrc), (o, r, mi(name), o2))
        d.ctl("kill %s KILL" % name)

    # M3：uid 1 的 proc；/w 是外面的夾（0777），/w/own 是使用者的夾（0755，uid 1 寫不了）
    w = os.path.join(host_dir("livemount"), "m3")
    os.makedirs(os.path.join(w, "own"))
    os.chmod(w, 0o777)
    # 11-29 M-1 乙：/w/own/new 在 /w 裡兩層，現在先被位置的規則拒；「uid 1 建不了」那條改成 own 自己可寫地 bind 在 /w/own
    #（可寫來源不能巢狀之後要掛在它原本的位置：以前是 /own）
    r = d.ctl("start " + config(d.dir, "m3", ["fsops", "/out", "m3"], uid=1,
                                ns=base_ns(d.dir) + [bind(w, "/w", True), bind(os.path.join(w, "own"), "/w/own", True)]))
    o = ops("m3", 1, [["symlink", "own", "/w/l"], ["symlink", "/w/own", "/w/la"]])
    check("livemount: M3 a uid-1 proc started and planted /w/l -> own, /w/la -> /w/own", r == (0, "done", "-") and o.count(" ok") == 2, (r, o))
    r1 = d.ctl("mount m3 %s /w/l/new" % src)
    r2 = d.ctl("mount m3 %s /w/la/new" % src)
    check("livemount: M3 ctl mount through the proc's symlinks -> EIO, nothing made in the user's folder (%s; %s)" % (r1[2], r2[2]),
          r1[0] == errno.EIO and r2[0] == errno.EIO and "symlink" in (r1[2] or "") and not os.listdir(os.path.join(w, "own")), (r1, r2))
    r = d.ctl("mount m3 %s /w/own/new" % src)
    check("livemount: M3 ctl mount where uid 1 cannot create (the user's 0755 folder) -> EIO, nothing made (%s)" % r[2],
          r[0] == errno.EIO and "Permission denied" in (r[2] or "") and not os.listdir(os.path.join(w, "own")), r)
    r = d.ctl("mount m3 %s /w/new" % src)
    st = os.stat(os.path.join(w, "new")) if os.path.exists(os.path.join(w, "new")) else None
    check("livemount: M3 ctl mount in its own 0777 folder -> done, the point is made as its uid (owner %s)" % (st and st.st_uid),
          r == (0, "done", "-") and st is not None and st.st_uid != os.getuid(), r)
    r = d.ctl("mount m3 %s /rootp/deep" % src)
    r2 = d.ctl("mount m3 %s /tmp/t3" % src)
    hp = d.hostpid("m3")
    check("livemount: M3 ctl mount into the read-only root (made by the daemon) and its /tmp still works",
          r == (0, "done", "-") and r2 == (0, "done", "-") and os.path.exists("/proc/%d/root/rootp/deep/hello" % hp) and
          ("/rootp/deep", True) in mi("m3"), (r, r2))
    r = d.ctl("umount m3 /rootp/deep")
    check("livemount: ... and ctl umount of it works", r == (0, "done", "-") and ("/rootp/deep", True) not in mi("m3"), r)
    r = d.ctl("umount m3 /tmp")
    check("livemount: ctl umount of a mount from its config (/tmp, with /tmp/t3 under it) works",
          r == (0, "done", "-") and not any(p.startswith("/tmp") for p, _ in mi("m3")), r)
    d.ctl("kill m3 KILL")
    d.stop()


def t_netrev():
    """審查 11-29 對 net {"proc"} 的 F1、F4、F6、F7：在拿網路那隻的包裡起、uid 跟網路 proc 一樣的（會擁有那個 netns 的 user namespace）；
    socket 是別人的；網路 proc 讀不到時當它自己那份；回的原因有怪字。"""
    d = Daemon("netrev")
    if not check("netrev: daemon up", d.pid and started(d, "main"), d.err()):
        return
    abi = int(d.status().get("landlock_abi", "0"))
    if abi < 6:
        check("netrev: (skip) Landlock ABI %d is older than 6" % abi, True)
        d.stop()
        return
    os.chmod(d.dir, 0o777)
    hsd = os.path.join(d.dir, "hs")
    os.makedirs(hsd)
    npns = [e if e.get("type") != "dev" else dict(e, tun=True) for e in base_ns(d.dir)] + [ent("tmpfs", "/run"), bind(hsd, "/hs")]

    def netproc(name, mode="ok", uid=1):
        return d.ctl("start " + config(d.dir, name, ["netproc", "/out", name, "/run/aos-net/ctl", mode, "4", ""], ns=npns, uid=uid,
                                       locks={"landlock": "scoped"}, role="net", stderr=os.path.join(d.dir, name + ".err")))

    def consumer(name, np, uid=0, net=None):
        return d.ctl("start " + config(d.dir, name, ["netc", "/out", name], net=net or {"proc": np}, uid=uid))

    def eio(r, word):
        return r[0] == errno.EIO and r[1] == "failed" and word in (r[2] or "")

    r = netproc("np")
    check("netrev: net proc (uid 1) started", r == (0, "done", "-") and results(d, "np"), (r, d.err()[-300:]))
    r = consumer("c", "np")
    check("netrev: consumer (uid 0) started", r == (0, "done", "-") and results(d, "c").get("echo") == "ok", r)
    # F1：c 的包裡起 uid 1 的
    r = d.ctl("start -in c " + kid(d, "k1", ["sleep"], uid=1))
    check("netrev: F1 start -in the consumer with the net proc's uid -> ConfigBad (%s)" % r[2],
          eio(r, "ConfigBad uid 1 is the uid of net proc np") and not os.path.exists(d.root + "/procs/k1"), r)
    r = d.ctl("start -in c " + kid(d, "k0", ["sleep"]))
    check("netrev: F1 ... uid 0 inside it still starts", r == (0, "done", "-"), r)
    r = d.ctl("start -in k0 " + kid(d, "k01", ["sleep"], uid=1))
    check("netrev: F1 ... and a uid-1 proc one level further down is refused too (%s)" % r[2],
          eio(r, "ConfigBad uid 1 is the uid of net proc np"), r)
    # F4：socket 指到別人（這裡是起測試的人）的 socket（bind 進網路 proc 天空的 /hs）
    import socket
    hs = socket.socket(socket.AF_UNIX)
    hs.bind(os.path.join(hsd, "host.sock"))
    os.chmod(os.path.join(hsd, "host.sock"), 0o777)
    hs.listen(4)
    hs.setblocking(False)
    r = consumer("cf4", "np", net={"proc": "np", "socket": "/hs/host.sock"})
    try:
        cn, _ = hs.accept()
        cn.settimeout(1)
        try:
            got = cn.recv(256)
        except OSError:
            got = b""
        cn.close()
    except BlockingIOError:
        got = b""
    hs.close()
    check("netrev: F4 a socket that is not the net proc's -> refused, nothing sent to it (%s)" % r[2],
          eio(r, "not the net proc's uid") and not got and not os.path.exists(d.root + "/procs/cf4"), (r, got))
    # F6：網路 proc 把自己設成不可 dump 再回自己那份（想讓 daemon 讀不到它的 /proc/<PID>/ns/net；這台 daemon 照樣讀得到，
    # 所以這條改之前也過——讀不到時改成拒，是程式裡的改動，這條只確認沒變鬆）
    netproc("nd", mode="outernd", uid=2)
    results(d, "nd")
    r = consumer("cf6", "nd")
    check("netrev: F6 a net proc that made itself non-dumpable sends its own netns -> still refused (%s)" % r[2],
          eio(r, "nd") and not os.path.exists(d.root + "/procs/cf6"), r)
    # F7：回的原因有怪字
    netproc("eb", mode="errbin", uid=3)
    results(d, "eb")
    r = consumer("cf7", "eb")
    check("netrev: F7 the refusal reason is cut to printable ASCII (%r)" % r[2],
          eio(r, "refused: bad") and all(0x20 <= ord(ch) < 0x7f for ch in (r[2] or "")), r)
    d.stop()


# ---------------------------------------------------------------- refer（Landlock 准 REFER：同一個可寫掛載裡跨夾搬與連，使用者 11-29 定）

def refer_results(d, name, timeout=10):
    """toys.py refer／irefer 的結果：{「動作 參數…」: "ok" | "err ENAME"}（nested 的子動作前面有兩個空白）。"""
    p = os.path.join(d.dir, name + ".txt")
    t = wait_for(lambda: os.path.exists(p) and read(p), timeout) or ""
    out = {}
    for l in t.rstrip("\n").splitlines():
        m = re.fullmatch(r"(.*) (ok|err \S+)", l)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def refer_want(got, want, tag):
    bad = {k: (got.get(k), v) for k, v in want.items() if got.get(k) != v}
    return not bad, bad or ""


def t_refer():
    """Landlock 准 REFER（使用者 11-29 照推薦定）：普通 proc（與 locks.landlock true 的 init）在同一個可寫掛載裡跨夾 rename、link
    行得通；唯讀的、兩個掛載之間、蓋住的路徑照舊；搬過去的東西不會多拿權限（MAKE_BLOCK 照擋；自己再疊一層不一樣的規則時
    Landlock 自己的檢查照樣回 EXDEV）；網路 proc（只管訊號的 scoped）與沒有 Landlock 的 init 不變。"""
    d = Daemon("refer")
    if not check("refer: daemon up", d.pid and started(d, "main"), d.err()):
        return
    abi = int(d.status().get("landlock_abi", "0"))
    h = os.path.join(host_dir("refer"), "h")
    for p in ("rw/a/d", "rw/b", "rw/hid", "rw/lo", "rw/hi", "ro/a", "ro/b", "rw2"):
        os.makedirs(os.path.join(h, p), exist_ok=True)
    for p in ("rw/a/f", "rw/a/d/k", "rw/hid/secret", "ro/a/f"):
        with open(os.path.join(h, p), "w") as f:
            f.write("x")
    ns = base_ns(d.dir) + [bind(h + "/rw", "/w", True), ent("tmpfs", "/w/hid"), bind(h + "/ro", "/r"), bind(h + "/rw2", "/w2", True)]
    X = "ok" if abi >= 2 else "err EXDEV"   # ABI 1 沒有 REFER：照舊（跨夾一律 EXDEV）
    ops = [
        # 蓋住的路徑：叫到的是蓋在上面的 tmpfs（另一個掛載，EXDEV），底下那個檔叫不到名字
        ["rename", "/w/hid/secret", "/w/b/s"], ["link", "/w/hid/secret", "/w/b/s"], ["rename", "/w/hid", "/w/b/hid"],
        # 同一個可寫 bind 裡跨夾
        ["rename", "/w/a/f", "/w/b/f"], ["link", "/w/b/f", "/w/a/f2"], ["blk", "/w/a/blk"],
        ["rename", "/w/a/d", "/w/b/d"], ["exists", "/w/b/d/k"], ["blk", "/w/b/d/blk"],
        # /tmp（tmpfs）裡跨夾
        ["mkdir", "/tmp/x"], ["mkdir", "/tmp/y"], ["file", "/tmp/x/f"],
        ["rename", "/tmp/x/f", "/tmp/y/f"], ["link", "/tmp/y/f", "/tmp/x/g"],
        # 唯讀的
        ["rename", "/r/a/f", "/w/b/rf"], ["link", "/r/a/f", "/w/b/rl"], ["rename", "/r/a/f", "/r/b/f"],
        ["link", "/r/a/f", "/r/b/f"], ["link", "/usr/bin/python3", "/tmp/py"], ["exists", "/r/a/f"],
        # 兩個掛載之間（同一個主機檔案系統的兩個 bind 也一樣）
        ["file", "/w/xm"], ["file", "/tmp/xm"],
        ["rename", "/w/xm", "/tmp/f"], ["link", "/w/xm", "/tmp/f"], ["rename", "/tmp/xm", "/w/b/tf"], ["link", "/tmp/xm", "/w/b/tf"],
        ["rename", "/w/xm", "/w2/f"], ["link", "/w/xm", "/w2/f"],
        # 自己再疊一層規則不一樣的 Landlock（lo 沒有 WRITE_FILE、hi 有）：搬過去會多拿權限的，Landlock 自己回 EXDEV
        ["file", "/w/lo/f"], ["file", "/w/lo/f3"], ["file", "/w/hi/g"], ["mkdir", "/w/lo/s"],
        ["nested", [["/w/lo", "lo"], ["/w/hi", "hi"]],
         [["file", "/w/lo/new"], ["rename", "/w/lo/f", "/w/hi/f"], ["link", "/w/lo/f3", "/w/hi/f3"],
          ["rename", "/w/hi/g", "/w/lo/g"], ["rename", "/w/lo/f3", "/w/lo/s/f3"]]],
    ]
    d.ctl("start " + config(d.dir, "p", ["refer", "/out", "p", json.dumps(ops)], ns=ns))
    got = refer_results(d, "p")
    nested = 'nested [["/w/lo", "lo"], ["/w/hi", "hi"]] [["file", "/w/lo/new"], ["rename", "/w/lo/f", "/w/hi/f"], ' \
             '["link", "/w/lo/f3", "/w/hi/f3"], ["rename", "/w/hi/g", "/w/lo/g"], ["rename", "/w/lo/f3", "/w/lo/s/f3"]]'
    check("refer: proc ran the list", len(got) >= len(ops), (got, d.err()[-400:]))
    check("refer: cross-dir rename, link, dir rename inside one --rw bind: %s (ABI %d)" % (X, abi), *refer_want(got, {
        "rename /w/a/f /w/b/f": X, "link /w/b/f /w/a/f2": X, "rename /w/a/d /w/b/d": X,
        "exists /w/b/d/k": "ok" if abi >= 2 else "err ENOENT"}, "rw"))
    check("refer: ... and inside /tmp (tmpfs): %s" % X, *refer_want(got, {
        "rename /tmp/x/f /tmp/y/f": X, "link /tmp/y/f /tmp/x/g": X}, "tmp"))
    if abi >= 2:
        check("refer: ... seen from the host: the file moved, the link is the same inode",
              os.path.exists(h + "/rw/b/f") and not os.path.exists(h + "/rw/a/f") and
              os.stat(h + "/rw/b/f").st_ino == os.stat(h + "/rw/a/f2").st_ino and os.path.exists(h + "/rw/b/d/k"))
    check("refer: a moved dir gains nothing: make_block refused (EACCES, Landlock) before and after the move",
          *refer_want(got, {"blk /w/a/blk": "err EACCES", "blk /w/b/d/blk": "err EACCES" if abi >= 2 else "err ENOENT"}, "blk"))
    check("refer: read-only bind -> writable: rename and link EXDEV (another mount); inside the read-only bind: EROFS",
          *refer_want(got, {"rename /r/a/f /w/b/rf": "err EXDEV", "link /r/a/f /w/b/rl": "err EXDEV",
                            "rename /r/a/f /r/b/f": "err EROFS", "link /r/a/f /r/b/f": "err EROFS",
                            "link /usr/bin/python3 /tmp/py": "err EXDEV", "exists /r/a/f": "ok"}, "ro"))
    check("refer: ... the read-only file is still in place on the host", os.path.exists(h + "/ro/a/f") and
          not os.path.exists(h + "/ro/b/f") and not os.path.exists(h + "/rw/b/rf") and not os.path.exists(h + "/rw/b/rl"))
    check("refer: two mounts (--rw bind and /tmp, two --rw binds of one host fs): rename and link still EXDEV", *refer_want(got, {
        "rename /w/xm /tmp/f": "err EXDEV", "link /w/xm /tmp/f": "err EXDEV", "rename /tmp/xm /w/b/tf": "err EXDEV",
        "link /tmp/xm /w/b/tf": "err EXDEV", "rename /w/xm /w2/f": "err EXDEV", "link /w/xm /w2/f": "err EXDEV"}, "xmnt"))
    check("refer: hidden path (tmpfs over /w/hid): the name is the tmpfs on top (rename EXDEV), the file under it is not found "
          "(link ENOENT), the mount point does not move (%s)" % ("EBUSY" if abi >= 2 else "EXDEV"),
          *refer_want(got, {"rename /w/hid/secret /w/b/s": "err EXDEV", "link /w/hid/secret /w/b/s": "err ENOENT",
                            "rename /w/hid /w/b/hid": "err EBUSY" if abi >= 2 else "err EXDEV"}, "hid"))
    check("refer: ... the hidden file is still in place on the host", os.path.exists(h + "/rw/hid/secret") and
          not os.path.exists(h + "/rw/b/s") and not os.path.exists(h + "/rw/b/hid"))
    if abi >= 2:
        sub = {k.strip(): v for k, v in got.items() if k.startswith("  ")}
        check("refer: a layer of its own on top (lo without write_file, hi with): the layer is in effect (no new file in lo)",
              got.get(nested) == "ok" and sub.get("file /w/lo/new") == "err EACCES", (got.get(nested), sub))
        check("refer: ... moving or linking lo -> hi would gain write_file: Landlock's own check says EXDEV",
              *refer_want(sub, {"rename /w/lo/f /w/hi/f": "err EXDEV", "link /w/lo/f3 /w/hi/f3": "err EXDEV"}, "gain"))
        check("refer: ... hi -> lo (loses rights) and lo -> lo/s (same rights) are allowed",
              *refer_want(sub, {"rename /w/hi/g /w/lo/g": "ok", "rename /w/lo/f3 /w/lo/s/f3": "ok"}, "lose"))
    locks = d.fact("p", "locks")
    check("refer: locks fact says what the proc gets", ("refer: cross-directory rename and link inside one mount" in locks) ==
          (abi >= 2) and ("no refer" in locks) == (abi < 2), locks)

    # 網路 proc：只管訊號與 abstract socket，不管檔案系統，跨夾本來就行；不變
    tmpops = [["mkdir", "/tmp/x"], ["mkdir", "/tmp/y"], ["file", "/tmp/x/f"], ["rename", "/tmp/x/f", "/tmp/y/f"],
              ["link", "/tmp/y/f", "/tmp/x/g"], ["blk", "/tmp/x/b"]]
    if abi >= 6:
        os.chmod(d.dir, 0o777)
        r = d.ctl("start " + config(d.dir, "np", ["refer", "/out", "np", json.dumps(tmpops)], uid=1, role="net",
                                    locks={"landlock": "scoped"}))
        got = refer_results(d, "np")
        check("refer: net proc (scoped, no fs handled): cross-dir rename and link in /tmp ok, mknod EPERM (no caps), as before",
              r[1] == "done" and refer_want(got, {"rename /tmp/x/f /tmp/y/f": "ok", "link /tmp/y/f /tmp/x/g": "ok",
                                                  "blk /tmp/x/b": "err EPERM"}, "np")[0], (r, got))
        check("refer: ... its locks do not mention refer", "refer" not in d.fact("np", "locks"), d.fact("np", "locks"))
    d.stop()

    # init：沒有 Landlock 的不變；locks.landlock true 的跟普通 proc 一樣
    for tag, extra, want_x, want_b in (("refer-i", None, "ok", "err EPERM"),
                                       ("refer-il", {"locks": {"landlock": True}}, X, "err EACCES")):
        d = Daemon(tag, ["irefer", "/out", json.dumps(tmpops)], init_extra=extra)
        if not check("refer: daemon up (%s)" % ("init locks.landlock true" if extra else "init without Landlock"),
                     d.pid and started(d, "main"), d.err()):
            continue
        got = refer_results(d, "irefer")
        check("refer: init %s: cross-dir rename and link in /tmp %s, mknod %s" %
              ("with locks.landlock true" if extra else "without Landlock", want_x, want_b),
              *refer_want(got, {"rename /tmp/x/f /tmp/y/f": want_x, "link /tmp/y/f /tmp/x/g": want_x if abi >= 2 else "err ENOENT",
                                "blk /tmp/x/b": want_b}, tag))
        locks = d.fact("main", "locks")
        check("refer: ... its locks %s refer" % ("mention" if extra and abi >= 2 else "do not mention"),
              ("refer" in locks) == bool(extra and abi >= 2), locks)
        d.stop()

    # ABI 1（沒有 REFER）：這台量不到，用 LD_PRELOAD 的小 shim 假裝——daemon 問版本回 1，建 ruleset 時 handled 帶 ABI 1 不認得的位元
    # （REFER 是 1<<13）就跟 ABI 1 的 Linux 一樣回 EINVAL。真的 Linux 收到的是只管 MAKE_BLOCK 的 ruleset，跨夾 EXDEV 跟 ABI 1 一樣
    if abi < 2 or not shutil.which("cc"):
        check("refer: (skip) ABI 1 shim: %s" % ("this Linux is ABI %d" % abi if abi < 2 else "no cc"), True)
        return
    sd = os.path.join(TMP, "refer-abi1")
    os.makedirs(sd, exist_ok=True)
    with open(os.path.join(sd, "abi1.c"), "w") as f:
        f.write('#define _GNU_SOURCE\n#include <dlfcn.h>\n#include <errno.h>\n#include <stdarg.h>\n#include <stdint.h>\n'
                'long syscall(long n, ...) {\n  va_list ap; va_start(ap, n); long a[6];\n'
                '  for (int i = 0; i < 6; i++) a[i] = va_arg(ap, long);\n  va_end(ap);\n'
                '  static long (*real)(long, ...);\n  if (!real) real = (long (*)(long, ...))dlsym(RTLD_NEXT, "syscall");\n'
                '  if (n == 444 && a[0] == 0 && a[1] == 0 && a[2] == 1) return 1;\n'
                '  if (n == 444 && a[0] != 0 && (a[1] != 8 || (*(uint64_t *)a[0] >> 13))) { errno = EINVAL; return -1; }\n'
                '  return real(n, a[0], a[1], a[2], a[3], a[4], a[5]);\n}\n')
    so = os.path.join(sd, "abi1.so")
    cc = subprocess.run(["cc", "-shared", "-fPIC", "-O2", "-o", so, os.path.join(sd, "abi1.c"), "-ldl"], capture_output=True, text=True)
    if not check("refer: ABI 1 shim compiled", cc.returncode == 0, cc.stderr[-300:]):
        return
    d = Daemon("refer-abi1", cmd=lambda k: ["/usr/bin/env", "LD_PRELOAD=" + so, BIN, "--init", k])
    if not check("refer: daemon up with the ABI 1 shim", d.pid and started(d, "main"), d.err()):
        return
    s = d.status()
    check("refer: ... status says landlock_abi 1 and has the landlock_warning line",
          s.get("landlock_abi") == "1" and "landlock_warning" in s, s.get("landlock_abi"))
    r = d.ctl("start " + config(d.dir, "p1", ["refer", "/out", "p1", json.dumps(tmpops)]))
    got = refer_results(d, "p1")
    check("refer: ABI 1: the proc starts (no EINVAL), cross-dir rename EXDEV as before, mknod EACCES",
          r[1] == "done" and refer_want(got, {"rename /tmp/x/f /tmp/y/f": "err EXDEV", "link /tmp/y/f /tmp/x/g": "err ENOENT",
                                              "blk /tmp/x/b": "err EACCES"}, "abi1")[0], (r, got))
    locks = d.fact("p1", "locks")
    check("refer: ... its locks say no refer (needs ABI 2)", "no refer (needs ABI 2): cross-directory rename and link fail with EXDEV"
          in locks and "refer: cross-directory" not in locks, locks)
    d.stop()


def t_refer2():
    """REFER 審查（fable 只讀，11-29）L-1：只手動量過的幾條補成測試——ctl mount 後來加的掛載、start -in 的 child、從根外面來的
    stdio fd、/proc 與 /dev、蓋單一個檔的唯讀 bind、locks.landlock true 的 init 在 /aos 與 /cgroup、蓋住的地方放了東西；
    外加舊的中風險 M-1（多層的遮罩可以靠改上層夾的名字繞過）：11-29 使用者第 1 題乙之後這種設定起不來（以前照當時的行為寫、標 KNOWN M-1）。"""
    d = Daemon("refer2")
    if not check("refer2: daemon up", d.pid and started(d, "main"), d.err()):
        return
    abi = int(d.status().get("landlock_abi", "0"))
    if abi < 2:
        check("refer2: (skip) this Linux is ABI %d (no REFER)" % abi, True)
        d.stop()
        return
    h = os.path.join(host_dir("refer2"), "h")
    for p in ("rw/b", "rw/hid2", "rw/hid3", "rw/sub/git/hooks", "rw/sub2/hid", "rw/top", "late/a", "late/b", "lro/a",
              "cover3", "gitro/hooks", "ro1", "pa/sub/a", "pa/sub/b", "pa2", "pacov/d"):
        os.makedirs(os.path.join(h, p), exist_ok=True)
    for p, t in (("rw/hid2/secret", "orig"), ("rw/hid3/secret", "orig"), ("cover3/secret", "cover"), ("rw/onefile", "x"),
                 ("ro1/onefile", "ro"), ("lro/a/f", "x"), ("late/a/f", "x"), ("rw/sub2/hid/secret", "orig"),
                 ("gitro/hooks/pre-commit.sample", "sample"), ("pacov/f", "x"), ("pa/sub/a/f", "x")):
        with open(os.path.join(h, p), "w") as f:
            f.write(t)
    ns = base_ns(d.dir) + [bind(h + "/rw", "/w", True)]
    go = os.path.join(d.dir, "lm.go")

    # 1. ctl mount 後來加的掛載：/late（-w）裡跨夾行；/late 到 /w、/tmp EXDEV；/w 底下後來掛的唯讀：搬出來 EXDEV、掛載點 EBUSY
    ops = [["wait", "/out/lm.go"],
           ["rename", "/late/a/f", "/late/b/f"], ["link", "/late/b/f", "/late/a/g"], ["rename", "/late/a", "/late/b/a"],
           ["file", "/late/x"], ["rename", "/late/x", "/w/x"], ["link", "/late/x", "/w/x"], ["rename", "/late/x", "/tmp/x"],
           ["link", "/late/x", "/tmp/x"], ["file", "/w/y"], ["rename", "/w/y", "/late/y"],
           ["rename", "/w/lro/a/f", "/w/b/f"], ["link", "/w/lro/a/f", "/w/b/f"], ["rename", "/w/lro/a/f", "/w/lro/f"],
           ["rename", "/w/lro", "/w/b/lro"], ["rename", "/w/lro", "/w/lro2"]]
    r = d.ctl("start " + config(d.dir, "lm", ["refer", "/out", "lm", json.dumps(ops)], ns=ns))
    r1 = d.ctl("mount lm -w %s /late" % (h + "/late"))
    r2 = d.ctl("mount lm %s /w/lro" % (h + "/lro"))
    write_json(go, "go")
    got = refer_results(d, "lm")
    check("refer2: ctl mount -w /late and ro /w/lro after start: done", r == r1 == r2 == (0, "done", "-"), (r, r1, r2))
    check("refer2: ... cross-dir rename, link, dir move inside the late -w mount: ok", *refer_want(got, {
        "rename /late/a/f /late/b/f": "ok", "link /late/b/f /late/a/g": "ok", "rename /late/a /late/b/a": "ok"}, "late"))
    check("refer2: ... seen from the host", os.path.exists(h + "/late/b/f") and os.path.exists(h + "/late/b/a/g") and
          os.stat(h + "/late/b/f").st_ino == os.stat(h + "/late/b/a/g").st_ino)
    check("refer2: ... late mount <-> /w and /tmp: rename and link EXDEV", *refer_want(got, {
        "rename /late/x /w/x": "err EXDEV", "link /late/x /w/x": "err EXDEV", "rename /late/x /tmp/x": "err EXDEV",
        "link /late/x /tmp/x": "err EXDEV", "rename /w/y /late/y": "err EXDEV"}, "latex"))
    check("refer2: ... late read-only mount under /w: out EXDEV, inside EROFS, its mount point EBUSY", *refer_want(got, {
        "rename /w/lro/a/f /w/b/f": "err EXDEV", "link /w/lro/a/f /w/b/f": "err EXDEV", "rename /w/lro/a/f /w/lro/f": "err EROFS",
        "rename /w/lro /w/b/lro": "err EBUSY", "rename /w/lro /w/lro2": "err EBUSY"}, "lro"))
    d.ctl("kill lm KILL")

    # 2. start -in 的 child：在它 rw bind 的 parent 夾裡跨夾行；到 /tmp、/out、另一個抄來的掛載 EXDEV；抄來的唯讀遮罩 EROFS；mknod EACCES
    # 可寫來源不能巢狀之後：parent 的 /w 改成 pa/sub、child 綁整個 /w（同一個夾，不算巢狀）；以前 /w＝pa、child 綁 /w/sub 到 /c
    pns = base_ns(d.dir) + [bind(h + "/pa/sub", "/w", True), bind(h + "/pa2", "/w2", True), bind(h + "/pacov", "/w/cov")]
    r = d.ctl("start " + config(d.dir, "pa", ["refer", "/out", "pa", "[]"], ns=pns))
    cops = [["rename", "/c/a/f", "/c/b/f"], ["link", "/c/b/f", "/c/a/g"], ["file", "/c/x"],
            ["rename", "/c/x", "/tmp/x"], ["link", "/c/x", "/tmp/x"], ["rename", "/c/x", "/out/ch-x"], ["link", "/c/x", "/out/ch-x"],
            ["rename", "/c/x", "/w2/x"], ["link", "/c/x", "/w2/x"], ["rename", "/c/x", "/w/x"],
            ["rename", "/w/cov/f", "/w/cov/d/f"], ["link", "/w/cov/f", "/w/cov/d/g"], ["blk", "/c/blk"], ["blk", "/tmp/blk"]]
    rc = d.ctl("start -in pa " + kid(d, "ch", ["refer", "/out", "ch", json.dumps(cops)], [bind("/w", "/c", True)]))
    got = refer_results(d, "ch")
    check("refer2: start -in child with an rw bind of the parent's dir: started", r == rc == (0, "done", "-"), (r, rc, d.err()[-300:]))
    check("refer2: ... cross-dir rename and link in its rw bind: ok (host sees it)", refer_want(got, {
        "rename /c/a/f /c/b/f": "ok", "link /c/b/f /c/a/g": "ok"}, "ch")[0] and os.path.exists(h + "/pa/sub/b/f") and
          os.stat(h + "/pa/sub/b/f").st_ino == os.stat(h + "/pa/sub/a/g").st_ino, got)
    check("refer2: ... child bind -> /tmp, /out, another copied mount (/w2, and /w of the same host dir): EXDEV", *refer_want(got, {
        "rename /c/x /tmp/x": "err EXDEV", "link /c/x /tmp/x": "err EXDEV", "rename /c/x /out/ch-x": "err EXDEV",
        "link /c/x /out/ch-x": "err EXDEV", "rename /c/x /w2/x": "err EXDEV", "link /c/x /w2/x": "err EXDEV",
        "rename /c/x /w/x": "err EXDEV"}, "chx"))
    check("refer2: ... the parent's read-only cover, copied: EROFS; mknod EACCES", *refer_want(got, {
        "rename /w/cov/f /w/cov/d/f": "err EROFS", "link /w/cov/f /w/cov/d/g": "err EROFS",
        "blk /c/blk": "err EACCES", "blk /tmp/blk": "err EACCES"}, "chro"))
    d.ctl("kill pa KILL")

    # 3. 從根外面來的 stdio fd：linkat(/proc/self/fd/N, AT_SYMLINK_FOLLOW) 到 /out、/tmp 都 EXDEV
    # 4. /proc、/dev：連出來 EXDEV；/dev 裡搬、連 EROFS
    # 5. 蓋單一個檔的唯讀 bind：link EXDEV、rename EBUSY
    # 7. 蓋住的地方放了東西：tmpfs 蓋 /w/hid2、proc 在 tmpfs 裡放同名的檔；唯讀 bind（有同名的檔）蓋 /w/hid3
    sops = [["flink", "/proc/self/fd/%d" % i, "%s/fd%d-%s" % (where, i, where[1:])] for i in (0, 1, 2) for where in ("/out", "/tmp")]
    sops += [["link", "/proc/self/status", "/tmp/ps"], ["rename", "/proc/self/status", "/tmp/ps"], ["link", "/dev/null", "/tmp/dn"],
             ["rename", "/dev/null", "/tmp/dn"], ["link", "/dev/null", "/dev/shm/dn"], ["rename", "/dev/null", "/dev/shm/dn"],
             ["link", "/dev/null", "/dev/dn"], ["rename", "/dev/null", "/dev/dn"],
             ["link", "/w/onefile", "/w/b/of"], ["rename", "/w/onefile", "/w/b/of"], ["rename", "/w/onefile", "/w/of"],
             ["put", "/w/hid2/secret", "mine"], ["link", "/w/hid2/secret", "/w/b/s2"], ["rename", "/w/hid2/secret", "/w/b/s2"],
             ["link", "/w/hid3/secret", "/w/b/s3"], ["rename", "/w/hid3/secret", "/w/b/s3"]]
    sns = ns + [bind(h + "/ro1/onefile", "/w/onefile"), ent("tmpfs", "/w/hid2"), bind(h + "/cover3", "/w/hid3")]
    r = d.ctl("start " + config(d.dir, "sf", ["refer", "/out", "sf", json.dumps(sops)], ns=sns,
                                stdout=os.path.join(d.dir, "sf.out"), stderr=os.path.join(d.dir, "sf.err")))
    got = refer_results(d, "sf")
    check("refer2: stdio fds opened outside its root (0 /dev/null, 1 and 2 files): linkat via /proc/self/fd into /out, /tmp: EXDEV",
          r == (0, "done", "-") and refer_want(got, {"flink /proc/self/fd/%d %s/fd%d-%s" % (i, w, i, w[1:]): "err EXDEV"
                                                     for i in (0, 1, 2) for w in ("/out", "/tmp")}, "fd")[0], (r, got))
    check("refer2: ... nothing was linked on the host", not [n for n in os.listdir(d.dir) if n.startswith("fd")])
    check("refer2: /proc and /dev -> /tmp: EXDEV; inside /dev: EROFS", *refer_want(got, {
        "link /proc/self/status /tmp/ps": "err EXDEV", "rename /proc/self/status /tmp/ps": "err EXDEV",
        "link /dev/null /tmp/dn": "err EXDEV", "rename /dev/null /tmp/dn": "err EXDEV",
        "link /dev/null /dev/dn": "err EROFS", "rename /dev/null /dev/dn": "err EROFS"}, "pd"))
    check("refer2: ... /dev/shm (if there is one) is another mount or read-only: not ok", got.get("link /dev/null /dev/shm/dn", "x") != "ok"
          and got.get("rename /dev/null /dev/shm/dn", "x") != "ok", (got.get("link /dev/null /dev/shm/dn"),
                                                                      got.get("rename /dev/null /dev/shm/dn")))
    check("refer2: read-only bind over a single file in /w: link EXDEV, rename EBUSY (cross-dir and same-dir)", *refer_want(got, {
        "link /w/onefile /w/b/of": "err EXDEV", "rename /w/onefile /w/b/of": "err EBUSY", "rename /w/onefile /w/of": "err EBUSY"}, "one"))
    check("refer2: hidden path with something in the cover: the name is the cover's file (tmpfs: written there, link and rename "
          "EXDEV; ro bind: link and rename EXDEV)", *refer_want(got, {
              "put /w/hid2/secret mine": "ok", "link /w/hid2/secret /w/b/s2": "err EXDEV", "rename /w/hid2/secret /w/b/s2": "err EXDEV",
              "link /w/hid3/secret /w/b/s3": "err EXDEV", "rename /w/hid3/secret /w/b/s3": "err EXDEV"}, "hid"))
    check("refer2: ... the hidden originals are untouched on the host, nothing landed in /w/b",
          read(h + "/rw/hid2/secret") == "orig" and read(h + "/rw/hid3/secret") == "orig" and read(h + "/cover3/secret") == "cover"
          and read(h + "/rw/onefile") == "x" and not os.listdir(h + "/rw/b"), os.listdir(h + "/rw/b"))

    # 8. 舊的中風險 M-1（遮罩不在可寫掛載的根正下方時，改上一層夾的名字就把遮罩帶走）：11-29 使用者第 1 題乙，這種設定起不來
    # （以前這兩條照「現在的行為」寫、標 KNOWN M-1、繞得過去＝PASS）。遮罩在根正下方的（/w/top）照起、掛載點搬不動
    for name, entry, at in (("m1", bind(h + "/gitro", "/w/sub/git"), "/w/sub/git"), ("m1t", ent("tmpfs", "/w/sub2/hid"), "/w/sub2/hid")):
        r = d.ctl("start " + config(d.dir, name, ["refer", "/out", name, "[]"], ns=ns + [entry]))
        check("refer2: M-1 layout (%s 2 levels below the writable /w) cannot start: ConfigBad, says how to fix (%s)" % (at, r[2]),
              r[0] == errno.EIO and (r[2] or "").startswith("ConfigBad mount at " + at + " is 2 levels below /w") and
              "first level" in r[2] and not os.path.exists(d.root + "/procs/" + name), r)
    check("refer2: ... nothing was written on the host", not os.path.exists(h + "/rw/sub/git/hooks/pre-commit") and
          read(h + "/rw/sub2/hid/secret") == "orig" and sorted(os.listdir(h + "/rw/sub2/hid")) == ["secret"])
    mops = [["rename", "/w/top", "/w/top.old"], ["rename", "/w/top", "/w/b/top"]]
    r = d.ctl("start " + config(d.dir, "m1s", ["refer", "/out", "m1s", json.dumps(mops)], ns=ns + [ent("tmpfs", "/w/top")]))
    got = refer_results(d, "m1s")
    check("refer2: M-1 safe shape: a cover directly under the writable mount root (/w/top) starts and does not move (EBUSY)",
          r == (0, "done", "-") and refer_want(got, {"rename /w/top /w/top.old": "err EBUSY", "rename /w/top /w/b/top": "err EBUSY"}, "top")[0],
          (r, got))
    d.ctl("kill m1s KILL")
    d.stop()

    # 6. locks.landlock true 的 init：/aos（FUSE）裡跨夾 EACCES、/cgroup 裡 EPERM，一個都沒成
    iops = [["rename", "/aos/procs/main/name", "/aos/.aos/name"], ["link", "/aos/status", "/aos/procs/main/st"],
            ["rename", "/aos/procs/main", "/aos/.aos/main"],
            ["rename", "/cgroup/daemon/cgroup.procs", "/cgroup/p-main-*/cp"], ["link", "/cgroup/cgroup.procs", "/cgroup/daemon/cp"],
            ["rename", "/cgroup/daemon", "/cgroup/p-main-*/daemon"]]
    d = Daemon("refer2-il", ["irefer", "/out", json.dumps(iops)], init_extra={"locks": {"landlock": True}})
    if not check("refer2: daemon up (init locks.landlock true)", d.pid and started(d, "main"), d.err()):
        return
    got = refer_results(d, "irefer")
    check("refer2: init with locks.landlock true: cross-dir rename and link in /aos (FUSE): EACCES", *refer_want(got, {
        "rename /aos/procs/main/name /aos/.aos/name": "err EACCES", "link /aos/status /aos/procs/main/st": "err EACCES",
        "rename /aos/procs/main /aos/.aos/main": "err EACCES"}, "aos"))
    if d.status().get("cgroup", "off").startswith("off"):
        check("refer2: (skip) /cgroup: cgroup off", True)
    else:
        check("refer2: ... in /cgroup: EPERM", *refer_want(got, {
            "rename /cgroup/daemon/cgroup.procs /cgroup/p-main-*/cp": "err EPERM", "link /cgroup/cgroup.procs /cgroup/daemon/cp": "err EPERM",
            "rename /cgroup/daemon /cgroup/p-main-*/daemon": "err EPERM"}, "cg"))
    check("refer2: ... nothing succeeded", got and "ok" not in got.values(), got)
    d.stop()


def t_cover():
    """可寫掛載裡的掛載要在它的第一層（舊的中風險 M-1，使用者 11-29 第 1 題乙）：起動、ctl mount、start -in 時，放在可寫掛載
    （rw bind、可寫的 tmpfs）裡、離它的根兩層以上的掛載一律拒；ctl mount -w 會蓋住底下已經有的掛載也拒。"""
    d = Daemon("cover")
    if not check("cover: daemon up", d.pid and started(d, "main"), d.err()):
        return
    h = host_dir("cover")   # 不放在 d.dir（可寫的 /out）底下：可寫來源不能巢狀（t_nestsrc）
    for p in ("rw/sub/git/hooks", "rw/a/b/s", "rw/d", "rw/top", "rw/git", "gitro/hooks", "ro/a/b", "ro/a/c", "x", "rr", "rw2", "rw/l0/git"):
        os.makedirs(os.path.join(h, p), exist_ok=True)
    write_json(h + "/rw/d/onefile", "x")
    write_json(h + "/onefile", "ro")
    write_json(h + "/gitro/hooks/pre-commit.sample", "sample")
    os.symlink("l0", h + "/rw/lnk")
    ns = base_ns(d.dir) + [bind(h + "/rw", "/w", True)]

    def refused(r, at, top):
        return (r[0] == errno.EIO and r[1] == "failed" and ("mount at %s " % at) in (r[2] or "") and
                ("below %s" % top) in (r[2] or "") and "first level" in (r[2] or ""))

    def start(name, extra, base=None):
        return d.ctl("start " + config(d.dir, name, ["sleep"], ns=(base or ns) + extra))

    r = start("c2", [bind(h + "/gitro", "/w/sub/git")])
    check("cover: read-only bind 2 levels below the writable /w (/w/sub/git) -> cannot start (%s)" % r[2],
          refused(r, "/w/sub/git", "/w") and "/w/sub" in r[2] and "onto themselves" in r[2] and not os.path.exists(d.root + "/procs/c2"), r)
    r = start("c3", [ent("tmpfs", "/w/a/b/s")])
    check("cover: tmpfs 3 levels below /w (/w/a/b/s) -> cannot start; the message names both folders on the way (%s)" % r[2],
          refused(r, "/w/a/b/s", "/w") and "/w/a" in r[2] and "/w/a/b" in r[2], r)
    r = start("cf", [bind(h + "/onefile", "/w/d/onefile")])
    check("cover: read-only bind over a single file 2 levels below /w -> cannot start (%s)" % r[2], refused(r, "/w/d/onefile", "/w"), r)
    r = start("crw", [bind(h + "/rw2", "/w/a/b", True)])
    check("cover: a writable bind 2 levels below /w counts too -> cannot start (%s)" % r[2], refused(r, "/w/a/b", "/w"), r)
    # daemon 自己開的 tmpfs（每次起都是新的、主機看不到）不算可寫掛載（審查 6b0b00618 第 1 條）；主機上的 tmpfs 照算：
    # h 在 TMP（主機的 /tmp，多半是 tmpfs）底下，上面 /w 的那幾項就是可寫 bind 一塊主機 tmpfs 的夾，照樣拒
    r = start("ctmp", [bind(h + "/x", "/tmp/a/b"), ent("tmpfs", "/s"), bind(h + "/x", "/s/a/b/c"), ent("tmpfs", "/s/d/e")])
    check("cover: deep mounts in the daemon's own fresh tmpfs (/tmp/a/b, /s/a/b/c, /s/d/e) -> starts", r == (0, "done", "-"), r)
    r = start("csl", [symlink("w", "/lw"), ent("tmpfs", "/lw/a/s")])
    check("cover: a config symlink on the way (/lw -> w, tmpfs at /lw/a/s lands at /w/a/s) -> cannot start, the mount point is not "
          "made on the host (%s)" % r[2],
          refused(r, "/w/a/s", "/w") and "given as /lw/a/s" in r[2] and not os.path.exists(h + "/rw/a/s"), r)
    r = start("csh", [bind(h + "/gitro", "/w/lnk/git")])
    check("cover: a symlink in the host folder on the way (H/lnk -> l0, ro bind at /w/lnk/git lands at /w/l0/git) -> cannot start (%s)" % r[2],
          refused(r, "/w/l0/git", "/w"), r)
    r = start("ok1", [bind(h + "/gitro", "/w/git"), ent("tmpfs", "/w/top"), bind(h + "/onefile", "/w/d0")])
    check("cover: covers at the first level of /w (ro bind, tmpfs, single file) -> starts", r == (0, "done", "-"), r)
    r = start("ok2", [bind(h + "/ro", "/r"), ent("tmpfs", "/r/a/b"), ent("tmpfs", "/x/y/z")])
    check("cover: deep mounts on a read-only bind (/r/a/b) and on the read-only root (/x/y/z) -> starts", r == (0, "done", "-"), r)
    # 照錯誤訊息改：中間那層自己是可寫的 bind（在 /w 的第一層），遮罩落在它的第一層；改名搬不動、寫不進去
    mops = [["rename", "/w/sub", "/w/sub.old"], ["rename", "/w/sub/git", "/w/sub/git2"], ["mkdir", "/w/sub/x"],
            ["put", "/w/sub/git/hooks/pre-commit", "evil"]]
    r = d.ctl("start " + config(d.dir, "fix", ["refer", "/out", "fix", json.dumps(mops)],
                                ns=ns + [bind(h + "/rw/sub", "/w/sub", True), bind(h + "/gitro", "/w/sub/git")]))
    got = refer_results(d, "fix")
    check("cover: the fix the message gives (writable bind at /w/sub, ro bind at /w/sub/git) -> starts; renames EBUSY, write EROFS",
          r == (0, "done", "-") and refer_want(got, {
              "rename /w/sub /w/sub.old": "err EBUSY", "rename /w/sub/git /w/sub/git2": "err EBUSY", "mkdir /w/sub/x": "ok",
              "put /w/sub/git/hooks/pre-commit evil": "err EROFS"}, "fix")[0] and not os.path.exists(h + "/rw/sub/git/hooks/pre-commit"),
          (r, got))
    # ctl mount
    r0 = start("lm", [bind(h + "/ro", "/r"), ent("tmpfs", "/r/a/b"), ent("tmpfs", "/q/a/b")])
    r = d.ctl("mount lm %s /w/sub/new" % (h + "/x"))
    check("cover: ctl mount 2 levels below /w -> refused, the mount point is not made (%s)" % r[2],
          r0 == (0, "done", "-") and refused(r, "/w/sub/new", "/w") and r[2].startswith("MountFailed") and
          not os.path.exists(h + "/rw/sub/new"), (r0, r))
    r = d.ctl("mount lm -w %s /w/a/new" % (h + "/x"))
    check("cover: ctl mount -w 2 levels below /w -> refused (%s)" % r[2], refused(r, "/w/a/new", "/w") and not os.path.exists(h + "/rw/a/new"), r)
    r = d.ctl("mount lm %s /tmp/a/new" % (h + "/x"))
    r2 = d.ctl("mount lm -w %s /tmp/b/c/new" % (h + "/rr"))
    check("cover: ctl mount 2 levels below its own tmpfs /tmp -> done (ro and -w)", r == (0, "done", "-") and r2 == (0, "done", "-"), (r, r2))
    r = d.ctl("mount lm %s /w/new" % (h + "/x"))
    r2 = d.ctl("mount lm %s /r/a/c" % (h + "/x"))
    check("cover: ctl mount at the first level of /w -> done; 2 levels down on the read-only bind /r (/r/a/c) -> done",
          r == (0, "done", "-") and r2 == (0, "done", "-"), (r, r2))
    r = d.ctl("mount lm -w %s /q/a" % (h + "/rr"))
    check("cover: ctl mount -w above a mount that is already there (/q/a over the tmpfs at /q/a/b) -> refused (%s)" % r[2],
          r[0] == errno.EIO and "/q/a/b" in (r[2] or "") and "would hide" in (r[2] or ""), r)
    r = d.ctl("mount lm -w %s /q" % (h + "/rr"))
    check("cover: ... and two levels up (/q) -> refused (%s)" % r[2], r[0] == errno.EIO and "would hide" in (r[2] or ""), r)
    r = d.ctl("mount lm -w %s /r" % (h + "/rr"))
    check("cover: ctl mount -w on top of an existing mount (/r) that has mounts under it (/r/a/b) -> refused (%s)" % r[2],
          r[0] == errno.EIO and "would hide" in (r[2] or "") and "/r/a/" in (r[2] or ""), r)
    r = d.ctl("mount lm -w %s /q/a/b" % (h + "/rr"))
    check("cover: ctl mount -w right on the existing tmpfs at /q/a/b (same point, nothing below) -> done", r == (0, "done", "-"), r)
    d.ctl("kill lm KILL")
    # start -in：parent 的可寫 /w 抄到 child；child 自己的掛載在裡面兩層 -> 拒，一層 -> 行
    r = start("pa", [])
    r1 = d.ctl("start -in pa " + kid(d, "k2", ["sleep"], [ent("tmpfs", "/w/sub/y")]))
    r2 = d.ctl("start -in pa " + kid(d, "k1", ["sleep"], [ent("tmpfs", "/w/y")]))
    check("cover: start -in: the child's tmpfs 2 levels below the parent's writable /w -> refused (%s); 1 level -> starts" % r1[2],
          r == (0, "done", "-") and refused(r1, "/w/sub/y", "/w") and r2 == (0, "done", "-"), (r, r1, r2))
    # child 的 /tmp 是蓋在 parent 那塊上的新 tmpfs（parent 的 tmpfs 本來就不能綁給 child）：深的照樣可以
    r1 = d.ctl("start -in pa " + kid(d, "k4", ["sleep"], [ent("tmpfs", "/tmp/a/b"), bind("/usr", "/tmp/c/d/u")]))
    check("cover: start -in: deep mounts in the child's fresh tmpfs over the parent's /tmp -> starts", r1 == (0, "done", "-"), r1)
    # 可寫來源不能巢狀之後：child 的 rw bind 要掛在 /w/sub 自己的位置（以前掛在 /c）
    r1 = d.ctl("start -in pa " + kid(d, "k3", ["sleep"], [bind("/w/sub", "/w/sub", True), bind("/usr", "/w/sub/a/u")]))
    check("cover: start -in: the child's own writable bind /w/sub (of the parent's /w/sub) with a bind 2 levels below it -> refused (%s)" % r1[2],
          refused(r1, "/w/sub/a/u", "/w/sub"), r1)
    d.stop()


def t_submnt():
    """可寫 bind 帶進來的子掛載也照第一層規則（審查 6b0b00618 第 2 條）：daemon 跑在別人開的 mount namespace 裡（這裡用
    unshare -Urm 先在 H/a/b 掛一塊 tmpfs），H 底下的掛載在 daemon 那份裡是鎖住的，不帶底下的複製被拒（EINVAL）、改連底下的一起
    複製：rw 綁 H 到 /w，那塊在 /w/a/b（兩層）-> 拒；綁 H/a（那塊在第一層）-> 可以；ctl mount -w 一樣拒、拒了不留掛載。"""
    h = host_dir("submnt")
    for q in ("a/b", "x"):
        os.makedirs(os.path.join(h, q), exist_ok=True)
    for f in ("go", "done"):
        if os.path.exists(os.path.join(h, f)):
            os.unlink(os.path.join(h, f))
    d = Daemon("submnt", cmd=lambda k: ["unshare", "-Urm", "--propagation", "shared", "sh", "-c", 'mount -t tmpfs sub "$0/a/b" && { (i=0; while [ ! -e "$0/go" ] && [ $i -lt 400 ]; '
                 'do sleep 0.05; i=$((i+1)); done; [ -e "$0/go" ] && t=$(cat "$0/go") && n=0 && while [ $n -lt 64 ]; do '
                 'mount -t tmpfs -o mode=1777 l1 "$0/x" || break; [ "$(stat -c %d "$0/x")" = "$t" ] && touch "$0/done" && break; '
                 'n=$((n+1)); done) & '
                 'exec "$1" --init "$2"; }', h, BIN, k])
    if not check("submnt: daemon up inside unshare -Urm with a tmpfs at H/a/b", d.pid and started(d, "main"), d.err()):
        d.stop()
        return
    ns = base_ns(d.dir)
    r = d.ctl("start " + config(d.dir, "deep", ["sleep"], ns=ns + [bind(h, "/w", True)]))
    check("submnt: rw bind of H brings the mount at H/a/b along, 2 levels below /w -> cannot start (%s)" % r[2],
          r[0] == errno.EIO and "brings along the mount at /w/a/b" in (r[2] or "") and r[2].startswith("ConfigBad"), r)
    r = d.ctl("start " + config(d.dir, "one", ["sleep"], ns=ns + [bind(h + "/a", "/w", True)]))
    check("submnt: rw bind of H/a (the mount at its first level) -> starts", r == (0, "done", "-"), r)
    r = d.ctl("start " + config(d.dir, "ro", ["sleep"], ns=ns + [bind(h, "/w")]))
    check("submnt: read-only bind of H (mount 2 levels down, nothing writable) -> starts", r == (0, "done", "-"), r)
    r = d.ctl("mount ro -w %s /m" % h)
    mi = read("/proc/%d/mountinfo" % d.hostpid("ro")) or ""
    check("submnt: ctl mount -w of H -> refused, and nothing is left mounted at /m (%s)" % r[2],
          r[0] == errno.EIO and r[2].startswith("MountFailed") and "brings along" in r[2] and " /m " not in mi and " /m/" not in mi, (r, mi))
    # 審查 L2：唯讀 bind 帶進來的子掛載（主機那邊可寫的 tmpfs）也是唯讀（attach 用 AT_RECURSIVE 設 RDONLY）
    row = [l.split() for l in mi.splitlines() if len(l.split()) > 5 and l.split()[4] == "/w/a/b"]
    check("submnt: the mount brought along under the read-only bind of H (/w/a/b, a writable tmpfs outside) is read-only too",
          len(row) == 1 and row[0][5].split(",")[0] == "ro", row)
    # 審查 L1：ctl umount 卸掉設定裡的 tmpfs 之後，它的 dev 號碼不再算 daemon 開的。daemon 那份 namespace 裡接著新開一塊 tmpfs
    #（多半拿到剛放出來的同一個號碼），-w 綁進來；在它裡面兩層要拒（舊的照「daemon 自己的 tmpfs」放行）
    r = d.ctl("start " + config(d.dir, "um", ["sleep"], ns=ns + [ent("tmpfs", "/s")]))
    mi = read("/proc/%d/mountinfo" % d.hostpid("um")) or ""
    sdev = [l.split()[2] for l in mi.splitlines() if len(l.split()) > 4 and l.split()[4] == "/s"]
    r1 = d.ctl("umount um /s")
    # daemon 起之前留在它那份 namespace 裡的 sh 看到 go，就在 H/x 一塊一塊疊新的 tmpfs，直到拿到 /s 放出來的那個號碼（寫 done）
    if sdev:
        with open(h + "/go", "w") as f:
            f.write("%d" % os.makedev(*map(int, sdev[0].split(":"))))
    for _ in range(100):
        if os.path.exists(h + "/done"):
            break
        time.sleep(0.05)
    made = os.path.exists(h + "/done")
    r2 = d.ctl("mount um -w %s /m" % (h + "/x"))
    mi = read("/proc/%d/mountinfo" % d.hostpid("um")) or ""
    mdev = [l.split()[2] for l in mi.splitlines() if len(l.split()) > 4 and l.split()[4] == "/m"]
    r3 = d.ctl("mount um /usr /m/a/b")
    r4 = d.ctl("mount um /usr /tmp/a/b")
    check("submnt: after ctl umount of the config tmpfs /s (dev %s), a host tmpfs bound -w at /m (dev %s%s): a mount 2 levels "
          "below /m -> refused (%s); 2 levels below its own /tmp -> still done" % (sdev, mdev, ", the same number" if sdev == mdev else ", NOT the same", r3[2]),
          r == (0, "done", "-") and r1 == (0, "done", "-") and made and sdev == mdev and r2 == (0, "done", "-") and
          r3[0] == errno.EIO and "below /m" in (r3[2] or "") and r4 == (0, "done", "-"), (r, r1, made, r2, r3, r4))
    d.stop()


def t_landed():
    """第 3 輪審查（a3cc85330）的 L-1 與 L-3。
    L-1：ctl mount 時那隻一直把 /w/x 改名成 /w/y、再建一個空的 /w/x（再換回來）：新掛載可能落在 /w/y（還是第一層，第一層規則照守），
    舊版照樣回 done、記在 /w/x、之後卸不掉。現在掛上之後照 fd 對落點，不是 DST 就卸掉再拒。有時間差、抓不準，最多試 300 次（20 秒）：
    要一次「done 卻落在別處」都沒有、done 的都卸得掉。
    L-3：start -in 時 daemon 蓋在 parent 的 tmpfs 上的新 tmpfs（parent 設定裡的 /s、child 的 /tmp）ctl umount 不准卸（卸了 parent 那塊
    就露給 child）；child 自己設定裡的 tmpfs 照樣卸得掉。"""
    d = Daemon("landed")
    if not check("landed: daemon up", d.pid and started(d, "main"), d.err()):
        return
    h = host_dir("landed")
    for q in ("rw/x", "src"):
        os.makedirs(os.path.join(h, q), exist_ok=True)
    ns = base_ns(d.dir) + [bind(h + "/rw", "/w", True)]
    gen = [0]

    def fresh():
        if gen[0]:
            hp = d.hostpid("sw%d" % gen[0])
            d.ctl("kill sw%d KILL" % gen[0])
            wait_for(lambda: gone(hp), 3)
        if os.path.isdir(h + "/rw/y"):   # 停在改名的半路：放回來
            try:
                os.rmdir(h + "/rw/x")
            except OSError:
                pass
            try:
                os.rename(h + "/rw/y", h + "/rw/x")
            except OSError:
                pass
        os.makedirs(h + "/rw/x", exist_ok=True)
        gen[0] += 1
        return d.ctl("start " + config(d.dir, "sw%d" % gen[0], ["swap", "/w/x", "/w/y"], ns=ns))

    r0 = fresh()
    stats = {"done": 0, "landed": 0, "other": 0, "wrong": 0, "residue": 0, "umount": 0}
    bad = []
    t0 = time.monotonic()
    for i in range(300):
        if time.monotonic() - t0 > 20:
            break
        nm = "sw%d" % gen[0]
        before = {l.split()[0] for l in (read("/proc/%d/mountinfo" % d.hostpid(nm)) or "").splitlines()}
        r = d.ctl("mount %s %s%s /w/x" % (nm, "-w " if i % 2 else "", h + "/src"))
        rows = [l.split() for l in (read("/proc/%d/mountinfo" % d.hostpid(nm)) or "").splitlines() if l.split()[0] not in before]
        pts = [x[4] for x in rows]
        if r[1] == "done" and pts != ["/w/x"]:
            stats["wrong"] += 1
            bad.append((r, pts))
            fresh()
            continue
        if r[1] != "done" and rows:
            stats["residue"] += 1
            bad.append((r, pts))
        if r[1] == "done":
            stats["done"] += 1
            u = d.ctl("umount %s /w/x" % nm)
            if u != (0, "done", "-"):
                stats["umount"] += 1
                bad.append(("umount", u))
                fresh()
        elif "landed at /w/y instead of /w/x" in (r[2] or ""):
            stats["landed"] += 1
        else:
            stats["other"] += 1
    check("landed: ctl mount at /w/x while the proc keeps swapping /w/x away to /w/y: never done with the mount somewhere else, "
          "nothing left after a refusal, every done one unmounts (%s)" % stats,
          r0 == (0, "done", "-") and stats["done"] > 0 and stats["wrong"] == 0 and stats["residue"] == 0 and stats["umount"] == 0,
          (r0, bad[:3]))
    d.ctl("kill sw%d KILL" % gen[0])
    # L-3
    r = d.ctl("start " + config(d.dir, "pa", ["refer", "/out", "pa", json.dumps([["put", "/s/parentfile", "p"]])],
                                ns=base_ns(d.dir) + [ent("tmpfs", "/s")]))
    got = refer_results(d, "pa")
    r1 = d.ctl("start -in pa " + kid(d, "k", ["sleep"], [ent("tmpfs", "/t")]))

    def at(name, point):
        return [l.split()[2] for l in (read("/proc/%d/mountinfo" % d.hostpid(name)) or "").splitlines() if l.split()[4] == point]
    s0, t0_ = at("k", "/s"), at("k", "/tmp")
    u1 = d.ctl("umount k /s")
    u2 = d.ctl("umount k /tmp")
    s1, t1 = at("k", "/s"), at("k", "/tmp")
    u3 = d.ctl("umount k /t")
    check("landed: start -in child: ctl umount of the fresh tmpfs the daemon put over the parent's /s and /tmp -> refused (%s), both "
          "still covered; its own config tmpfs /t -> unmounts" % u1[2],
          r == (0, "done", "-") and got.get("put /s/parentfile p") == "ok" and r1 == (0, "done", "-") and len(s0) == 2 and len(t0_) == 2 and
          u1[0] == errno.EIO and (u1[2] or "").startswith("UmountFailed") and "over the parent's tmpfs" in u1[2] and
          u2[0] == errno.EIO and "over the parent's tmpfs" in (u2[2] or "") and s1 == s0 and t1 == t0_ and u3 == (0, "done", "-") and
          at("k", "/t") == [], (r, got, r1, s0, t0_, u1, u2, s1, t1, u3))
    d.ctl("kill k KILL")
    d.ctl("kill pa KILL")
    # 第 4 輪審查 L-A：卸掉蓋著 scrub tmpfs 的上一層（parent 可寫綁的 /a，底下有 parent 的 tmpfs /a/t、daemon 蓋的新 tmpfs）之後，
    # 那塊新 tmpfs 的掛載 id 放出來，之後 ctl mount 新掛的會拿到；舊版 scrub_mnt 沒清，新掛的被當成「蓋在 parent tmpfs 上的」卸不掉。
    # 11-30（README「要使用者定的」第 11 條甲）起 child 從 parent 複製來的 /a 不准卸，改用 child 自己的 bind：parent 的 /a 綁到 /b，
    # 帶進來 parent 的 /a/t（在 /b/t，複製來的）與 daemon 蓋在上面的新 tmpfs；卸 /b 放出這兩個 id（copied_mnt 也要跟著清）
    for q in ("rwa/t", "m1", "m2", "m3", "m4", "m5", "m6"):
        os.makedirs(os.path.join(h, q), exist_ok=True)
    ra = d.ctl("start " + config(d.dir, "pa2", ["sleep"], ns=base_ns(d.dir) + [bind(h + "/rwa", "/a", True), ent("tmpfs", "/a/t")]))
    rk = d.ctl("start -in pa2 " + kid(d, "k2", ["sleep"], [bind("/a", "/b", True)]))

    def ids(name, point):
        return [l.split()[0] for l in (read("/proc/%d/mountinfo" % d.hostpid(name)) or "").splitlines() if l.split()[4] == point]
    scrub = ids("k2", "/b/t")
    ua = d.ctl("umount k2 /b")
    reused, ms, us = 0, [], []
    for i in range(1, 7):
        ms.append(d.ctl("mount k2 %s/m%d /m%d" % (h, i, i)))
        reused += len(set(ids("k2", "/m%d" % i)) & set(scrub))
    for i in range(1, 7):
        us.append(d.ctl("umount k2 /m%d" % i))
    check("landed: start -in child: after ctl umount of its own bind /b (with the parent's /a/t copied at /b/t and the fresh tmpfs over "
          "it under it), later ctl mounts unmount again even when they get a freed mount id (reused %d times)" % reused,
          ra == (0, "done", "-") and rk == (0, "done", "-") and len(scrub) == 2 and ua == (0, "done", "-") and ids("k2", "/b/t") == [] and
          all(m == (0, "done", "-") for m in ms) and all(u == (0, "done", "-") for u in us) and
          all(ids("k2", "/m%d" % i) == [] for i in range(1, 7)), (ra, rk, scrub, ua, reused, ms, us))
    d.ctl("kill k2 KILL")
    d.ctl("kill pa2 KILL")
    d.stop()


def t_umountin():
    """README「要使用者定的」第 11 條甲（使用者 11-30「都先按推薦」【擬】）：start -in 的 child 天空裡從 PARENT 複製來的掛載，
    ctl umount 一律不准卸——遮罩（蓋在夾、檔上的唯讀 bind）、不是遮罩的（唯讀、可寫的 bind）、child 自己的 bind 從 PARENT 帶進來的
    子掛載都一樣；照舊卸得掉的：child 自己設定的、之後 ctl mount 到 child 的（疊在複製來的上面的也是，卸掉的是上面那層）、
    不是在包裡起的 proc（PARENT 自己）的。認的是掛載 id（起 child 時記下），不是路徑字串。"""
    d = Daemon("umountin")
    if not check("umountin: daemon up", d.pid and started(d, "main"), d.err()):
        return
    h = host_dir("umountin")
    for q in ("proj/.git", "proj/sub", "data", "other", "own", "m"):
        os.makedirs(os.path.join(h, q), exist_ok=True)
    for f, text in (("proj/.git/config", "secret-git"), ("proj/secret.txt", "secret-file"), ("empty", ""), ("data/d", "data")):
        with open(os.path.join(h, f), "w") as fh:
            fh.write(text)
    os.symlink(".git", os.path.join(h, "proj", "lnk"))
    pns = base_ns(d.dir) + [bind(h + "/proj", "/w", True), bind(h + "/proj/.git", "/w/.git"), bind(h + "/empty", "/w/secret.txt"),
                            bind(h + "/data", "/data")]
    r = d.ctl("start " + config(d.dir, "pa", ["sleep"], ns=pns))
    # child 自己的：tmpfs /t、bind PARENT 的 /w 到 /cw（帶進來 PARENT 的 /w/.git、/w/secret.txt 兩個遮罩，在 /cw/.git、/cw/secret.txt）
    rk = d.ctl("start -in pa " + kid(d, "k", ["sleep"], [ent("tmpfs", "/t"), bind("/w", "/cw")]))
    check("umountin: PARENT with a rw /w, read-only covers on the folder /w/.git and the file /w/secret.txt, a read-only /data; "
          "a child started inside it with its own tmpfs /t and bind /w -> /cw",
          r == (0, "done", "-") and rk == (0, "done", "-"), (r, rk))

    def at(name, point):
        return [l.split()[0] for l in (read("/proc/%d/mountinfo" % d.hostpid(name)) or "").splitlines() if l.split()[4] == point]

    def refused(name, point, how):
        before = at(name, point)
        u = d.ctl("umount %s %s" % (name, point))
        after = at(name, point)
        check("umountin: child: ctl umount %s (%s) -> refused EIO UmountFailed, still mounted (%s)" % (point, how, u[2]),
              u[0] == errno.EIO and (u[2] or "").startswith("UmountFailed") and "copied from the parent" in (u[2] or "") and
              before and after == before, (u, before, after))

    # (a) 遮罩：夾上的、檔上的、跟著 child 自己的 bind 帶進來的
    refused("k", "/w/.git", "a read-only cover on a folder, copied from PARENT")
    refused("k", "/w/secret.txt", "a read-only cover on a file, copied from PARENT")
    refused("k", "/cw/.git", "PARENT's cover carried in under the child's own bind /cw")
    refused("k", "/cw/secret.txt", "PARENT's file cover carried in under the child's own bind /cw")
    # (b) 不是遮罩的：唯讀 bind、可寫 bind（它底下還有遮罩）、天空表的 /usr
    refused("k", "/data", "a read-only bind copied from PARENT, not a cover")
    refused("k", "/w", "PARENT's rw bind with covers under it")
    refused("k", "/usr", "the /usr bind copied from PARENT")
    # 路徑換個寫法也繞不過：經 symlink（/w/lnk -> .git）照舊 ELOOP；遮罩照在
    g0 = at("k", "/w/.git")
    u = d.ctl("umount k /w/lnk")
    check("umountin: child: ctl umount /w/lnk (a symlink to .git) -> EIO, the cover at /w/.git stays (%s)" % u[2],
          u[0] == errno.EIO and at("k", "/w/.git") == g0 and len(g0) == 1, (u, g0))
    # (c) 疊在複製來的上面：ctl mount 到 /data 之後，第一次 umount 卸上面那層（child 自己的），第二次拒（下面是 PARENT 的）
    d0 = at("k", "/data")
    m = d.ctl("mount k %s/other /data" % h)
    d1 = at("k", "/data")
    u1 = d.ctl("umount k /data")
    d2 = at("k", "/data")
    check("umountin: child: ctl mount over the copied /data, then ctl umount /data -> done, takes off only the one on top",
          m == (0, "done", "-") and len(d1) == len(d0) + 1 and u1 == (0, "done", "-") and d2 == d0, (m, d0, d1, u1, d2))
    refused("k", "/data", "after the one on top is gone, the copied one under it")
    # 照舊卸得掉的：child 自己設定的 tmpfs、自己設定的 bind（連帶進來的遮罩一起走）、ctl mount 到 child 的
    u = d.ctl("umount k /t")
    check("umountin: child: ctl umount /t (its own config tmpfs) -> done", u == (0, "done", "-") and at("k", "/t") == [], u)
    m = d.ctl("mount k %s/m /m" % h)
    u = d.ctl("umount k /m")
    check("umountin: child: ctl mount /m then ctl umount /m -> done", m == (0, "done", "-") and u == (0, "done", "-") and at("k", "/m") == [],
          (m, u))
    u = d.ctl("umount k /cw")
    check("umountin: child: ctl umount /cw (its own bind; PARENT's covers under it go with it) -> done",
          u == (0, "done", "-") and at("k", "/cw") == [] and at("k", "/cw/.git") == [], u)
    # 不是在包裡起的（PARENT 自己）：照以前
    u1 = d.ctl("umount pa /w/.git")
    u2 = d.ctl("umount pa /data")
    check("umountin: PARENT (not started inside another): ctl umount of its own /w/.git cover and /data -> done, as before",
          u1 == (0, "done", "-") and u2 == (0, "done", "-") and at("pa", "/w/.git") == [] and at("pa", "/data") == [], (u1, u2))
    check("umountin: ... and the child's copies are still there (the child's ns does not follow PARENT)",
          len(at("k", "/w/.git")) == 1 and len(at("k", "/data")) == 1, (at("k", "/w/.git"), at("k", "/data")))
    d.ctl("kill k KILL")
    d.ctl("kill pa KILL")
    d.stop()


def host_dir(test):
    """測試用的外面的夾，放在 d.dir 外面（d.dir 是 base_ns 裡可寫的 /out；可寫來源不能巢狀，見 t_nestsrc）。"""
    p = os.path.join(TMP, test + ".host")
    os.makedirs(p, exist_ok=True)
    return p


def t_nestsrc():
    """可寫來源不能巢狀【擬，main 加；可以單獨撤】（RESULT.md 的 A5）：一隻 proc 裡兩條可寫的 bind，一條的來源在另一條的來源底下，
    就拒——除非裡面那條正好掛在它的來源在外面那條裡出現的位置（同一個夾看兩次＝釘住，改名 EBUSY）。起動、ctl mount -w、start -in 都查。"""
    d = Daemon("nestsrc")
    if not check("nestsrc: daemon up", d.pid and started(d, "main"), d.err()):
        return
    hd = host_dir("nestsrc")
    P = hd + "/p"
    H = P + "/H"
    for q in ("H/git", "H/sub/git/hooks", "H/a/b/git"):
        os.makedirs(os.path.join(P, q), exist_ok=True)
    os.makedirs(hd + "/gitro/hooks", exist_ok=True)
    os.makedirs(hd + "/x", exist_ok=True)
    ns0 = base_ns(d.dir)

    def nested(r):
        return r[0] == errno.EIO and r[1] == "failed" and "writable sources may not be nested" in (r[2] or "")

    def start(name, extra, toy=("sleep",)):
        return d.ctl("start " + config(d.dir, name, list(toy), ns=ns0 + extra))

    def host_untouched():
        return sorted(os.listdir(P)) == ["H"] and sorted(os.listdir(H)) == ["a", "git", "sub"]

    # A5：/up 是 H 的上一層（可寫）、/w 是 H（可寫）、遮罩在 /w/git
    r = start("a5", [bind(P, "/up", True), bind(H, "/w", True), bind(hd + "/gitro", "/w/git")])
    check("nestsrc: A5 (/up = H's parent rw, /w = H rw, cover at /w/git) -> cannot start, ConfigBad says where to put it (%s)" % r[2],
          nested(r) and r[2].startswith("ConfigBad") and "/up/H" in r[2] and host_untouched(), r)
    r = start("a5r", [bind(H, "/w", True), bind(P, "/up", True), bind(hd + "/gitro", "/w/git")])
    check("nestsrc: the same with the outer one listed second -> cannot start (%s)" % r[2], nested(r) and host_untouched(), r)
    r = start("else", [bind(H, "/w", True), bind(H + "/sub", "/s", True)])
    check("nestsrc: H rw at /w and H/sub rw at /s (not where it shows in /w) -> cannot start, says /w/sub (%s)" % r[2],
          nested(r) and "/w/sub" in r[2], r)
    # 准的：同一個夾看兩次（釘住），一路釘下去
    ops = [["rename", "/up/H", "/up/H.old"], ["rename", "/up/H/sub", "/up/H/sub.old"], ["rename", "/up/H/sub/git", "/up/H/sub/g2"],
           ["put", "/up/H/sub/git/hooks/pre-commit", "evil"], ["mkdir", "/up/H/new"], ["rename", "/up/H/new", "/up/H/new2"]]
    r = start("pin", [bind(P, "/up", True), bind(H, "/up/H", True), bind(H + "/sub", "/up/H/sub", True),
                      bind(hd + "/gitro", "/up/H/sub/git")], toy=("refer", "/out", "pin", json.dumps(ops)))
    got = refer_results(d, "pin")
    check("nestsrc: pinned (P rw at /up, H rw at /up/H, H/sub rw at /up/H/sub, cover at /up/H/sub/git) -> starts; renames EBUSY, "
          "write EROFS, inside works",
          r == (0, "done", "-") and refer_want(got, {
              "rename /up/H /up/H.old": "err EBUSY", "rename /up/H/sub /up/H/sub.old": "err EBUSY",
              "rename /up/H/sub/git /up/H/sub/g2": "err EBUSY", "put /up/H/sub/git/hooks/pre-commit evil": "err EROFS",
              "mkdir /up/H/new": "ok", "rename /up/H/new /up/H/new2": "ok"}, "pin")[0] and
          not os.path.exists(H + "/sub/git/hooks/pre-commit") and os.path.isdir(H + "/new2"), (r, got))
    r = start("same", [bind(H, "/w", True), bind(H, "/w2", True)])
    r2 = start("ro", [bind(P, "/up", True), bind(H, "/r"), bind(hd + "/x", "/up/x2")])
    check("nestsrc: the same folder rw twice (/w, /w2) and a read-only bind inside a writable source -> start (not nesting)",
          r == (0, "done", "-") and r2 == (0, "done", "-"), (r, r2))
    # ctl mount -w
    r0 = start("lm", [bind(H, "/w", True)])
    r = d.ctl("mount lm -w %s /up" % P)
    check("nestsrc: ctl mount -w of the parent folder of an existing writable source -> refused (%s)" % r[2],
          r0 == (0, "done", "-") and nested(r) and r[2].startswith("MountFailed"), (r0, r))
    r = d.ctl("mount lm -w %s /s" % (H + "/sub"))
    check("nestsrc: ctl mount -w of a folder inside an existing writable source, elsewhere -> refused (%s)" % r[2], nested(r), r)
    r = d.ctl("mount lm %s /up" % P)
    check("nestsrc: ctl mount (read-only) of the parent folder -> done", r == (0, "done", "-"), r)
    r = d.ctl("mount lm -w %s /w/sub" % (H + "/sub"))
    check("nestsrc: ctl mount -w of H/sub right where it shows (/w/sub) -> done", r == (0, "done", "-"), r)
    # start -in：child 自己的可寫 bind，來源在 parent 抄來的可寫 /w 裡
    r = start("pa", [bind(H, "/w", True)])
    r1 = d.ctl("start -in pa " + kid(d, "k1", ["sleep"], [bind("/w/sub", "/c", True)]))
    r2 = d.ctl("start -in pa " + kid(d, "k2", ["sleep"], [bind("/w/sub", "/w/sub", True)]))
    r3 = d.ctl("start -in pa " + kid(d, "k3", ["sleep"], [bind("/w", "/c", True)]))
    check("nestsrc: start -in: the child's rw bind of the parent's /w/sub at /c -> refused (%s); at /w/sub (pinned) and of /w itself "
          "-> start" % r1[2], r == (0, "done", "-") and nested(r1) and r2 == (0, "done", "-") and r3 == (0, "done", "-"), (r, r1, r2, r3))
    for n in ("pin", "same", "ro", "lm", "k2", "k3", "pa"):
        d.ctl("kill %s KILL" % n)
    d.stop()


def t_jstart():
    """start [-in PARENT] -json {…}【擬，使用者 11-29 18:42「都先按照推薦」，缺口 1 乙】：整份設定放在指令裡（一次寫入、一行），
    舊寫法（設定檔路徑）照留。兩種寫法走同一條檢查、拒的字一樣；status 的 aos_ctl_cmd 只印 start -json <N bytes>；換行、控制字元
    帶不進第二道指令；一次寫入最多 128 KiB；壞的 json、重複的鍵、太深都乾淨地拒、daemon 照跑。"""
    d = Daemon("jstart")
    if not check("jstart: daemon up", d.pid and started(d, "main"), d.err()):
        return
    SECRET = "s3cr3t-%d-tok" % os.getpid()
    h = host_dir("jstart")
    for p in ("rw/a", "P/H"):
        os.makedirs(os.path.join(h, p), exist_ok=True)
    ns0 = base_ns(d.dir)

    def cfg(name, toy=("sleep",), ns=None, **extra):
        c = {"name": name, "argv": ["/usr/bin/python3", "/toys/toys.py"] + list(toy), "ns": ns0 if ns is None else ns,
             "env": {"TOKEN": SECRET}}
        c.update(extra)
        return c

    def js(c, parent=None):
        return "start " + ("-in %s " % parent if parent else "") + "-json " + (c if isinstance(c, str) else json.dumps(c))

    def leaks():
        """設定裡的 env 出現在哪些看得到的地方（status、procs/*/ 的資訊檔、daemon 的 log）。"""
        out = []
        if SECRET in read(d.root + "/status"):
            out.append("status")
        for n in os.listdir(d.root + "/procs"):
            for f in ("name", "config", "ns", "ns.json", "locks", "ns_check"):
                try:
                    if SECRET in d.fact(n, f):
                        out.append("procs/%s/%s" % (n, f))
                except OSError:
                    pass
        if SECRET in d.err():
            out.append("log")
        return out

    def raw(data):
        """原樣一次寫入（bytes 或 memoryview）；回 (errno 或 0, state, error)。"""
        err = 0
        try:
            fd = os.open(d.root + "/ctl", os.O_WRONLY)
            try:
                os.write(fd, data)
            finally:
                os.close(fd)
        except OSError as e:
            err = e.errno
        s = d.status()
        return err, s.get("aos_ctl_state"), s.get("aos_ctl_error")

    def alive(n):
        return os.path.exists("%s/procs/%s" % (d.root, n)) and d.fact(n, "state") == "alive\n"

    # 起得來；env 照樣交給它；看得到的地方都沒有 env
    c1 = cfg("j1")
    r = d.ctl(js(c1))
    st = d.status()
    check("jstart: start -json {…} -> done, alive", r == (0, "done", "-") and started(d, "j1"), r)
    check("jstart: status aos_ctl_cmd is 'start -json <N bytes>' (%s)" % st.get("aos_ctl_cmd"),
          st.get("aos_ctl_cmd") == "start -json <%d bytes>" % len(json.dumps(c1)), st.get("aos_ctl_cmd"))
    check("jstart: procs/j1/config says it came with -json (%r)" % (d.fact("j1", "config") if alive("j1") else None),
          alive("j1") and d.fact("j1", "config") == "-json (%d bytes)\n" % len(json.dumps(c1)))
    env = ""
    if alive("j1"):
        try:
            env = read("/proc/%d/environ" % d.hostpid("j1"))
        except OSError as e:
            env = repr(e)
    check("jstart: ... and its env reached the proc (TOKEN in /proc/<pid>/environ)", ("TOKEN=" + SECRET) in env, env[:200])
    check("jstart: the env shows nowhere (status, procs/*/, the log)", not leaks(), leaks())
    # 舊寫法照留
    r = d.ctl("start " + write_json(os.path.join(d.dir, "jf.json"), cfg("jf")))
    check("jstart: the old form (config file path) still starts", r == (0, "done", "-") and started(d, "jf"), r)
    check("jstart: ... status aos_ctl_cmd for the old form is the line as written",
          d.status().get("aos_ctl_cmd") == "start " + os.path.join(d.dir, "jf.json"))

    # 同一條檢查：檔拒的、-json 拒得一模一樣（errno、state、錯誤字）
    lst = write_json(os.path.join(h, "badlist.json"), {"default": "allow", "deny": ["ptrace"], "extra": 1})
    cases = [
        ("bad role", json.dumps(cfg("x1", uid=2, role="web"))),
        ("net proc is init", json.dumps(cfg("x2", net={"proc": "main"}))),
        ("net proc unknown", json.dumps(cfg("x3", net={"proc": "nobody"}))),
        ("deep cover in a writable bind", json.dumps(cfg("x4", ns=ns0 + [bind(h + "/rw", "/w", True), ent("tmpfs", "/w/a/b")]))),
        ("nested writable sources", json.dumps(cfg("x5", ns=ns0 + [bind(h + "/P", "/up", True), bind(h + "/P/H", "/w", True)]))),
        ("unknown key", json.dumps(cfg("x6", bogus=1))),
        ("daemon_path outside init", json.dumps(cfg("x7", daemon_path="/x"))),
        ("seccomp list with an unknown key", json.dumps(cfg("x8", locks={"seccomp": lst}))),
        ("seccomp list missing", json.dumps(cfg("x9", locks={"seccomp": h + "/nolist.json"}))),
        ("duplicate key", '{"name": "xa", "argv": ["/usr/bin/true"], "name": "xb"}'),
        ("duplicate env key", '{"name": "xc", "argv": ["/usr/bin/true"], "env": {"A": "1", "A": "%s"}}' % SECRET),
        ("not json (unclosed string)", '{"name": "xd", "argv": ["/usr/bin/true"], "env": {"TOKEN": "%s' % SECRET),
        ("not json (trailing comma)", '{"name": "xe", "argv": ["/usr/bin/true"],}'),
        ("not an object", '["xf"]'),
        ("nested 100 deep", '{"name": "xg", "argv": ["/usr/bin/true"], "ns": ' + "[" * 100 + "]" * 100 + "}"),
    ]
    for i, (what, text) in enumerate(cases):
        rf = d.ctl("start " + write_json(os.path.join(d.dir, "case%d.json" % i), text))
        rj = d.ctl(js(text))
        made = [n for n in os.listdir(d.root + "/procs") if n.startswith("x")]
        check("jstart: same refusal by file and by -json: %s (%s)" % (what, rj[2]),
              rf == rj and rf[0] == errno.EIO and rf[1] == "failed" and (rf[2] or "").startswith(("ConfigBad", "ProcUnknown")) and not made and
              SECRET not in (rj[2] or ""), (rf, rj, made))
    check("jstart: duplicate keys are named (%s)" % d.ctl(js(cases[9][1]))[2], "duplicate key \"name\"" in (d.ctl(js(cases[9][1]))[2] or ""))
    check("jstart: after all that the env still shows nowhere, the daemon is still there",
          not leaks() and d.status().get("pid_ns") == "1" and d.p.poll() is None, leaks())

    # start -in PARENT -json
    r = d.ctl("start " + config(d.dir, "pa", ["sleep"], ns=ns0 + [bind(h + "/rw", "/w", True)]))
    kc = {"name": "k1", "argv": ["/usr/bin/python3", "/toys/toys.py", "sleep"], "ns": [ent("tmpfs", "/w/y")], "env": {"TOKEN": SECRET}}
    rj = d.ctl(js(kc, "pa"))
    check("jstart: start -in pa -json {…} -> done, its parent is pa; cmd 'start -in pa -json <N bytes>'",
          r == (0, "done", "-") and rj == (0, "done", "-") and started(d, "k1") and d.fact("k1", "parent") == "pa\n" and
          d.status().get("aos_ctl_cmd") == "start -in pa -json <%d bytes>" % len(json.dumps(kc)), (r, rj, d.status().get("aos_ctl_cmd")))
    kb = dict(kc, name="k2", ns=[ent("tmpfs", "/w/sub/y")])
    rf = d.ctl("start -in pa " + write_json(os.path.join(d.dir, "k2.json"), kb))
    rj = d.ctl(js(kb, "pa"))
    check("jstart: start -in: the same refusal by file and by -json (deep cover in the parent's /w: %s)" % rj[2],
          rf == rj and rf[0] == errno.EIO and "first level" in (rf[2] or "") and not os.path.exists(d.root + "/procs/k2"), (rf, rj))
    r = d.ctl(js(dict(kc, name="k3"), "nobody"))
    check("jstart: start -in an unknown parent -json -> EINVAL ProcUnknown", r[0] == errno.EINVAL and (r[2] or "").startswith("ProcUnknown"), r)

    # 帶不進第二道指令
    c2 = cfg("j2")
    r = d.ctl(js(c2) + "\nkill main KILL")
    st = d.status()
    check("jstart: 'start -json {…}\\nkill main KILL' in one write -> EINVAL LinesTooMany, nothing started, main alive (%s)" % r[2],
          r[0] == errno.EINVAL and (r[2] or "").startswith("LinesTooMany") and not os.path.exists(d.root + "/procs/j2") and alive("main"), r)
    check("jstart: ... and status does not show the config (%s)" % st.get("aos_ctl_cmd"),
          SECRET not in read(d.root + "/status") and st.get("aos_ctl_cmd", "").startswith("start -json <"), st.get("aos_ctl_cmd"))
    for what, line in (("a carriage return", js(c2) + "\rkill main KILL"), ("a tab", js(c2) + "\tkill main KILL"),
                       ("a NUL", js(c2) + "\0kill main KILL"), ("a raw control character in a string",
                                                                   js(c2).replace(SECRET, SECRET + "\x01"))):
        r = d.ctl(line)
        check("jstart: %s in the -json payload -> EINVAL ArgumentsBad, nothing started, main alive (%s)" % (what, r[2]),
              r[0] == errno.EINVAL and (r[2] or "").startswith("ArgumentsBad") and "control character" in (r[2] or "") and
              not os.path.exists(d.root + "/procs/j2") and alive("main") and SECRET not in read(d.root + "/status"), r)
    r = d.ctl(js(c2) + " kill main KILL")
    check("jstart: 'start -json {…} kill main KILL' -> EIO ConfigBad not json, main alive (%s)" % r[2],
          r[0] == errno.EIO and "not json" in (r[2] or "") and alive("main") and not os.path.exists(d.root + "/procs/j2"), r)
    for what, line, word in (("no payload", "start -json", "ArgumentsBad usage"),
                             ("no space after -json", "start -json" + json.dumps(c2), "ArgumentsBad"),
                             ("JSON without -json", "start " + json.dumps(c2), "ArgumentsBad"),
                             ("JSON as the parent", "start -in " + json.dumps(c2).replace(" ", "") + " -json {}", "ArgumentsBad"),
                             ("-json twice", "start -json -json " + json.dumps(c2), "ConfigBad")):
        r = d.ctl(line)
        check("jstart: %s -> %s, the config shows nowhere (%s; cmd %s)" % (what, word, r[2], d.status().get("aos_ctl_cmd")),
              r[0] in (errno.EINVAL, errno.EIO) and (r[2] or "").startswith(word) and SECRET not in read(d.root + "/status") and
              not os.path.exists(d.root + "/procs/j2"), r)

    # 一次寫入最多 128 KiB（131072 位元組，含行尾換行）
    def sized(name, total):
        """一行 start -json，連行尾 \\n 剛好 total 位元組（用 env 的一個值墊）。"""
        c = cfg(name)
        c["env"]["PAD"] = ""
        base = len((js(c) + "\n").encode())
        c["env"]["PAD"] = "p" * (total - base)
        b = (js(c) + "\n").encode()
        assert len(b) == total, (len(b), total)
        return b
    big = bytearray(3 * 4096 + 140000)
    okall = []
    for k, off in enumerate((0, 1, 2049, 4095)):   # 緩衝放在頁內不同位置：核心切請求跟對齊有關，131072 都要一次到
        b = sized("jl%d" % k, 131072)
        big[off:off + len(b)] = b
        r = raw(memoryview(big)[off:off + len(b)])
        okall.append((off, r, started(d, "jl%d" % k)))
    check("jstart: a write of exactly 131072 bytes (128 KiB) -> done, at buffer offsets 0, 1, 2049, 4095 in a page",
          all(r == (0, "done", "-") and s for _, r, s in okall), okall)
    r = raw(sized("jm", 131073))
    check("jstart: a write of 131073 bytes -> EINVAL WriteTooBig, nothing started (%s)" % r[2],
          r[0] == errno.EINVAL and (r[2] or "").startswith("WriteTooBig") and not os.path.exists(d.root + "/procs/jm"), r)
    pad = (js(cfg("jn")) + " " * 200000 + "kill main KILL\n").encode()
    r = raw(pad)
    time.sleep(0.3)
    check("jstart: 'start -json {…}' + 200000 spaces + 'kill main KILL' in one write -> EINVAL WriteTooBig; the tail is not run "
          "as a second command (main alive), nothing started (%s)" % r[2],
          r[0] == errno.EINVAL and (r[2] or "").startswith("WriteTooBig") and alive("main") and not os.path.exists(d.root + "/procs/jn"), r)
    r = raw(b"start -json " + b"[" * 70000 + b"]" * 60000 + b"\n")
    check("jstart: 130000 bytes of [[[…]]] -> EIO ConfigBad nested deeper, the daemon is still there (%s)" % r[2],
          r[0] == errno.EIO and "nested deeper" in (r[2] or "") and d.status().get("pid_ns") == "1", r)

    # 寫錯的行：設定內容不會經錯誤字或 cmd 跑到 status、log（審查 M1、L2，11-29）。錯誤字不照抄長的字、帶 { [ " 的字；
    # cmd 從第一個帶 { [ " 的字起換成長度；設定裡的值（role、ns 那條、數字的原文、env 名字等號後面）不照抄
    cj = json.dumps(cfg("lk"), separators=(",", ":"))
    DIGITS = "918273645%d" % os.getpid()
    lines = [
        ("compact JSON without start -json", cj, "CommandUnknown"),
        ("-json glued to compact JSON", "-json" + cj, "CommandUnknown"),
        ("start \"{…}\"", 'start "' + cj + '"', "PathNotAbsolute"),
        ("start x{…}", "start x" + cj, "PathNotAbsolute"),
        ("start /x{…}", "start /x" + cj, "ConfigUnreadable"),
        ("start -jsn '{…}' (typo, spaces)", "start -jsn '" + json.dumps(cfg("lk")) + "'", "ArgumentsBad"),
        ("kill {…} KILL", "kill " + cj + " KILL", "ProcUnknown"),
        ("kill main {…}", "kill main " + cj, "SignalUnknown"),
        ("forget {…}", "forget " + cj, "ProcUnknown"),
        ("forget -k {…}", "forget -k " + cj, "ProcUnknown"),
        ("mount {…} /a /b", "mount " + cj + " /a /b", "ProcUnknown"),
        ("umount {…} /b", "umount " + cj + " /b", "ProcUnknown"),
        ("start -in x{…} -json {}", "start -in x" + cj + " -json {}", "ProcUnknown"),
        ("role is the secret", js(cfg("lk", role=SECRET)), "ConfigBad"),
        ("an ns entry that is not an object", js(cfg("lk", ns=ns0 + ["TOKEN=" + SECRET])), "ConfigBad"),
        ("an ns entry without type", js(cfg("lk", ns=ns0 + [{"dst": "/z", "TOKEN": SECRET}])), "ConfigBad"),
        ("an ns entry type that is not a string", js(cfg("lk", ns=ns0 + [{"type": [SECRET], "dst": "/z"}])), "ConfigBad"),
        ("an unknown ns entry type", js(cfg("lk", ns=ns0 + [{"type": SECRET, "dst": "/z"}])), "ConfigBad"),
        ("an env name with = in it", js(cfg("lk", env={"TOKEN=" + SECRET: ""})), "ConfigBad"),
        ("root_size is the secret", js(cfg("lk", root_size=SECRET)), "ConfigBad"),
        ("tmpfs size is the secret", js(cfg("lk", ns=ns0 + [{"type": "tmpfs", "dst": "/z", "size": SECRET}])), "ConfigBad"),
        ("a number too big (the digits are the secret)", js(json.dumps(cfg("lk"))[:-1] + ', "uid": %se99999}' % DIGITS), "ConfigBad"),
    ]
    for what, line, word in lines:
        r = d.ctl(line)
        st = read(d.root + "/status")
        seen = [w for w, t in (("status", st), ("log", d.err())) if SECRET in t or DIGITS in t]
        check("jstart: wrong line '%s' -> %s, and the config shows nowhere (%s; cmd %s)" % (what, word, r[2], d.status().get("aos_ctl_cmd")),
              r[0] in (errno.EINVAL, errno.EIO) and (r[2] or "").startswith(word) and not seen and not os.path.exists(d.root + "/procs/lk"),
              (r, seen))
    r = d.ctl("kill " + "k" * 300 + " KILL")
    check("jstart: a 300-byte name in kill -> ProcUnknown <300 bytes>, the word is not echoed (%s)" % r[2],
          r[0] == errno.EINVAL and r[2] == "ProcUnknown <300 bytes>", r)
    r = d.ctl("kill nosuch KILL")
    check("jstart: a short plain name is still echoed (ProcUnknown nosuch)", r[2] == "ProcUnknown nosuch", r)
    r = d.ctl(js(cfg("lk", **{"k" * 300: 1})))
    check("jstart: a 300-byte unknown key -> ConfigBad, the key is not echoed (%s)" % (r[2] or "")[:120],
          r[0] == errno.EIO and (r[2] or "").startswith("ConfigBad unknown key <300 bytes>"), r)
    check("jstart: after the wrong lines the env still shows nowhere", not leaks(), leaks())

    # 第二輪審查（11-29）的 L-a～L-d：StartFailed 帶的路徑（exec、open、chdir、bind source）、CgroupLimitFailed 的值、
    # 被拒的 start 行的 cmd，都不照抄設定裡的字；短的一般路徑、名字照印
    MK = "Q{\"Q"
    junk = "/nonexistent/" + "{\"Q" * 2000

    def no_mark(r, mark):
        st = read(d.root + "/status")
        return mark not in (r[2] or "") and mark not in st and mark not in d.err()

    for what, c, word in [
        ("argv[0] of 6 KB {\"…", cfg("la1", argv=[junk, "--x"]), "exec"),
        ("stdout of 6 KB {\"…", cfg("la2", stdout=junk), "open"),
        ("cwd of 6 KB {\"…", cfg("la3", cwd=junk), "chdir"),
        ("bind source of 6 KB {\"…", cfg("la4", ns=ns0 + [bind(junk, "/zz")]), "bind source"),
    ]:
        r = d.ctl(js(c))
        want = "StartFailed %s <%d bytes>" % (word, len(junk))
        check("jstart: %s -> EIO %s, the path is not echoed (%s)" % (what, want, (r[2] or "")[:100]),
              r[0] == errno.EIO and (r[2] or "").startswith(want) and no_mark(r, MK) and not os.path.exists(d.root + "/procs/" + c["name"]),
              (r[0], (r[2] or "")[:200]))
    r = d.ctl(js(cfg("la5", argv=["/nonexistent/prog"])))
    check("jstart: a short plain argv[0] is still echoed (%s)" % r[2],
          r[0] == errno.EIO and r[2] == "StartFailed exec /nonexistent/prog: No such file or directory", r)
    cgst = d.status().get("cgroup", "off")
    if cgst.startswith("off"):
        check("jstart: (skip) CgroupLimitFailed value: %s" % cgst, True)
    else:
        VAL = "fieldMARK%d" % os.getpid()
        r = d.ctl(js(cfg("lb", locks={"cgroup": {"memory.max": VAL}})))
        check("jstart: a bad cgroup limit value -> CgroupLimitFailed memory.max, the value is not echoed (%s)" % r[2],
              r[0] == errno.EIO and (r[2] or "").startswith("CgroupLimitFailed memory.max ") and no_mark(r, VAL), r)
    r = d.ctl("forget j1")
    check("jstart: ProcAlive still names a live proc (%s)" % r[2], r[0] == errno.EINVAL and (r[2] or "").startswith("ProcAlive j1 "), r)
    for what, line, word, head in [
        ("start -jsn name:a1 TOKEN=…", "start -jsn name:a1 TOKEN=" + SECRET, "ArgumentsBad", "start"),
        ("start 'name':'a1','TOKEN':'…'", "start 'name':'a1','TOKEN':'" + SECRET + "'", "PathNotAbsolute", "start"),
        ("start -in main -jsn TOKEN=…", "start -in main -jsn TOKEN=" + SECRET, "ArgumentsBad", "start -in main"),
        ("start /a/b TOKEN=… (two words)", "start /a/b TOKEN=" + SECRET, "ArgumentsBad", "start"),
        ("start /a/TOKEN=… (= in the path)", "start /a/TOKEN=" + SECRET, "ConfigUnreadable", "start"),
    ]:
        r = d.ctl(line)
        cmd = d.status().get("aos_ctl_cmd", "")
        rest = line[len(head) + 1:]
        check("jstart: wrong start line '%s' -> %s, cmd is '%s <N bytes>', the words show nowhere (%s; cmd %s)" % (what, word, head, r[2], cmd),
              r[0] in (errno.EINVAL, errno.EIO) and (r[2] or "").startswith(word) and cmd == "%s <%d bytes>" % (head, len(rest)) and
              no_mark(r, SECRET), (r, cmd))
    r = raw(("start\nTOKEN " + SECRET + "\n").encode())
    cmd = d.status().get("aos_ctl_cmd", "")
    check("jstart: two-line write 'start\\nTOKEN …' -> EINVAL, cmd is 'start <N bytes>', the words show nowhere (%s; cmd %s)" % (r[2], cmd),
          r[0] == errno.EINVAL and re.fullmatch(r"start <\d+ bytes>", cmd) is not None and no_mark(r, SECRET), (r, cmd))
    r = d.ctl("start /nonexistent/plain.json")
    check("jstart: a plain start path is still shown in cmd and the error (%s)" % r[2],
          d.status().get("aos_ctl_cmd") == "start /nonexistent/plain.json" and (r[2] or "").startswith("ConfigUnreadable /nonexistent/plain.json:"), r)

    # init 也能用（經 $AOS_ROOT/ctl）
    a = d.ask("ctl " + js(cfg("ji")))
    check("jstart: init writes start -json to its ctl -> ok, started", a == "ok" and started(d, "ji"), a)
    check("jstart: in the end the env shows nowhere", not leaks(), leaks())
    d.stop()


# ---------------------------------------------------------------- events

EV_RE = re.compile(r"(\d+) (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z) (\S.*)")


def ev_stats(d):
    """status 的 events 那行（last_seq N, first_kept N, kept N, bytes N, readers N, waiting N, dropped N）→ dict（整數）。"""
    return {k: int(n) for k, n in re.findall(r"(\w+) (\d+)", d.status().get("events", ""))}


class EvReader:
    """開一個 events，一條線一直讀，每一整行放進 lines。on_line(line)：每收到一行就在讀的線上叫，回 True＝不再讀、關掉 fd。
    end：'eof'、'stopped' 或錯誤名。"""

    def __init__(self, path, on_line=None):
        self.fd = os.open(path, os.O_RDONLY)
        self.lines, self.end, self.on_line = [], None, on_line
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        buf = b""
        try:
            while True:
                b = os.read(self.fd, 65536)
                if not b:
                    self.end = "eof"
                    return
                buf += b
                while b"\n" in buf:
                    line, _, buf = buf.partition(b"\n")
                    self.lines.append(line.decode())
                    if self.on_line and self.on_line(self.lines[-1]):
                        os.close(self.fd)
                        self.end = "stopped"
                        return
        except OSError as e:
            self.end = errno.errorcode.get(e.errno, str(e.errno))

    def texts(self):
        """每一行序號與時間之後的字（lost 行不算）。"""
        return [m.group(3) for m in map(EV_RE.fullmatch, self.lines) if m]

    def wait(self, text, timeout=5):
        return wait_for(lambda: text in self.texts(), timeout)

    def order(self, *texts):
        """這幾行都收到了、而且照這個順序（各取第一次出現的位置）。"""
        t = self.texts()
        return all(x in t for x in texts) and [t.index(x) for x in texts] == sorted(t.index(x) for x in texts)


def t_events():
    """事件流 events【擬，使用者 11-29 18:42「都先按照推薦」，缺口 2 乙】：daemon 目錄多一個 events（0444、讀的時候會等）；
    一行「序號 時間 事件」：start、kill、exit、forget、init-restart、init-gone、daemon exiting。init 與外面讀得到，普通 proc 碰不到；
    等著的讀不卡 ctl、status；exit 那行在 state 已經是 dead 之後才推；最多 16 個開著，第 17 個 EBUSY；落後的讀到 lost A..B；
    訊號放開等著的讀；daemon 結束時等著的 cat 拿到 EOF、退 0；行裡沒有 env 值與設定檔路徑。"""
    d = Daemon("events", ["ievents", "/out"])
    if not check("events: daemon up", d.pid and started(d, "main"), d.err()):
        return
    names = sorted(os.listdir(d.root))
    check("events: the directory holds .aos/, ctl, events, procs/, status", names == [".aos", "ctl", "events", "procs", "status"], names)
    st = os.stat(d.root + "/events") if "events" in names else None
    if not check("events: events is a regular read-only file (0444), size 0",
                 st and stat.S_ISREG(st.st_mode) and (st.st_mode & 0o777) == 0o444 and st.st_size == 0, st):
        d.stop()
        return
    ilog = os.path.join(d.dir, "ievents.log")
    check("events: init opens /aos/events and waits on it (status events: readers 1, waiting 1)",
          wait_for(lambda: ev_stats(d).get("waiting") == 1, 5), (ev_stats(d), os.path.exists(ilog) and read(ilog)))
    s = ev_stats(d)
    check("events: status events line has last_seq ≥ 2 (daemon started, start main), kept, bytes, dropped 0",
          s.get("last_seq", 0) >= 2 and s.get("kept") == s.get("last_seq") and s.get("bytes", 0) > 0 and s.get("dropped") == 0,
          d.status().get("events"))
    ev = EvReader(d.root + "/events")
    check("events: outside opens $AOS_ROOT/events and waits too (readers 2, waiting 2)",
          wait_for(lambda: ev_stats(d).get("waiting") == 2 and ev_stats(d).get("readers") == 2, 5), ev_stats(d))

    # 普通 proc 碰不到
    d.ctl("start " + config(d.dir, "np", ["probe", "/out", "np", "/aos/events", "/proc/1/cwd/events", "/proc/1/root/aos/events"]))
    res = wait_for(lambda: os.path.exists(os.path.join(d.dir, "np.txt")) and read(os.path.join(d.dir, "np.txt")), 5) or ""
    got = {l.split(" ")[0]: " ".join(l.split(" ")[1:]) for l in res.strip().splitlines()}
    check("events: a proc that is not init has no /aos/events (ENOENT) and cannot reach it through /proc/1/cwd or /proc/1/root",
          got.get("/aos/events") == "err ENOENT" and got.get("/proc/1/cwd/events") == "err EACCES" and
          got.get("/proc/1/root/aos/events", "").startswith("err "), got)

    # start：兩個讀在等時 ctl 照常回
    SECRET = "evs3cr3t-%d" % os.getpid()
    t0 = time.monotonic()
    r = d.ctl("start " + config(d.dir, "w", ["sleep"], env={"TOK": SECRET}))
    dt = time.monotonic() - t0
    check("events: ctl start (and the status read after it) answers while 2 reads wait (%.0f ms)" % (dt * 1000),
          r == (0, "done", "-") and dt < 5, r)
    wpid = int(re.search(r"ns: (\d+)", d.fact("w", "pid")).group(1))
    check("events: outside reader gets 'start w pid N'", ev.wait("start w pid %d" % wpid), ev.lines[-5:])
    check("events: every line is '<seq> <ISO time> <text>'", ev.lines and all(EV_RE.fullmatch(l) for l in ev.lines), ev.lines)
    check("events: init's reader gets it too",
          wait_for(lambda: any(l.endswith(" start w pid %d" % wpid) for l in read(ilog).splitlines()), 5), read(ilog)[-300:])

    # exit 那行：讀到就去讀 state，一定已經是 dead
    want = {"e%d" % i for i in range(5)}
    seen = {}

    def on_exit(line):
        m = EV_RE.fullmatch(line)
        w = m.group(3).split() if m else []
        if len(w) >= 2 and w[0] == "exit" and w[1] in want:
            seen[w[1]] = (d.fact(w[1], "state"), d.fact(w[1], "exit"), " ".join(w[2:3] + w[4:]))
        return len(seen) == len(want)

    orr = EvReader(d.root + "/events", on_exit)
    wait_for(lambda: ev_stats(d).get("waiting") == 3, 5)
    for n in sorted(want):
        d.ctl("start " + config(d.dir, n, ["exit", "3"]))
    wait_for(lambda: orr.end, 10)
    check("events: a reader that gets 'exit eN pid M code 3' and reads procs/eN/state and exit right then sees dead, code 3 (5 procs)",
          len(seen) == 5 and all(v == ("dead\n", "code 3\n", "pid code 3") for v in seen.values()), seen)
    check("events: for each eN, 'start' comes before 'exit'",
          all(ev.order(*[t for t in ev.texts() if t.split()[:2] in (["start", n], ["exit", n])]) and
              [t.split()[0] for t in ev.texts() if t.split()[1:2] == [n]] == ["start", "exit"] for n in want),
          [t for t in ev.texts() if t.split()[1:2] and t.split()[1] in want])

    # kill、forget
    d.ctl("kill w KILL")
    check("events: ctl kill -> 'kill w signal 9 SIGKILL', then 'exit w pid N signal 9 SIGKILL'",
          ev.wait("exit w pid %d signal 9 SIGKILL" % wpid) and ev.order("kill w signal 9 SIGKILL", "exit w pid %d signal 9 SIGKILL" % wpid),
          ev.texts()[-4:])
    d.ctl("forget w")
    check("events: ctl forget -> 'forget w', and procs/w is gone by then",
          ev.wait("forget w") and not os.path.exists(d.root + "/procs/w"), ev.texts()[-3:])
    check("events: no line has the env value or the config file path",
          not any(SECRET in l or d.dir in l or ".json" in l for l in ev.lines + read(ilog).splitlines()), ev.lines)

    # 開著的最多 16 個
    extra, err = [], None
    try:
        while len(extra) < 40:
            extra.append(os.open(d.root + "/events", os.O_RDONLY))
    except OSError as e:
        err = e.errno
    s = ev_stats(d)
    check("events: opening more and more: refused with EBUSY once 16 are open (status readers 16)",
          err == errno.EBUSY and s.get("readers") == 16, (errno.errorcode.get(err), s, len(extra)))
    if extra:
        os.close(extra.pop())
    try:
        extra.append(os.open(d.root + "/events", os.O_RDONLY))
        reopened = True
    except OSError:
        reopened = False
    check("events: close one -> the next open works", reopened)
    # 16 個開著、2 個在等：init 經 /aos/ctl start、kill、forget，讀 /aos/status；外面讀 status
    t0 = time.monotonic()
    a1 = d.ask("ctl start " + config(d.dir, "v", ["sleep"]))
    a2 = d.ask("ctl kill v KILL")
    wait_for(lambda: d.fact("v", "state") == "dead\n", 5)
    a3 = d.ask("ctl forget v")
    a4 = d.ask("/aos/status")
    s = ev_stats(d)
    dt = time.monotonic() - t0
    check("events: with 16 open and 2 waiting, init's ctl start, kill, forget and status read all answer (%.0f ms)" % (dt * 1000),
          (a1, a2, a3) == ("ok", "ok", "ok") and a4 and a4.startswith("ok pid_ns: 1") and dt < 10 and s.get("waiting") == 2,
          (a1, a2, a3, (a4 or "")[:40], s))
    check("events: ... and the outside reader gets start v, kill v, exit v, forget v in that order",
          wait_for(lambda: ev.order(*[t for t in ev.texts() if t.split()[1:2] == ["v"]]) and
                   [t.split()[0] for t in ev.texts() if t.split()[1:2] == ["v"]] == ["start", "kill", "exit", "forget"], 5),
          [t for t in ev.texts() if t.split()[1:2] == ["v"]])
    for fd in extra:
        os.close(fd)

    # 落後的讀：留最近 1024 則，再多丟最舊的；先一行 lost A..B
    lf = os.open(d.root + "/events", os.O_RDONLY | os.O_NONBLOCK)
    d.ctl("start " + config(d.dir, "x", ["sleep"]))
    first = ev_stats(d)["last_seq"]   # lf 開檔之後的第一則（start x）
    ctl = d.root + "/ctl"
    for _ in range(1100):
        fd = os.open(ctl, os.O_WRONLY)
        try:
            os.write(fd, b"kill x CONT\n")
        finally:
            os.close(fd)
    s = ev_stats(d)
    check("events: after 1100 more events the daemon keeps 1024 (dropped > 0, bytes ≤ 256 KiB)",
          s.get("kept") == 1024 and s.get("dropped", 0) > 0 and s.get("bytes", 1 << 30) <= 256 << 10, s)
    buf = b""
    while True:
        try:
            b = os.read(lf, 1 << 16)
        except BlockingIOError:
            break
        if not b:
            break
        buf += b
    os.close(lf)
    lines = buf.decode().splitlines()
    seqs = [int(EV_RE.fullmatch(l).group(1)) for l in lines[1:] if EV_RE.fullmatch(l)]
    want_lost = "lost %d..%d" % (first, s.get("first_kept", 0) - 1)
    check("events: a reader that did not read gets '%s' first, then %d lines from the oldest kept to the newest, then EAGAIN" %
          (want_lost, s.get("kept", 0)), lines and lines[0] == want_lost and seqs == list(range(s.get("first_kept", -1), s.get("last_seq", -1) + 1)),
          (lines[:2], lines[-1:], len(lines)))
    check("events: the reader that kept reading has no gap (seq goes up by 1, no lost line)",
          wait_for(lambda: ev.lines and int(ev.lines[-1].split()[0]) == ev_stats(d).get("last_seq"), 5) and
          [int(l.split()[0]) for l in ev.lines] == list(range(int(ev.lines[0].split()[0]), int(ev.lines[-1].split()[0]) + 1)),
          ev.lines[-2:])

    # 訊號放開等著的讀
    t0 = time.monotonic()
    p = subprocess.run(["timeout", "0.5", "cat", d.root + "/events"], capture_output=True)
    dt = time.monotonic() - t0
    check("events: 'timeout 0.5 cat events' ends when timeout signals it (exit 124, %.2f s)" % dt, p.returncode == 124 and dt < 2,
          (p.returncode, dt))
    check("events: ... and its waiting read is let go (waiting back to 2)", wait_for(lambda: ev_stats(d).get("waiting") == 2, 3), ev_stats(d))

    # init 重起：exit、init-restart、forget、start … init
    mpid = int(re.search(r"ns: (\d+)", d.fact("main", "pid")).group(1))
    d.ctl("kill main KILL")
    ok = wait_for(lambda: any(t.startswith("start main pid ") and t.endswith(" init") for t in ev.texts()), 8)
    tail = [t for t in ev.texts() if t.split()[1:2] == ["main"]]
    new = [t for t in tail if t.startswith("start main pid ")]
    check("events: init killed -> kill main, exit main pid %d signal 9 SIGKILL, init-restart main auto, forget main, "
          "start main pid M init (in that order)" % mpid,
          ok and ev.order("kill main signal 9 SIGKILL", "exit main pid %d signal 9 SIGKILL" % mpid, "init-restart main auto",
                          "forget main", new[-1] if new else "-") and new[-1] != "start main pid %d init" % mpid, tail)

    # forget 那行一定在 exit 之後（11-29 晚第 2 輪審查 L-2：以前 exit 在收屍放開表鎖之後才推，ctl 的 forget 一看到 dead 就拿掉、
    # 推 forget，偶爾 forget 先進流裡）。起、KILL、一直 forget 到成功，40 隻
    N = 40
    cfgs = [config(d.dir, "q%d" % i, ["sleep"]) for i in range(N)]
    for i in range(N):
        d.ctl("start " + cfgs[i])
        d.ctl("kill q%d KILL" % i)
        t0 = time.monotonic()
        while d.ctl("forget q%d" % i)[0] and time.monotonic() - t0 < 5:
            pass
    ok = wait_for(lambda: all(("forget q%d" % i) in ev.texts() for i in range(N)), 5)
    bad = []
    for i in range(N):
        ts = [t.split()[0] for t in ev.texts() if t.split()[1:2] == ["q%d" % i]]
        if ts != ["start", "kill", "exit", "forget"]:
            bad.append((i, ts))
    check("events: start, KILL, then forget as soon as it is dead, %d times: each 'forget qN' comes after 'exit qN'" % N,
          ok and not bad, bad[:5])

    # daemon 結束：等著的讀拿到最後一行與 EOF
    wait_for(lambda: ev_stats(d).get("waiting") == 2, 5)   # 新的 init 也開了
    cat = subprocess.Popen(["cat", d.root + "/events"], stdout=subprocess.PIPE)
    wait_for(lambda: ev_stats(d).get("waiting") == 3, 5)
    rc = d.stop()
    try:
        out, _ = cat.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        cat.kill()
        out, _ = cat.communicate()
    last = out.decode().splitlines()[-1:]
    check("events: daemon SIGTERM -> a waiting 'cat events' gets '… daemon exiting code 0' and ends with 0",
          rc == 0 and cat.returncode == 0 and last and last[0].endswith(" daemon exiting code 0"), (rc, cat.returncode, out[-200:]))
    check("events: ... and the outside reader thread gets EOF", wait_for(lambda: ev.end == "eof", 3), ev.end)

    # 到重起上限、留著（init-gone），再 restart-init（init-restart main ctl）
    d = Daemon("events2", ["sleep"], "--restart-limit", "0", "--on-restart-limit", "stay")
    if not check("events: second daemon up (--restart-limit 0, --on-restart-limit stay)", d.pid and started(d, "main"), d.err()):
        return
    ev = EvReader(d.root + "/events")
    wait_for(lambda: ev_stats(d).get("waiting") == 1, 5)
    mpid = int(re.search(r"ns: (\d+)", d.fact("main", "pid")).group(1))
    d.ctl("kill main KILL")
    check("events: past the restart limit with stay -> exit main …, init-gone main",
          ev.wait("init-gone main") and ev.order("exit main pid %d signal 9 SIGKILL" % mpid, "init-gone main"), ev.texts())
    r = d.ctl("restart-init")
    ok = wait_for(lambda: any(t.startswith("start main pid ") for t in ev.texts()), 5)
    new = [t for t in ev.texts() if t.startswith("start main pid ")]
    check("events: ctl restart-init -> init-restart main ctl, forget main, start main pid M init",
          r == (0, "done", "-") and ok and ev.order("init-restart main ctl", "forget main", new[-1]) and new[-1].endswith(" init"),
          (r, ev.texts()))
    d.stop()



# ---------------------------------------------------------------- entry（daemon 自己擺的入口 .aos/kernel/exec、procs/<名>/.aos/kernel/exec；T3，11-30；12-01 從 .aos/exec 搬來，舊名這一版還擺）

ENTRY_BIN = os.path.normpath(os.path.join(HERE, "..", "build", "bin", "aos-daemon-entry"))
AOS_EXEC_BIN = os.path.normpath(os.path.join(HERE, "..", "..", "aos-exec", "build", "bin", "aos-exec"))


def entry_template():
    """頂層 proc 的範本（daemon 設定的 exec_template）：天空跟 base_ns 差不多，沒有 /out。"""
    return {"ns": [bind("/usr", "/usr"), bind("/etc", "/etc"), symlink("usr/bin", "/bin"), symlink("usr/lib", "/lib"),
                   symlink("usr/lib64", "/lib64"), ent("dev", "/dev"), ent("proc", "/proc"), ent("tmpfs", "/tmp"),
                   bind(TOYS, "/toys")], "cwd": "/"}


def entry_daemon(test, template=True, extra=None, init_argv=None):
    """daemon 設定檔（init＝main.json，Daemon 會寫）＋ exec_template；回 Daemon。"""
    dd = os.path.join(TMP, test)
    os.makedirs(dd, exist_ok=True)
    dc = {"init": "main.json"}
    if template is True:
        dc["exec_template"] = entry_template()
    elif template is not None:
        dc["exec_template"] = template
    dc.update(extra or {})
    write_json(os.path.join(dd, "daemon.json"), dc)
    return Daemon(test, init_argv, args=[os.path.join(dd, "daemon.json")])


def run_entry(path, argv, timeout=30, **kw):
    """跑入口；回 (退出碼, stdout, stderr)。"""
    kw.setdefault("stdin", subprocess.DEVNULL)
    r = subprocess.run([path] + argv, capture_output=True, text=True, timeout=timeout, **kw)
    return r.returncode, r.stdout, r.stderr


def proc_names(d):
    return sorted(os.listdir(d.root + "/procs"))


def stdio_token(d, fds):
    """直接講入口用的 socket（.aos/entry/stdio）：把 fds 交給 daemon；回 (daemon 回的那一行, 連線)。連線要開著到 start 回來
    （關了 daemon 就丟掉那一組，跟入口一樣）；叫的人自己關。"""
    import socket as so
    s = so.socket(so.AF_UNIX, so.SOCK_SEQPACKET)
    s.settimeout(5)
    try:
        s.connect(d.root + "/.aos/entry/stdio")
        s.sendmsg([b"stdio"], [(so.SOL_SOCKET, so.SCM_RIGHTS, bytes(__import__("array").array("i", fds)))])
        return s.recv(256).decode(), s
    except OSError:
        s.close()
        raise


M1_PROBE = """import os
r = []
RD = os.O_RDONLY | os.O_NONBLOCK
for fd, fl in ((0, os.O_WRONLY | os.O_TRUNC | os.O_NONBLOCK), (1, RD), (2, RD)):
    try:
        n = os.open("/proc/self/fd/%d" % fd, fl)
        r.append("open%d" % fd)
        if fl == RD:
            r.append("read%d=%r" % (fd, os.read(n, 100)))
        else:
            os.write(n, b"PWNED\\n")
            r.append("wrote%d" % fd)
    except OSError as e:
        r.append("err%d=%d" % (fd, e.errno))
for fd in (0, 1, 2):
    try:
        os.fchmod(fd, 0o666)
        r.append("chmod%d" % fd)
    except OSError as e:
        r.append("chmoderr%d=%d" % (fd, e.errno))
print(" ".join(r), flush=True)
"""

# 0、1、2 的 inode 與經 /proc/self/fd 再開（各種方式）開到的 inode
M1_PIPE_PROBE = """import os
r = ["fd%d=%d" % (i, os.fstat(i).st_ino) for i in (0, 1, 2)]
for fd, fl, tag in ((0, os.O_WRONLY | os.O_NONBLOCK, "w"), (0, os.O_RDWR, "rw"), (1, os.O_RDONLY | os.O_NONBLOCK, "r"), (1, os.O_RDWR, "rw")):
    try:
        n = os.open("/proc/self/fd/%d" % fd, fl)
        r.append("reopen%d%s=%d" % (fd, tag, os.fstat(n).st_ino))
        os.close(n)
    except OSError as e:
        r.append("err%d%s %d" % (fd, tag, e.errno))
print(" ".join(r), flush=True)
"""


def entry_review1(d, E):
    """審查第一輪（11-30）：M1（檔與管子不直接交給 proc，入口轉）、轉的對不對、daemon 拒、L1、L2、L4、L5。"""
    import socket as so_
    R = d.root
    W = os.path.join(d.dir, "rv1")
    os.makedirs(W, exist_ok=True)

    # ---- M1：uid 0 的 proc 經 /proc/self/fd 用更大的權限再開呼叫者的檔
    inp, logf = W + "/input.txt", W + "/log.txt"
    with open(inp, "w") as f:
        f.write("ORIGINAL INPUT\n")
    with open(logf, "w") as f:
        f.write("EARLIER SECRET\n")
    os.chmod(inp, 0o600)
    os.chmod(logf, 0o600)
    os.utime(inp, ns=(1_000_000_000, 1_000_000_000))
    in_mtime = os.stat(inp).st_mtime_ns
    with open(inp, "rb") as fi, open(logf, "ab") as fo:
        r = subprocess.run([E, "/usr/bin/python3", "-c", M1_PROBE], stdin=fi, stdout=fo, stderr=subprocess.PIPE, timeout=30)
    got_in, got_log = open(inp).read(), open(logf).read()
    probe_line = got_log.split("\n", 1)[1] if "\n" in got_log else ""
    # 審查第二輪之後：CMD 的 0 是 daemon 開的管子，寫的方式再開 /proc/self/fd/0 開得到（wrote0），但開到的是那條管子，不是 input.txt
    check("entry: M1 `< input.txt` (0600, outside the sky, uid 0 proc): reopening stdin for writing reaches only CMD's own relay pipe; "
          "the file is unchanged (content, size, mtime)",
          r.returncode == 0 and got_in == "ORIGINAL INPUT\n" and os.stat(inp).st_size == 15 and os.stat(inp).st_mtime_ns == in_mtime,
          (r.returncode, got_in, probe_line, r.stderr[-300:]))
    check("entry: M1 `>> log.txt`: CMD cannot reopen stdout for reading (the earlier log content stays unread)",
          got_log.startswith("EARLIER SECRET\n") and "EARLIER" not in probe_line and probe_line.strip(), (got_log, r.stderr[-300:]))
    check("entry: M1 ... nor fchmod the caller's files through the fds (both stay 0600)",
          stat.S_IMODE(os.stat(inp).st_mode) == 0o600 and stat.S_IMODE(os.stat(logf).st_mode) == 0o600,
          (oct(os.stat(inp).st_mode), oct(os.stat(logf).st_mode), probe_line))
    # 管子也一樣（匿名管子經 /proc/self/fd 能開另一頭，11-30 量的）。審查第二輪之後 CMD 拿到的是 daemon 開的管子：再開開得到，
    # 但開到的（與 0、1、2 本身）都不是呼叫者的那兩條（inode 不同）
    ir, iw = os.pipe()
    orr, ow = os.pipe()
    caller_ino = {os.fstat(ir).st_ino, os.fstat(ow).st_ino}
    p = subprocess.Popen([E, "/usr/bin/python3", "-c", M1_PIPE_PROBE], stdin=ir, stdout=ow, stderr=subprocess.PIPE)
    os.close(ir)
    os.close(ow)
    os.write(iw, b"pipe input\n")
    os.close(iw)
    out = b""
    while True:
        b_ = os.read(orr, 65536)
        if not b_:
            break
        out += b_
    os.close(orr)
    rc = p.wait(30)
    p.stderr.close()
    seen = {int(x) for x in re.findall(rb"=(\d+)", out)}
    check("entry: M1 with pipes: CMD's 0, 1, 2 and what it reopens through /proc/self/fd are not the caller's stdin or stdout pipe",
          rc == 0 and b"reopen0w=" in out and b"reopen1r=" in out and seen and not (seen & caller_ino), (rc, out, caller_ino))

    # ---- 轉的對不對
    big = os.urandom(3 << 20)
    bi, bo = W + "/big.bin", W + "/big.out"
    with open(bi, "wb") as f:
        f.write(big)
    with open(bi, "rb") as fi, open(bo, "wb") as fo:
        r = subprocess.run([E, "/usr/bin/cat"], stdin=fi, stdout=fo, stderr=subprocess.PIPE, timeout=60)
    check("entry: relay: 3 MiB of binary data `< file > file` through cat arrive whole", r.returncode == 0 and open(bo, "rb").read() == big,
          (r.returncode, os.path.getsize(bo), r.stderr[-300:]))
    r = subprocess.run([E, "/usr/bin/cat"], input=big, capture_output=True, timeout=60)
    check("entry: relay: 3 MiB of binary data through pipes (stdin and stdout) arrive whole", r.returncode == 0 and r.stdout == big,
          (r.returncode, len(r.stdout), r.stderr[-300:]))
    ap = W + "/append.txt"
    with open(ap, "w") as f:
        f.write("A\n")
    with open(ap, "ab") as fo:
        r = subprocess.run([E, "/usr/bin/sh", "-c", "echo 1; echo 2 >&2; echo 3; echo 4 >&2"], stdin=subprocess.DEVNULL, stdout=fo,
                           stderr=fo, timeout=30)
    check("entry: relay: `>> file 2>&1` appends, and stdout and stderr keep their order (A 1 2 3 4)",
          r.returncode == 0 and open(ap).read() == "A\n1\n2\n3\n4\n", (r.returncode, open(ap).read()))
    ef = W + "/err.txt"
    with open(ef, "wb") as fe:
        r = subprocess.run([E, "/usr/bin/sh", "-c", "echo out; echo e1 >&2; exit 3"], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=fe, timeout=30)
    check("entry: relay: `2> file` gets stderr, stdout goes to the pipe, exit 3 comes back",
          r.returncode == 3 and open(ef).read() == "e1\n" and r.stdout == b"out\n", (r.returncode, open(ef).read(), r.stdout))
    sf = W + "/sig.txt"
    with open(sf, "wb") as fo:
        r = subprocess.run([E, "/usr/bin/sh", "-c", "echo before; kill -9 $$"], stdin=subprocess.DEVNULL, stdout=fo,
                           stderr=subprocess.PIPE, timeout=30)
    check("entry: relay: `> file`, CMD killed by signal 9: exit 137 and what it wrote before is in the file",
          r.returncode == 137 and open(sf).read() == "before\n", (r.returncode, open(sf).read()))
    lf = W + "/lots.out"
    with open(lf, "wb") as fo:
        r = subprocess.run([E, "/usr/bin/python3", "-c", "import sys; sys.stdout.buffer.write(b'x' * (5 << 20))"],
                           stdin=subprocess.DEVNULL, stdout=fo, stderr=subprocess.PIPE, timeout=60)
    check("entry: relay: CMD writes 5 MiB and exits at once: all of it is in the file before the entry exits",
          r.returncode == 0 and os.path.getsize(lf) == 5 << 20, (r.returncode, os.path.getsize(lf)))
    # 不讀 stdin 的 CMD：呼叫者的管子一直不關，入口也照樣在 CMD 結束時退
    t0 = time.monotonic()
    p = subprocess.Popen([E, "/usr/bin/sh", "-c", "echo ign"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        rc = p.wait(15)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = None
    out = p.stdout.read()
    p.stdin.close()
    p.stdout.close()
    p.stderr.close()
    check("entry: relay: CMD that never reads stdin (the caller's pipe stays open): the entry exits with CMD, not waiting for EOF",
          rc == 0 and out == b"ign\n" and time.monotonic() - t0 < 10, (rc, out))
    r = subprocess.run([E, "/usr/bin/head", "-c", "10"], input=big, capture_output=True, timeout=60)
    check("entry: relay: CMD exits before stdin is used up (head -c 10 of 3 MiB through a pipe): exit 0, 10 bytes",
          r.returncode == 0 and r.stdout == big[:10], (r.returncode, len(r.stdout), r.stderr[-300:]))
    with open(bi, "rb") as fi:
        r = subprocess.run([E, "/usr/bin/sh", "-c", "exit 4"], stdin=fi, capture_output=True, timeout=60)
    check("entry: relay: CMD exits at once with a 3 MiB file as stdin: exit 4, no hang", r.returncode == 4, (r.returncode, r.stderr[-300:]))
    # stdin 是檔：CMD 沒讀到的部分留給呼叫者（照檔的位置退回去），`while read` 迴圈照常
    lines = W + "/lines.txt"
    with open(lines, "w") as f:
        f.write("l1\nl2\nl3\n")
    fd = os.open(lines, os.O_RDONLY)
    try:
        r = subprocess.run([E, "/usr/bin/sh", "-c", 'read x; echo "got $x"'], stdin=fd, capture_output=True, timeout=30)
        rest = os.read(fd, 100)
    finally:
        os.close(fd)
    check("entry: relay: stdin a file, CMD reads one line: the caller's file position is right after it (the rest is l2 l3)",
          r.returncode == 0 and r.stdout == b"got l1\n" and rest == b"l2\nl3\n", (r.returncode, r.stdout, rest))
    # stdout 的讀的人走了：CMD 跟直接拿管子時一樣收到 SIGPIPE（141）
    p = subprocess.Popen([E, "/usr/bin/yes"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    first = p.stdout.read(4)
    p.stdout.close()
    try:
        rc = p.wait(15)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = None
    err = p.stderr.read()
    p.stderr.close()
    # 審查第二輪之後（轉經 daemon 開的管子）：跟直接拿管子一樣是 SIGPIPE（141），不再有 EPIPE、退 1
    check("entry: relay: the reader of stdout goes away (yes | head): CMD is killed by SIGPIPE (141), as with the caller's own pipe",
          first == b"y\ny\n" and rc == 141 and b"Broken pipe" not in err, (first, rc, err))
    # proc 拿到的是什麼：檔、管子 → daemon 開的管子；/dev/null、終端機照交
    kinds = "import os\nprint(' '.join(os.readlink('/proc/self/fd/%d' % d).split(':')[0] for d in (0, 1, 2)))"
    with open(inp, "rb") as fi:
        r = subprocess.run([E, "/usr/bin/python3", "-c", kinds], stdin=fi, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30)
    r2 = subprocess.run([E, "/usr/bin/python3", "-c", kinds], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL, timeout=30)
    check("entry: relay: a file and pipes reach the proc as pipes; /dev/null as /dev/null (pipe pipe /dev/null; /dev/null pipe /dev/null)",
          r.stdout == b"pipe pipe /dev/null\n" and r2.stdout == b"/dev/null pipe /dev/null\n", (r.stdout, r2.stdout))
    import pty
    mfd, sfd = pty.openpty()
    try:
        r = subprocess.run([E, "/usr/bin/sh", "-c", "test -t 0 && test -t 2 && echo tty"], stdin=sfd, stdout=subprocess.PIPE,
                           stderr=sfd, timeout=30)
    finally:
        os.close(sfd)
        os.close(mfd)
    check("entry: a terminal is handed over as it is (not relayed): CMD sees a tty on 0 and 2", r.returncode == 0 and r.stdout == b"tty\n",
          (r.returncode, r.stdout))

    # ---- daemon 這邊：別的程式自己講 socket，交檔或管子也拒
    fi = os.open(inp, os.O_RDONLY)
    pr, pw = os.pipe()
    fifo = W + "/fifo"
    os.mkfifo(fifo, 0o600)
    ff = os.open(fifo, os.O_RDWR)
    sa, sb = so_.socketpair()
    nul = os.open("/dev/null", os.O_RDWR)
    res = {}
    try:
        for label, fds in (("file", [fi, sb.fileno(), sb.fileno()]), ("pipe", [sb.fileno(), pw, sb.fileno()]),
                           ("fifo", [sb.fileno(), sb.fileno(), ff]), ("ok", [nul, sb.fileno(), sb.fileno()])):
            try:
                tok, c = stdio_token(d, fds)
                c.close()
            except OSError as e:
                tok = repr(e)
            res[label] = tok
    finally:
        for x in (fi, pr, pw, ff, nul):
            os.close(x)
        sa.close()
        sb.close()
    check("entry: the daemon refuses a regular file, a pipe, a FIFO from any client of .aos/entry/stdio (says which and why)",
          res["file"].startswith("error stdin is a regular file") and res["pipe"].startswith("error stdout is a pipe")
          and res["fifo"].startswith("error stderr is a pipe") and "/proc/self/fd" in res["file"], res)
    check("entry: ... and takes sockets and /dev/null", res["ok"].startswith("ok "), res)

    # ---- L5：入口被 SIGKILL，daemon 殺掉它起的那隻
    p = subprocess.Popen([E, "/usr/bin/sleep", "100"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    up = wait_for(lambda: [n for n in proc_names(d) if n.startswith("exec-") and d.fact(n, "state") == "alive\n"], 10)
    p.kill()
    p.wait(10)
    p.stdout.close()
    p.stderr.close()
    dead = up and wait_for(lambda: d.fact(up[0], "state") == "dead\n", 5)
    exitf = d.fact(up[0], "exit") if up else ""
    check("entry: L5 the entry is SIGKILLed: its connection drops and the daemon kills the proc (dead within 5 s, signal 9)",
          up and dead and "signal 9" in (exitf or ""), (up, exitf))
    if up:
        d.ctl("forget -k " + up[0])

    # ---- L1：沒送東西的連線不擋別人
    idle = []
    for i in range(3):
        s_ = so_.socket(so_.AF_UNIX, so_.SOCK_SEQPACKET)
        s_.connect(R + "/.aos/entry/stdio")
        idle.append(s_)
    t0 = time.monotonic()
    rc, so, se = run_entry(E, ["/usr/bin/true"])
    took = time.monotonic() - t0
    for s_ in idle:
        s_.close()
    check("entry: L1 three idle connections to .aos/entry/stdio do not hold up an entry (exit 0 in under 2 s)",
          rc == 0 and took < 2, (rc, round(took, 2), se))

    # ---- L4：假的夾裡的 .aos/kernel/exec 是指到真入口的 symlink：不當成 daemon
    fake = W + "/fake"
    os.makedirs(fake + "/.aos/decl/aos/ctl/file", exist_ok=True)
    os.makedirs(fake + "/.aos/entry", exist_ok=True)
    os.makedirs(fake + "/.aos/kernel", exist_ok=True)
    open(fake + "/ctl", "w").close()
    open(fake + "/events", "w").close()
    open(fake + "/.aos/decl/aos/ctl/file/path", "w").write("ctl\n")
    open(fake + "/.aos/entry/template.json", "w").write("{}")
    os.symlink(E, fake + "/.aos/kernel/exec")
    ls = so_.socket(so_.AF_UNIX, so_.SOCK_SEQPACKET)
    ls.bind(fake + "/.aos/entry/stdio")
    ls.listen(4)
    ls.setblocking(False)
    try:
        rc, so, se = run_entry(fake + "/.aos/kernel/exec", ["/usr/bin/true"], timeout=20)
    except subprocess.TimeoutExpired:
        rc, so, se = None, "", "timed out"
    try:
        ls.accept()[0].close()
        reached = True
    except BlockingIOError:
        reached = False
    ls.close()
    check("entry: L4 a fake folder whose .aos/kernel/exec is a symlink to the real entry: exit 125, the fake socket got no connection, the fake ctl stays empty",
          rc == 125 and not reached and os.path.getsize(fake + "/ctl") == 0, (rc, reached, se))
    # 12-02 審查 L4：舊位置 .aos/exec 是 symlink 也一樣不跑
    os.symlink(E, fake + "/.aos/exec")
    ls = so_.socket(so_.AF_UNIX, so_.SOCK_SEQPACKET)
    os.unlink(fake + "/.aos/entry/stdio")
    ls.bind(fake + "/.aos/entry/stdio")
    ls.listen(4)
    ls.setblocking(False)
    try:
        rc, so, se = run_entry(fake + "/.aos/exec", ["/usr/bin/true"], timeout=20)
    except subprocess.TimeoutExpired:
        rc, so, se = None, "", "timed out"
    try:
        ls.accept()[0].close()
        reached = True
    except BlockingIOError:
        reached = False
    ls.close()
    check("entry: L4 the same with the old place: a fake folder whose .aos/exec is a symlink to the real entry: exit 125 "
          "'is a symlink', the fake socket got no connection, the fake ctl stays empty",
          rc == 125 and "/.aos/exec is a symlink" in se and not reached and os.path.getsize(fake + "/ctl") == 0,
          (rc, reached, se))

    # ---- 12-02 審查：新位置要是 K/.aos/kernel/exec——上一層叫 kernel 還不夠，再上一層要是 K 的 .aos
    #      （假目錄看起來像 daemon 的目錄；入口複本在 F/xxx/kernel/exec。xxx 旁邊的 .aos 是另一個真夾、或指到 xxx 的 symlink）
    for how in ("dir", "symlink"):
        fr = W + "/fake-notaos-" + how
        os.makedirs(fr + "/.aos/decl/aos/ctl/file" if how == "dir" else fr, exist_ok=True)
        os.makedirs(fr + "/xxx/decl/aos/ctl/file", exist_ok=True)
        os.makedirs(fr + "/xxx/kernel", exist_ok=True)
        for f in ("ctl", "events", "status"):
            open(fr + "/" + f, "w").close()
        if how == "dir":
            open(fr + "/.aos/decl/aos/ctl/file/path", "w").write("ctl\n")
        else:
            os.symlink("xxx", fr + "/.aos")
        open(fr + "/xxx/decl/aos/ctl/file/path", "w").write("ctl\n")
        x = fr + "/xxx/kernel/exec"
        shutil.copy(ENTRY_BIN, x)
        os.chmod(x, 0o755)
        r = run_entry(x, ["/usr/bin/true"], timeout=20)
        check("entry: a copy of the entry at F/xxx/kernel/exec (F/.aos is %s, not xxx): exit 125 'I am not at "
              "K/.aos/kernel/exec', F's ctl stays empty" % ("another folder" if how == "dir" else "a symlink to xxx"),
              r[0] == 125 and "I am not at K/.aos/kernel/exec" in r[2] and os.path.getsize(fr + "/ctl") == 0, r)

    # ---- 12-01【擬】：入口照新的宣告形狀（.aos/decl/aos/ctl/file/path）認 daemon 的目錄；只有舊的 ctl/kind 的照拒
    #      （入口是真的複本、不是 symlink，所以走得到「認目錄」那一步；新形狀的假目錄過了這步、在後面才停：沒有範本、沒有 socket）
    for shape in ("old", "new"):
        fr = W + "/fake-" + shape
        os.makedirs(fr + "/.aos/decl/aos/ctl", exist_ok=True)
        os.makedirs(fr + "/procs/w/.aos/decl/aos", exist_ok=True)
        os.makedirs(fr + "/.aos/kernel", exist_ok=True)
        os.makedirs(fr + "/procs/w/.aos/kernel", exist_ok=True)
        for f in ("ctl", "events", "status"):
            open(fr + "/" + f, "w").close()
        if shape == "old":
            open(fr + "/.aos/decl/aos/ctl/kind", "w").write("file\n")
        else:
            os.makedirs(fr + "/.aos/decl/aos/ctl/file", exist_ok=True)
            open(fr + "/.aos/decl/aos/ctl/file/path", "w").write("ctl\n")
        open(fr + "/procs/w/name", "w").write("w\n")
        open(fr + "/procs/w/.aos/decl/aos/proc", "w").close()
        for x in (fr + "/.aos/kernel/exec", fr + "/procs/w/.aos/kernel/exec"):
            shutil.copy(ENTRY_BIN, x)
            os.chmod(x, 0o755)
        r1 = run_entry(fr + "/.aos/kernel/exec", ["/usr/bin/true"], timeout=20)
        r2 = run_entry(fr + "/procs/w/.aos/kernel/exec", ["/usr/bin/true"], timeout=20)
        empty = os.path.getsize(fr + "/ctl") == 0
        if shape == "old":
            check("entry: a copy of the entry in a fake folder with only the old .aos/decl/aos/ctl/kind (no ctl/file/path): "
                  "exit 125, 'neither a daemon's directory', its ctl stays empty",
                  r1[0] == 125 and "neither a daemon's directory (no ctl, no .aos/decl/aos/ctl/file/path)" in r1[2] and empty,
                  (r1, empty))
            check("entry: ... and from its procs/w/: exit 125, 'procs/w/ is not inside a daemon's directory'",
                  r2[0] == 125 and "procs/w/ is not inside a daemon's directory" in r2[2] and empty, (r2, empty))
        else:
            check("entry: the same fake folder with the new .aos/decl/aos/ctl/file/path is taken for a daemon's directory "
                  "(it stops later: no template; exit 125, its ctl stays empty)",
                  r1[0] == 125 and "has no template for top-level procs" in r1[2] and "neither" not in r1[2] and empty, (r1, empty))
            check("entry: ... and its procs/w/ is taken for a proc's folder in it (it stops at the missing .aos/entry/stdio)",
                  r2[0] == 125 and "cannot reach the daemon's .aos/entry/stdio" in r2[2] and "not inside" not in r2[2] and empty,
                  (r2, empty))

    # ---- L2：.aos/entry/stdio 被刪掉，daemon 一秒內重擺
    try:
        os.unlink(R + "/.aos/entry/stdio")
        un = "unlinked"
    except OSError as e:
        un = repr(e)
    back = wait_for(lambda: os.path.exists(R + "/.aos/entry/stdio"), 5)
    rc, so, se = run_entry(E, ["/usr/bin/sh", "-c", "echo again"])
    check("entry: L2 .aos/entry/stdio unlinked from outside: the daemon makes it again, the entry works again",
          back and rc == 0 and so == "again\n", (un, back, rc, se))


def entry_review2(d, E):
    """審查第二輪（11-30）：轉改經 daemon 開的管子（L-b：/dev/stdout 這類照用、SIGPIPE）、M1 照樣擋住、L-a、L-c、L-e、新的交法。"""
    import socket as so_
    R = d.root
    W = os.path.join(d.dir, "rv2")
    os.makedirs(W, exist_ok=True)

    # ---- L-b：/dev/stdin、/dev/stdout、/dev/stderr、/proc/self/fd/1 在轉的時候照用
    r = subprocess.run([E, "/usr/bin/sh", "-c", "echo a > /dev/stdout; echo b > /dev/stderr; echo c > /proc/self/fd/1; "
                        "cat /dev/stdin; echo t | tee /dev/stderr"], input=b"in\n", capture_output=True, timeout=30)
    check("entry: L-b relayed through pipes: /dev/stdout, /dev/stderr, /proc/self/fd/1 open and work, cat /dev/stdin reads the "
          "caller's stdin, tee /dev/stderr works", r.returncode == 0 and r.stdout == b"a\nc\nin\nt\n" and r.stderr == b"b\nt\n",
          (r.returncode, r.stdout, r.stderr))
    fi_, fo_ = W + "/devin.txt", W + "/devout.txt"
    with open(fi_, "w") as f:
        f.write("filein\n")
    with open(fi_, "rb") as a, open(fo_, "wb") as b:
        r = subprocess.run([E, "/usr/bin/sh", "-c", "cat /dev/stdin > /dev/stdout; echo x >> /dev/stdout; echo e > /dev/stderr"],
                           stdin=a, stdout=b, stderr=subprocess.PIPE, timeout=30)
    check("entry: L-b relayed files (`< file > file`): cat /dev/stdin > /dev/stdout copies the file, >> /dev/stdout appends",
          r.returncode == 0 and open(fo_).read() == "filein\nx\n" and r.stderr == b"e\n", (r.returncode, open(fo_).read(), r.stderr))
    r = subprocess.run([E, "/usr/bin/python3", "-c", "import sys; open('/dev/stdout', 'w').write('py\\n')"], stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=30)
    check("entry: L-b open('/dev/stdout', 'w') in python works when stdout is relayed", r.returncode == 0 and r.stdout == b"py\n",
          (r.returncode, r.stdout, r.stderr[-300:]))

    # ---- SIGPIPE 穩定：五次都是 141
    rcs = []
    for _ in range(5):
        p = subprocess.Popen([E, "/usr/bin/yes"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p.stdout.read(2)
        p.stdout.close()
        try:
            rcs.append(p.wait(15))
        except subprocess.TimeoutExpired:
            p.kill()
            rcs.append(None)
        p.stderr.close()
    check("entry: reader gone (yes | head -1), five runs: always 141 (SIGPIPE), never EPIPE and exit 1", rcs == [141] * 5, rcs)

    # ---- M1 照樣擋住：CMD 往自己的 stdin 管子塞東西，呼叫者那個檔的位置不會被移到開頭之前（最多還回入口讀了的那麼多）
    gb = W + "/giveback.txt"
    with open(gb, "w") as f:
        f.write("l1\nl2\n")
    fd = os.open(gb, os.O_RDONLY)
    os.lseek(fd, 3, os.SEEK_SET)
    try:
        r = subprocess.run([E, "/usr/bin/python3", "-c", "import os\nn = os.open('/proc/self/fd/0', os.O_WRONLY)\nos.write(n, b'J' * 100)"],
                           stdin=fd, capture_output=True, timeout=30)
        pos = os.lseek(fd, 0, os.SEEK_CUR)
    finally:
        os.close(fd)
    check("entry: M1 CMD writes 100 bytes into its own stdin pipe and reads nothing: the caller's file is unchanged and its position "
          "goes back to where it was (3), no further", r.returncode == 0 and pos == 3 and open(gb).read() == "l1\nl2\n"
          and b"give back" not in r.stderr, (r.returncode, pos, r.stderr[-300:]))

    # ---- L-a：寫不進呼叫者的檔（EFBIG 代替 ENOSPC）：一行 note、退出碼不是 0
    lim = W + "/lim.out"
    r = subprocess.run(["/bin/sh", "-c", "trap '' XFSZ; ulimit -f 64; exec \"$0\" /usr/bin/sh -c 'head -c 150000 /dev/zero' > \"$1\"",
                        E, lim], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    se = r.stderr.decode(errors="replace")
    check("entry: L-a the caller's stdout file cannot take more (ulimit -f): a note names stdout and the error, exit is not 0",
          r.returncode != 0 and "note" in se and "stdout" in se and "File too large" in se and os.path.getsize(lim) < 150000,
          (r.returncode, se, os.path.getsize(lim)))

    # ---- L-c：`>> f 2>> f`（同一個檔開兩次、都是附加）：先後照 CMD 寫的
    ap = W + "/append2.txt"
    with open(ap, "w") as f:
        f.write("A\n")
    with open(ap, "ab") as f1, open(ap, "ab") as f2:
        r = subprocess.run([E, "/usr/bin/sh", "-c", "i=0; while [ $i -lt 200 ]; do echo o$i; echo e$i >&2; i=$((i+1)); done"],
                           stdin=subprocess.DEVNULL, stdout=f1, stderr=f2, timeout=60)
    want = "A\n" + "".join("o%d\ne%d\n" % (i, i) for i in range(200))
    got = open(ap).read()
    check("entry: L-c `>> f 2>> f` (one file opened twice for appending): stdout and stderr keep CMD's order",
          r.returncode == 0 and got == want, (r.returncode, len(got), got[:200]))

    # ---- L-e：64 條連線在等時，入口說的是 daemon 回的那句
    idle = []
    try:
        for i in range(64):
            s_ = so_.socket(so_.AF_UNIX, so_.SOCK_SEQPACKET)
            s_.connect(R + "/.aos/entry/stdio")
            idle.append(s_)
        res = [run_entry(E, ["/usr/bin/true"]) for _ in range(3)]
    finally:
        for s_ in idle:
            s_.close()
    check("entry: L-e 64 connections already waiting: the entry exits 125 with the daemon's text (64 connections ...), three runs",
          all(rc == 125 and "64 connections are already waiting" in se for rc, so, se in res), res)

    # ---- 新的交法：要管子的串流由 daemon 開管子；直接送管子照舊拒
    def ask(spec, fds):
        s = so_.socket(so_.AF_UNIX, so_.SOCK_SEQPACKET)
        s.settimeout(5)
        s.connect(R + "/.aos/entry/stdio")
        anc = [(so_.SOL_SOCKET, so_.SCM_RIGHTS, bytes(__import__("array").array("i", fds)))] if fds else []
        s.sendmsg([spec.encode()], anc)
        msg, anc, _, _ = s.recvmsg(256, so_.CMSG_SPACE(8 * 4))
        got = []
        for lvl, typ, data in anc:
            if lvl == so_.SOL_SOCKET and typ == so_.SCM_RIGHTS:
                a = __import__("array").array("i")
                a.frombytes(data[:len(data) - len(data) % 4])
                got += list(a)
        return msg.decode(), got, s
    pr, pw = os.pipe()
    sa, sb = so_.socketpair()
    try:
        msg, got, c = ask("stdio fd fd fd", [sb.fileno(), pw, sb.fileno()])
        c.close()
        for x in got:
            os.close(x)
        msg2, got2, c2 = ask("stdio pipe fd pipe", [pw])
        c2.close()
        for x in got2:
            os.close(x)
    finally:
        for x in (pr, pw):
            os.close(x)
        sa.close()
        sb.close()
    check("entry: a client that sends a pipe is refused, in the new form too (stdio fd fd fd / stdio pipe fd pipe)",
          msg.startswith("error stdout is a pipe") and msg2.startswith("error stdout is a pipe") and not got and not got2, (msg, msg2))
    msg, got, c = ask("stdio pipe pipe pipe1", [])
    m = re.fullmatch(r"ok ([0-9a-f]{32})\n", msg)
    kinds_ = [stat.S_ISFIFO(os.fstat(x).st_mode) for x in got]
    out = b""
    if m and len(got) == 3:
        line = 'start -json {"name":"pp","argv":["/usr/bin/sh","-c","cat; echo err >&2"],"stdio":"%s"' % m.group(1)
        line += ',' + json.dumps(entry_template(), separators=(",", ":"))[1:]
        r1 = d.ctl(line)
        os.close(got[1])
        os.write(got[0], b"hi\n")
        os.close(got[0])
        while True:
            b_ = os.read(got[2], 4096)
            if not b_:
                break
            out += b_
        os.close(got[2])
    else:
        r1 = None
        for x in got:
            os.close(x)
    c.close()
    check("entry: `stdio pipe pipe pipe1` with no fds: ok, the daemon's pipes come back (stdin's write end, a copy of its read end, "
          "the shared stdout/stderr read end); a proc started with the token reads and writes through them",
          m and kinds_ == [True] * 3 and r1 == (0, "done", "-") and out == b"hi\nerr\n", (msg, kinds_, r1, out))
    wait_for(lambda: d.fact("pp", "state") == "dead\n", 5)
    d.ctl("forget pp")
    for spec in ("stdio pipe1 fd fd", "stdio fd pipe1 fd", "stdio pipe fd pipe1", "stdio pipe pipe bogus", "stdio pipe pipe"):
        msg, got, c = ask(spec, [])
        c.close()
        for x in got:
            os.close(x)
        if not msg.startswith("error "):
            break
    check("entry: a malformed request (pipe1 not on stderr or without a stdout pipe, unknown word, two words) is refused",
          msg.startswith("error "), (spec, msg))


def idle_cpu():
    """entry_idle 用的那顆 CPU（這支測試可以跑的第一顆）"""
    return min(os.sched_getaffinity(0))


def entry_idle(E, argv, ready, after=6):
    """跑入口 E argv，讓入口在 CPU 上排最後：入口 SCHED_IDLE、跟這支測試釘在同一顆 CPU，這支測試在讀的時候入口跑不到。
    ready(p) 為真（最多等 15 秒；這段時間沒人讀 stdout，管子塞滿、入口睡在 ppoll 等呼叫者的管子可寫）就送 SIGTERM 給入口、
    馬上一直讀 stdout：入口下一次跑到時，在 ppoll 裡重掃發現呼叫者的管子已經可寫，ppoll 回正數、核心把原本的遮罩放回去，
    訊號留在 pending（12-01 公司 WSL 量到的情形，這樣排就每次都碰得到）；之後每次 ppoll 也都馬上有 fd 就緒。
    回 (ready 的值, 退出碼（送訊號後 after 秒內沒讀到 EOF 就 SIGKILL 入口、回 None）, 送訊號到讀到 EOF 幾秒, 讀到幾位元組, stderr)"""
    cpus = os.sched_getaffinity(0)
    k = idle_cpu()
    os.sched_setaffinity(0, {k})   # 只有這條執行緒
    try:
        p = subprocess.Popen([sys.executable, "-I", "-c", "import os, sys; os.sched_setaffinity(0, {%d}); "
                              "os.sched_setscheduler(0, os.SCHED_IDLE, os.sched_param(0)); os.execv(sys.argv[1], sys.argv[1:])" % k,
                              E] + argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        ok = wait_for(lambda: ready(p), 15)
        p.send_signal(signal.SIGTERM)
        t0 = time.monotonic()
        got, killed = 0, False
        fd = p.stdout.fileno()
        while True:
            if not killed and time.monotonic() - t0 > after:
                p.kill()
                killed = True
            if select.select([fd], [], [], 0.2)[0]:
                b_ = os.read(fd, 1 << 16)
                if not b_:
                    break
                got += len(b_)
        took = round(time.monotonic() - t0, 2)
        rc = p.wait()
        err = p.stderr.read().decode(errors="replace")
        p.stdout.close()
        p.stderr.close()
        return ok, None if killed else rc, took, got, err
    finally:
        os.sched_setaffinity(0, cpus)


def entry_review3(d, E):
    """審查第三輪（11-30）：L1 空訊息帶來的 fd 不留在 daemon、L2 開反了方向的 stdin/stdout 跟直接跑一樣、L3 轉到一半收到訊號不回 0。"""
    import socket as so_
    import array as ar_
    R = d.root
    W = os.path.join(d.dir, "rv3")
    os.makedirs(W, exist_ok=True)

    # ---- L1：長度 0 的訊息帶 8 個 fd（serve 那條路）、帶 12 個（控制區放不下、截斷）、64 條等著時被拒的那條路
    def nfd():
        return len(os.listdir("/proc/%d/fd" % d.pid))
    time.sleep(0.5)
    before = nfd()
    nul = os.open("/dev/null", os.O_RDONLY)
    try:
        for k in (8, 12):
            for _ in range(15):
                s_ = so_.socket(so_.AF_UNIX, so_.SOCK_SEQPACKET)
                s_.connect(R + "/.aos/entry/stdio")
                s_.sendmsg([b""], [(so_.SOL_SOCKET, so_.SCM_RIGHTS, bytes(ar_.array("i", [nul] * k)))])
                s_.close()
        mid = wait_for(lambda: nfd() <= before + 2 and "ok", 5)
        after1 = nfd()
        idle = []
        try:
            for _ in range(64):
                s_ = so_.socket(so_.AF_UNIX, so_.SOCK_SEQPACKET)
                s_.connect(R + "/.aos/entry/stdio")
                idle.append(s_)
            time.sleep(0.3)
            for _ in range(15):
                s_ = so_.socket(so_.AF_UNIX, so_.SOCK_SEQPACKET)
                s_.connect(R + "/.aos/entry/stdio")
                try:   # 被拒的那條 daemon 可能已經關了
                    s_.sendmsg([b""], [(so_.SOL_SOCKET, so_.SCM_RIGHTS, bytes(ar_.array("i", [nul] * 8)))])
                except OSError:
                    pass
                time.sleep(0.02)
                s_.close()
        finally:
            for s_ in idle:
                s_.close()
    finally:
        os.close(nul)
    end = wait_for(lambda: nfd() <= before + 2 and "ok", 6)
    check("entry: L1 empty messages carrying fds (30 x 8, 15 x 12 with a truncated control buffer, 15 x 8 refused while 64 wait): "
          "the daemon's fd count comes back to where it was", mid == "ok" and end == "ok", (before, after1, nfd()))

    # ---- L2：開反了方向的 stdin（0>f）、stdout／stderr（1<f、2<f）：跟直接跑的退出碼一樣，入口不多說話
    f = W + "/wrongway.txt"
    with open(f, "w") as x:
        x.write("keep\n")
    def both(script, which):
        """同一句 sh 直接跑與經入口跑（which 那個 fd 開反了方向）；回 [(退出碼, stdout, stderr)]x2"""
        out = []
        for argv in (["/usr/bin/sh", "-c", script], [E, "/usr/bin/sh", "-c", script]):
            fd = os.open(f, os.O_WRONLY | os.O_APPEND if which == 0 else os.O_RDONLY)
            try:
                kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
                kw[("stdin", "stdout", "stderr")[which]] = fd
                r = subprocess.run(argv, timeout=30, **kw)
            finally:
                os.close(fd)
            out.append((r.returncode, r.stdout or b"", r.stderr or b""))
        return out
    res = {}
    for name, script, which in (("true 0>f", "true", 0), ("cat 0>f", "cat", 0), ("true 1<f", "true", 1),
                                ("echo 1<f", "/usr/bin/echo hi", 1), ("echo >&2 2<f", "/usr/bin/echo hi >&2; echo out", 2)):
        res[name] = both(script, which)
    ok = all(n[0] == e[0] and b"aos-daemon entry" not in e[2] for n, e in res.values())
    check("entry: L2 a stream open the wrong way round (stdin write-only, stdout or stderr read-only): the same exit code as run "
          "directly (true 0>f 0, cat 0>f 1, true 1<f 0, echo 1<f 1, echo >&2 2<f 1), and no note from the entry", ok, res)
    n_, e_ = res["cat 0>f"]
    check("entry: L2 ... cat 0>f reads EBADF as it does natively (the same `Bad file descriptor` line, nothing else, on stderr); the "
          "file is unchanged",
          b"Bad file descriptor" in n_[2] and e_[2] == n_[2] and open(f).read() == "keep\n", res["cat 0>f"])
    check("entry: L2 ... with stderr read-only, stdout still arrives (echo >&2 2<f; echo out)", res["echo >&2 2<f"][1][1] == b"out\n",
          res["echo >&2 2<f"])

    # ---- L3：CMD 寫了 120,000 位元組就退 0（daemon 的管子與呼叫者的管子各 64 KiB 裝得下，CMD 不會卡住）；讀的人不讀；入口在轉剩下的時候收到 SIGTERM -> 128+15，一行 note
    p = subprocess.Popen([E, "/usr/bin/sh", "-c", "head -c 120000 /dev/zero"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    time.sleep(1.5)   # CMD 寫完退了、被 forget：入口卡在把剩下的寫給不讀的呼叫者
    gone = wait_for(lambda: not [n for n in proc_names(d) if n.startswith("exec-%d-" % p.pid)] and "gone", 15)
    time.sleep(0.2)
    p.send_signal(signal.SIGTERM)
    got = 0
    while True:
        b_ = p.stdout.read(65536)
        if not b_:
            break
        got += len(b_)
    try:
        rc = p.wait(15)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = None
    err = p.stderr.read().decode(errors="replace")
    p.stdout.close()
    p.stderr.close()
    check("entry: L3 SIGTERM to the entry while it still copies CMD's output (CMD exited 0, reader slow): exit 143, a note, "
          "output short", gone == "gone" and rc == 143 and "note" in err and "signal 15" in err and got < 120000, (gone, rc, got, err[-300:]))
    # 同樣的跑法不送訊號：全部到、退 0
    r = subprocess.run([E, "/usr/bin/sh", "-c", "head -c 120000 /dev/zero"], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    check("entry: L3 ... without the signal: all 120,000 bytes, exit 0, nothing on stderr", r.returncode == 0 and len(r.stdout) == 120000
          and r.stderr == b"", (r.returncode, len(r.stdout), r.stderr[-200:]))

    # ---- 訊號碰上就緒的 fd（12-01，公司 WSL 量到 L3 四次都回 0）：ppoll 因為 fd 就緒回正數時，核心把原本的遮罩放回去，訊號留在
    # pending、處理函式沒跑。entry_idle 把入口排成每次都碰上這種情形。
    # relay_drain：跟 L3 一樣（CMD 寫了 120,000 位元組就退 0、讀的人先不讀），送 SIGTERM 之後讀的人馬上一直讀：要 143、一行 note、輸出短
    seen = []
    def came_and_went(p):   # CMD 起了、又被 forget 掉：入口已經在 relay_drain，卡在把剩下的寫給不讀的呼叫者
        here = [n for n in proc_names(d) if n.startswith("exec-%d-" % p.pid)]
        seen.extend(here[:1])
        return seen and not here and time.sleep(0.2) is None and "gone"
    ok, rc, took, got, err = entry_idle(E, ["/usr/bin/sh", "-c", "head -c 120000 /dev/zero; sleep 0.5"], came_and_went)
    check("entry: L3 ... the same, but the caller reads at once after the signal, before the entry runs again (ppoll then returns "
          "ready fds with the signal still pending, in relay_drain): exit 143, a note, output short",
          ok == "gone" and rc == 143 and "signal 15" in err and got < 120000, (ok, rc, took, got, err[-300:]))
    # wait_exit：CMD 一直寫（cat /dev/zero，也釘在同一顆 CPU：入口一讀空 daemon 的管子它就搶先補滿），送 SIGTERM 之後讀的人一直讀：
    # 入口每次 ppoll 都馬上有 fd 就緒、從不睡，要照樣把訊號轉給 CMD、退 143（以前一直轉下去不停）
    ok, rc, took, got, err = entry_idle(E, ["/usr/bin/taskset", "-c", str(idle_cpu()), "/usr/bin/cat", "/dev/zero"],
                                        lambda p: [n for n in proc_names(d) if n.startswith("exec-%d-" % p.pid)] and
                                        time.sleep(0.3) is None and "up")
    # 改之前（公司 WSL 量 8 次）：送訊號後還轉了 4～550 MB、0.1～6 秒，有一次 6 秒內沒停；改之後每次都是 196608（三個 64 KiB：
    # 呼叫者的管子、入口手上的、daemon 的管子裡本來就有的）
    check("entry: SIGTERM while CMD keeps writing, the caller reads at once after the signal (ppoll in wait_exit returns ready fds "
          "with the signal still pending): passed on to CMD at once, exit 143, under 1 MiB copied after the signal",
          ok == "up" and rc == 143 and 0 < got < 1 << 20, (ok, rc, took, got, err[-300:]))

    # ---- 12-01 審查 L2：呼叫者擋著 SIGTERM 起入口（遮罩跨 exec 帶進來）：ppoll 照原遮罩一直擋著它，以前就從來不轉；take_pending
    # 也不准把它收走。CMD 先睡 1 秒再寫，SIGTERM 在它寫之前送到：之後每次 ppoll 回正數（"a"、"b"、exit 那行）都會去收一次
    def run_blocked(script, then):
        was = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})   # 子行程照這條執行緒的遮罩起（不用 preexec_fn）
        try:
            p = subprocess.Popen([E, "/usr/bin/sh", "-c", script], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, was)
        up = wait_for(lambda: [n for n in proc_names(d) if n.startswith("exec-%d-" % p.pid)] and "up", 10)
        p.send_signal(signal.SIGTERM)
        then(p)
        try:
            out, err = p.communicate(timeout=20)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
            rc = None
        return up, rc, out, err
    up, rc, out, err = run_blocked("sleep 1; echo a; sleep 1; echo b", lambda p: None)
    check("entry: L2 (12-01 review) the caller started the entry with SIGTERM blocked: a SIGTERM is not passed on (CMD runs to "
          "the end, exit 0, both lines, no note)", up == "up" and rc == 0 and out == b"a\nb\n" and err == b"", (up, rc, out, err[-300:]))
    up, rc, out, err = run_blocked("sleep 100", lambda p: (time.sleep(0.3), p.send_signal(signal.SIGINT)))
    check("entry: L2 ... the same with SIGTERM blocked and pending: a SIGINT after it is still passed on (exit 130)",
          up == "up" and rc == 130, (up, rc, out, err[-300:]))


def t_entry():
    check("entry: the entry helper is built (%s)" % ENTRY_BIN, os.access(ENTRY_BIN, os.X_OK))
    d = entry_daemon("entry")
    if not check("entry: daemon up with exec_template in the daemon config", d.pid and init_up(d), d.err()):
        return
    R = d.root
    E = R + "/.aos/kernel/exec"
    base = R + "/.aos/decl/aos"

    # ---- 擺了什麼
    try:
        st = os.stat(E)
        head = open(E, "rb").read(4)
    except OSError as e:
        st, head = None, repr(e)
    check("entry: .aos/kernel/exec is a regular file, mode 0555, an ELF", st and stat.S_ISREG(st.st_mode) and
          stat.S_IMODE(st.st_mode) == 0o555 and head == b"\x7fELF", (st, head))
    check("entry: .aos/kernel/exec holds the same bytes as build/bin/aos-daemon-entry",
          st and open(E, "rb").read() == open(ENTRY_BIN, "rb").read())
    # 12-01 審查 L6：入口寫死的 ctl、EBUSY、status aos_ctl_error（entry.c 的 CTL_* 四個 #define）跟 daemon 擺的三個宣告檔一致
    esrc = open(os.path.join(HERE, "..", "entry", "entry.c")).read()
    def define(n):
        m = re.search(r'^#define %s ("?)([^"\s]+)\1\s' % n, esrc, re.M)
        return m.group(2) if m else None
    mine = [define("CTL_PATH"), define("CTL_BUSY"), "%s %s" % (define("CTL_ERROR_FILE"), define("CTL_ERROR_KEY"))]
    fb = base + "/ctl/file/"
    theirs = [read(fb + f).rstrip("\n") if os.path.exists(fb + f) else None for f in ("path", "busy", "error")]
    check("entry: what the entry has written in (CTL_PATH, CTL_BUSY, CTL_ERROR_FILE CTL_ERROR_KEY in entry.c: %s) is what the "
          "daemon's .aos/decl/aos/ctl/file/{path,busy,error} say, and the built entry has the error key in it" % mine,
          None not in mine[:2] and None not in theirs and mine == theirs and
          ("\n%s: " % define("CTL_ERROR_KEY")).encode() in open(ENTRY_BIN, "rb").read(), (mine, theirs))
    check("entry: there is no .aos/decl/aos/exec/ any more (12-01: the entry is at .aos/kernel/exec, spec 15)",
          not os.path.lexists(base + "/exec") and not os.path.lexists(R + "/procs/main/.aos/decl/aos/exec"))
    # 舊名 .aos/exec：這一版還擺，跟 .aos/kernel/exec 同一份內容（不是 symlink：入口不從 symlink 跑）
    OE = R + "/.aos/exec"
    check("entry: the old name .aos/exec (this version only) is a regular file, 0555, the same bytes; procs/main/.aos/exec too",
          all(os.path.isfile(x) and not os.path.islink(x) and stat.S_IMODE(os.stat(x).st_mode) == 0o555 and
              open(x, "rb").read() == open(ENTRY_BIN, "rb").read() for x in (OE, R + "/procs/main/.aos/exec")))
    desc = read(base + "/description") if os.path.exists(base + "/description") else ""
    check("entry: .aos/decl/aos/description says what the entry does (foreground, exit 125, exec_template)",
          "foreground" in desc and "125" in desc and "exec_template" in desc, desc[:300])
    check("entry: .aos/entry/template.json is the exec_template",
          os.path.exists(R + "/.aos/entry/template.json") and json.loads(read(R + "/.aos/entry/template.json")) == entry_template())
    pe = R + "/procs/main/.aos/kernel/exec"
    check("entry: procs/main/.aos/kernel/exec is the same file (0555), with a description in procs/main/.aos/decl/aos",
          os.path.isfile(pe) and stat.S_IMODE(os.stat(pe).st_mode) == 0o555 and open(pe, "rb").read() == open(ENTRY_BIN, "rb").read()
          and "inside" in read(R + "/procs/main/.aos/decl/aos/description"))
    errs = []
    for f in (lambda: os.close(os.open(E, os.O_WRONLY)), lambda: os.unlink(E),
              lambda: os.close(os.open(R + "/.aos/entry/x", os.O_WRONLY | os.O_CREAT))):
        try:
            f()
            errs.append("ok")
        except OSError as e:
            errs.append(errno.errorcode.get(e.errno, str(e.errno)))
    check("entry: the entry cannot be written, removed, and no plain file can be made in .aos/entry (%s)" % " ".join(errs),
          "ok" not in errs, errs)

    # ---- 外面：起最上層的
    count0 = d.status().get("aos_ctl_count")
    rc, so, se = run_entry(E, ["/usr/bin/sh", "-c", "echo out; echo err >&2; cat /proc/self/cgroup; "
                               "test -e /toys/toys.py && echo insky; test -e %s && echo seeshost; exit 7" % TMP])
    cg = re.search(r"0::(\S+)", so)
    check("entry: outside, .aos/kernel/exec /usr/bin/sh -c ... runs it as a top-level proc in the template's sky, exit 7 comes back",
          rc == 7 and "out\n" in so and "err\n" in se and "insky" in so and "seeshost" not in so and cg and
          re.search(r"/p-exec-\d+-[0-9a-f]+-\d+/self$", cg.group(1)), (rc, so, se))
    rc, so, se = run_entry(E, ["/usr/bin/cat"], stdin=None, input="hello from stdin\n")
    check("entry: the caller's stdin reaches CMD (cat echoes it)", rc == 0 and so == "hello from stdin\n", (rc, so, se))
    rc, so, se = run_entry(E, ["sh", "-c", "exit 3"])
    check("entry: a bare CMD name is looked up in /usr/local/bin:/usr/bin:/bin (sh -c 'exit 3' -> 3)", rc == 3, (rc, so, se))
    rc, so, se = run_entry(E, ["/usr/bin/sh", "-c", "kill -9 $$"])
    check("entry: CMD killed by signal 9 -> exit 137", rc == 137, (rc, so, se))
    rc, so, se = run_entry(E, ["/nonexistent/prog"])
    check("entry: a start the daemon refuses -> exit 125 with the daemon's reason",
          rc == 125 and "StartFailed exec /nonexistent/prog" in se, (rc, so, se))
    c1 = d.status().get("aos_ctl_count")
    rc, so, se = run_entry(E, ["./relative"])
    rc2, so2, se2 = run_entry(E, [])
    check("entry: a relative CMD path and no CMD -> exit 125 before anything is written to ctl",
          rc == 125 and "absolute" in se and rc2 == 125 and d.status().get("aos_ctl_count") == c1, (rc, se, rc2, se2))
    check("entry: every run forgot its proc (procs/ holds only main again), and wrote ctl (count went up)",
          proc_names(d) == ["main"] and count0 != d.status().get("aos_ctl_count"), (proc_names(d), count0))

    # ---- Ctrl-C 傳過去
    p = subprocess.Popen([E, "/usr/bin/sleep", "100"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    up = wait_for(lambda: [n for n in proc_names(d) if n.startswith("exec-") and d.fact(n, "state") == "alive\n"], 10)
    p.send_signal(signal.SIGINT)
    try:
        rc = p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = None
    p.communicate()
    check("entry: SIGINT to the entry is passed on (ctl kill NAME INT): CMD dies, exit 130, its proc forgotten",
          up and rc == 130 and wait_for(lambda: proc_names(d) == ["main"], 5), (up, rc, proc_names(d)))

    # ---- 在某隻的包裡起
    d.ctl("start " + config(d.dir, "w", ["sleep"]))
    started(d, "w")
    WE = R + "/procs/w/.aos/kernel/exec"
    rc, so, se = run_entry(WE, ["/usr/bin/sh", "-c", "cat /proc/self/cgroup; test -d /out && echo seesout; echo $AOS_NAME; exit 6"])
    cg = re.search(r"0::(\S+)", so)
    check("entry: procs/w/.aos/kernel/exec starts CMD inside w (cgroup under p-w-N, w's sky with /out), exit 6 comes back",
          rc == 6 and "seesout" in so and cg and re.search(r"/p-w-\d+/p-exec-\d+-[0-9a-f]+-\d+/self$", cg.group(1)),
          (rc, so, se))
    check("entry: ... and the proc inside w was forgotten", proc_names(d) == ["main", "w"], proc_names(d))
    rc, so, se = run_entry(OE, ["/usr/bin/sh", "-c", "test -d /out || echo top; exit 8"])
    rc2, so2, se2 = run_entry(R + "/procs/w/.aos/exec", ["/usr/bin/sh", "-c", "test -d /out && echo inw; exit 2"])
    check("entry: the old names still work this version: R/.aos/exec starts a top-level proc (exit 8), "
          "R/procs/w/.aos/exec one inside w (exit 2); both forgotten",
          rc == 8 and "top" in so and rc2 == 2 and "inw" in so2 and proc_names(d) == ["main", "w"],
          (rc, so, se, rc2, so2, se2, proc_names(d)))
    if d.status().get("subuid") != "none":
        d.ctl("start " + config(d.dir, "wu", ["sleep"], uid=5))
        started(d, "wu")
        rc, so, se = run_entry(R + "/procs/wu/.aos/kernel/exec", ["/usr/bin/id", "-u"])
        check("entry: inside a uid-5 proc the child gets uid 5 too", rc == 0 and so.strip() == "5", (rc, so, se))
        rc, so, se = run_entry(R + "/procs/wu/.aos/kernel/exec", ["/usr/bin/sh", "-c", "echo viadev > /dev/stdout; cat /dev/stdin"],
                               stdin=None, input="in5\n")
        check("entry: L-b inside a uid-5 proc /dev/stdout and /dev/stdin work too (the relay pipes are not only the caller's uid's)",
              rc == 0 and so == "viadev\nin5\n", (rc, so, se))
        d.ctl("kill wu KILL")
    else:
        check("entry: (skip) no subuid range for the uid-5 case", True)

    # ---- aos-exec 照原樣叫
    if os.access(AOS_EXEC_BIN, os.X_OK):
        rc, so, se = run_entry(AOS_EXEC_BIN, ["--", E, "/usr/bin/sh", "-c", "echo viaexec; exit 5"])
        rc2, so2, se2 = run_entry(AOS_EXEC_BIN, ["--", WE, "/usr/bin/sh", "-c", "test -d /out && echo inw; exit 4"])
        check("entry: aos-exec -- R/.aos/kernel/exec CMD and aos-exec -- R/procs/w/.aos/kernel/exec CMD both work (exit 5, 4)",
              rc == 5 and "viaexec" in so and rc2 == 4 and "inw" in so2, (rc, so, se, rc2, so2, se2))
    else:
        check("entry: (skip) no aos-exec build at %s" % AOS_EXEC_BIN, True)

    # ---- init 經 /aos
    d.ctl("start " + config(d.dir, "w2", ["sleep"]))
    started(d, "w2")
    a = d.ask("run:/aos/.aos/kernel/exec /usr/bin/python3 /toys/toys.py speak top 4", 30)
    check("entry: init runs /aos/.aos/kernel/exec: a top-level proc, its output and exit 4 come back to init",
          (a or "").startswith("ok rc=4 ") and "OUT top" in a and "ERR top" in a and re.search(r"/p-exec-\d+-[0-9a-f]+-\d+/self", a or ""), a)
    a = d.ask("run:/aos/procs/w2/.aos/kernel/exec /usr/bin/python3 /toys/toys.py speak inner 0", 30)
    check("entry: init runs /aos/procs/w2/.aos/kernel/exec: CMD inside w2, exit 0",
          (a or "").startswith("ok rc=0 ") and "OUT inner" in a and re.search(r"/p-w2-\d+/p-exec-", a or ""), a)

    # ---- 死掉的那隻
    d.ctl("kill w2 KILL")
    wait_for(lambda: d.fact("w2", "state") == "dead\n", 5)
    rc, so, se = run_entry(R + "/procs/w2/.aos/kernel/exec", ["/usr/bin/true"])
    check("entry: procs/<dead>/.aos/kernel/exec -> exit 125, ProcDead", rc == 125 and "ProcDead" in se, (rc, se))

    # ---- 交 fd 的那條路
    c1 = d.status().get("aos_ctl_count")
    dfd = os.open(TMP, os.O_RDONLY | os.O_DIRECTORY)
    try:
        rc, so, se = run_entry(E, ["/usr/bin/true"], stdin=dfd)
    finally:
        os.close(dfd)
    check("entry: a directory as stdin is refused (exit 125, nothing written to ctl)",
          rc == 125 and "directory" in se and d.status().get("aos_ctl_count") == c1, (rc, se))
    cfd = os.open(R + "/status", os.O_RDONLY)
    try:
        r = subprocess.run([E, "/usr/bin/true"], stdin=subprocess.DEVNULL, stdout=cfd, stderr=subprocess.PIPE, text=True, timeout=30)
        rc, se = r.returncode, r.stderr
        try:
            a, b = __import__("socket").socketpair()
            tok, conn = stdio_token(d, [a.fileno(), cfd, b.fileno()])
            conn.close()
            a.close()
            b.close()
        except OSError as e:
            tok = repr(e)
    finally:
        os.close(cfd)
    # 審查 M1 之後：入口不把檔交出去（轉），所以經入口是 0；自己講 socket 交過來的，daemon 照舊拒
    check("entry: a file of the daemon's own directory as stdout: the entry relays it (exit 0); handed over directly, the daemon refuses it",
          rc == 0 and tok.startswith("error ") and "daemon's directory" in tok, (rc, se, tok))
    import socket as so_
    ra, rb = so_.socketpair()
    conn = None
    try:
        tok, conn = stdio_token(d, [rb.fileno(), rb.fileno(), rb.fileno()])
    except OSError as e:
        tok = repr(e)
    m = re.fullmatch(r"ok ([0-9a-f]{32})\n", tok)
    line = 'start -json {"name":"s1","argv":["/usr/bin/sh","-c","echo tokout"],"stdio":"%s"' % (m.group(1) if m else "x")
    line += ',' + json.dumps(entry_template(), separators=(",", ":"))[1:]
    r1 = d.ctl(line)
    got = b""
    rb.close()
    if r1[0] == 0:
        ra.settimeout(5)
        try:
            got = ra.recv(100)
        except OSError as e:
            got = repr(e)
    ra.close()
    if conn:   # 連線開著到 proc 結束（審查 L5 之後：連線一斷 daemon 就殺那隻）
        conn.close()
    check("entry: .aos/entry/stdio takes 3 fds and gives a token; start -json with \"stdio\": token gives them to the proc",
          m and r1 == (0, "done", "-") and got == b"tokout\n", (tok, r1, got))
    wait_for(lambda: d.fact("s1", "state") == "dead\n", 5)
    d.ctl("forget s1")
    r2 = d.ctl(line)
    check("entry: a token works once (the second start with it: EIO StdioUnknown)",
          r2[0] == errno.EIO and (r2[2] or "").startswith("StdioUnknown"), r2)
    r3 = d.ctl('start -json {"name":"s2","argv":["/usr/bin/true"],"stdio":"%s"}' % ("0" * 32))
    r4 = d.ctl('start -json {"name":"s3","argv":["/usr/bin/true"],"stdio":"%s","stdout":"/tmp/x"}' % ("0" * 32))
    r5 = d.ctl('start -json {"name":"s4","argv":["/usr/bin/true"],"stdio":5}')
    check("entry: unknown token -> StdioUnknown; stdio with stdout -> ConfigBad; stdio not a string -> ConfigBad",
          (r3[2] or "").startswith("StdioUnknown") and (r4[2] or "").startswith("ConfigBad") and "stdio" in (r4[2] or "")
          and (r5[2] or "").startswith("ConfigBad") and "stdio" in (r5[2] or ""), (r3, r4, r5))
    toks, conns = [], []
    sa, sb = so_.socketpair()
    for i in range(65):
        try:
            t, c = stdio_token(d, [sa.fileno(), sa.fileno(), sa.fileno()])
            toks.append(t)
            conns.append(c)
        except OSError as e:
            toks.append(repr(e))
    check("entry: at most 64 fd sets wait for their start; the 65th is refused",
          all(t.startswith("ok ") for t in toks[:64]) and toks[64].startswith("error ") and "64" in toks[64], toks[60:])
    for c in conns:
        c.close()
    sa.close()
    sb.close()
    # 連線一斷那組就丟：交了 fd 再關掉連線，用那個 token 起是 StdioUnknown；另一頭被 daemon 放掉，這頭拿到 EOF
    ra, rb = so_.socketpair()
    tok, c = stdio_token(d, [rb.fileno(), rb.fileno(), rb.fileno()])
    rb.close()
    c.close()
    t = tok.split()[1] if tok.startswith("ok ") else "x"
    r = ra.fileno()
    eof = wait_for(lambda: select.select([r], [], [], 0)[0] and os.read(r, 10) == b"" and "eof", 5)
    ra.close()
    r6 = wait_for(lambda: d.ctl('start -json {"name":"s5","argv":["/usr/bin/true"],"stdio":"%s"}' % t)[2].startswith("StdioUnknown") and "x", 5)
    check("entry: closing the connection drops the fds at once (the pipe's reader sees EOF; the token is unknown after)",
          tok.startswith("ok ") and eof == "eof" and r6, (tok, eof, r6))

    entry_review1(d, E)
    entry_review2(d, E)
    entry_review3(d, E)

    # ---- 權限沒變：普通 proc 碰到入口也起不了東西
    c1, before = d.status().get("aos_ctl_count"), proc_names(d)
    pcfg = config(d.dir, "p", ["entryprobe", "/out", "p"], ns=base_ns(d.dir) + [bind(ENTRY_BIN, "/entry/.aos/kernel/exec")])
    d.ctl("start " + pcfg)
    res = wait_for(lambda: read(os.path.join(d.dir, "p.txt")), 30) or ""
    lines = dict(l.split(" ", 1) for l in res.splitlines() if " " in l)
    check("entry: an ordinary proc cannot run /proc/1/cwd/.aos/kernel/exec (EACCES)", lines.get("procexec") == "err EACCES", res)
    check("entry: ... cannot connect to /proc/1/cwd/.aos/entry/stdio (EACCES)", lines.get("sock") == "err EACCES", res)
    check("entry: ... a copy of the entry bound into its sky refuses (exit 125: no daemon directory next to it)",
          (lines.get("bound") or "").startswith("rc=125 "), res)
    check("entry: ... a copy in a fake daemon directory it made itself only talks to that fake one (exit 125, nothing reaches the daemon)",
          (lines.get("fake") or "").startswith("rc=125 "), res)
    check("entry: ... and the daemon saw nothing from it: aos_ctl_count and procs/ unchanged (but p)",
          d.status().get("aos_ctl_count") == str(int(c1) + 1) and proc_names(d) == sorted(before + ["p"]),
          (c1, d.status().get("aos_ctl_count"), before, proc_names(d)))
    d.stop()

    # ---- L-d：沒有 cgroup 時，CMD 留下的孩子一直寫，入口在 CMD 結束後最多再等 2 秒（總共），然後切掉、說一聲
    d = entry_daemon("entry-nocg", extra={"cgroup": "off"})
    if check("entry: daemon up with cgroup off", d.pid and init_up(d), d.err()):
        t0 = time.monotonic()
        p = subprocess.Popen([d.root + "/.aos/kernel/exec", "/usr/bin/sh", "-c",
                              "setsid sh -c 'while :; do echo tick; sleep 0.5; done' & echo started"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out, err = p.communicate(timeout=12)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
            rc = None
        took = time.monotonic() - t0
        check("entry: L-d cgroup off, a setsid child keeps writing after CMD exited: the entry exits within about 2 s with CMD's code "
              "and a note that it cut stdout off", rc == 0 and took < 6 and out.startswith(b"started\n") and b"cut off" in err
              and b"stdout" in err, (rc, round(took, 2), out[:100], err[-300:]))
    d.stop()

    # ---- 沒有範本
    d = entry_daemon("entry-none", template=None)
    if not check("entry: daemon up without exec_template", d.pid and init_up(d), d.err()):
        return
    c1 = d.status().get("aos_ctl_count")
    rc, so, se = run_entry(d.root + "/.aos/kernel/exec", ["/usr/bin/true"])
    check("entry: no exec_template and no AOS_EXEC_CONFIG -> the root entry refuses (exit 125, says exec_template), ctl untouched",
          rc == 125 and "exec_template" in se and "AOS_EXEC_CONFIG" in se and d.status().get("aos_ctl_count") == c1 and
          not os.path.exists(d.root + "/.aos/entry/template.json"), (rc, se))
    tf = write_json(os.path.join(d.dir, "tpl.json"), json.dumps(entry_template(), indent=2))
    rc, so, se = run_entry(d.root + "/.aos/kernel/exec", ["/usr/bin/sh", "-c", "test -e /toys/toys.py && echo tplfile"],
                           env=dict(os.environ, AOS_EXEC_CONFIG=tf))
    check("entry: ... with AOS_EXEC_CONFIG naming a template file (pretty-printed JSON) it runs", rc == 0 and "tplfile" in so, (rc, so, se))
    d.ctl("start " + config(d.dir, "w", ["sleep"]))
    started(d, "w")
    rc, so, se = run_entry(d.root + "/procs/w/.aos/kernel/exec", ["/usr/bin/sh", "-c", "exit 9"])
    check("entry: ... procs/w/.aos/kernel/exec needs no template (exit 9)", rc == 9, (rc, so, se))
    d.stop()

    # ---- exec_template 寫錯：起不來
    for label, tpl in (("has name", dict(entry_template(), name="x")), ("has argv", dict(entry_template(), argv=["/x"])),
                       ("has stdout", dict(entry_template(), stdout="/tmp/o")), ("has stdio", dict(entry_template(), stdio="t")),
                       ("is a number", 5), ("has an unknown key", dict(entry_template(), bogus=1))):
        dd = os.path.join(TMP, "entry-bad")
        os.makedirs(dd, exist_ok=True)
        config(dd, "main", ["init", "/out"])
        write_json(os.path.join(dd, "daemon.json"), {"init": "main.json", "exec_template": tpl})
        r = subprocess.run([BIN, os.path.join(dd, "daemon.json")], capture_output=True, text=True, timeout=20)
        check("entry: exec_template %s -> the daemon does not start (exit 2, says exec_template)" % label,
              r.returncode == 2 and "exec_template" in r.stderr, (r.returncode, r.stderr[-300:]))
    # 路徑寫法（相對 daemon.json 的夾）
    dd = os.path.join(TMP, "entry-path")
    os.makedirs(dd, exist_ok=True)
    write_json(os.path.join(dd, "tpl.json"), entry_template())
    d = entry_daemon("entry-path", template="tpl.json")
    if check("entry: exec_template as a path (relative to the daemon config's folder)", d.pid and init_up(d), d.err()):
        rc, so, se = run_entry(d.root + "/.aos/kernel/exec", ["/usr/bin/sh", "-c", "exit 11"])
        check("entry: ... is served and used (exit 11)", rc == 11 and
              json.loads(read(d.root + "/.aos/entry/template.json")) == entry_template(), (rc, se))
    d.stop()

GROUPS = {"basic": t_basic, "procs": t_procs, "ns": t_ns, "nsconf": t_nsconf, "landlock": t_landlock, "cgroup": t_cgroup,
          "mount": t_mount, "modes": t_modes, "restart": t_restart, "teardown": t_teardown, "access": t_access,
          "dirs": t_dirs, "stdio": t_stdio, "outeof": t_outeof, "dconf": t_dconf, "grace": t_grace, "pdeath": t_pdeath, "forgetk": t_forgetk,
          "rename": t_rename, "noinit": t_noinit, "rlstay": t_rlstay, "dpath": t_dpath, "ilandlock": t_ilandlock,
          "exitcode": t_exitcode, "net": t_net, "seccomp": t_seccomp, "nest": t_nest, "cgpath": t_cgpath,
          "sigsrc": t_sigsrc, "ipath": t_ipath, "stuck": t_stuck, "nsby": t_nsby, "overlay": t_overlay, "ovlayers": t_ovlayers,
          "merge": t_merge,
          "rinit": t_rinit, "iface": t_iface, "oldlinux": t_oldlinux, "beneath": t_beneath, "real": t_real,
          "irestart": t_irestart, "slave": t_slave, "notmp": t_notmp, "killgrp": t_killgrp, "tsize": t_tsize, "jdepth": t_jdepth,
          "ipc": t_ipc, "escape": t_escape, "inpack": t_inpack, "inpacksec": t_inpacksec, "netproc": t_netproc,
          "livens": t_livens, "netrev": t_netrev, "livemount": t_livemount, "refer": t_refer, "refer2": t_refer2, "cover": t_cover, "nestsrc": t_nestsrc, "submnt": t_submnt,
          "landed": t_landed, "jstart": t_jstart, "events": t_events, "umountin": t_umountin, "entry": t_entry}


def stop_left_running(group):
    """一組半途拋了例外時，它起的 daemon 沒走到 stop()：在這裡收掉，不然下一組「什麼都沒留下」的檢查會算到它（11-27 seccomp 拋例外時
    nest 最後那條就是看到 seccomp 組留下的起動那一層與 daemon 兩支）。先 SIGTERM、10 秒不走再 SIGKILL。"""
    left = [p for p, _ in STARTED if p.poll() is None]
    for p in left:
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(5)
    if left:
        print("NOTE %s raised: stopped %d daemon(s) it left running (pids %s)" % (group, len(left), [p.pid for p in left]), flush=True)


def main():
    if not os.path.exists(BIN):
        sys.exit("missing %s: run make first" % BIN)
    names = sys.argv[1:] or list(GROUPS)
    try:
        for n in names:
            try:
                GROUPS[n]()
            except Exception as e:
                check("%s: raised %r" % (n, e), False)
                stop_left_running(n)
    finally:
        t_leftovers()
        shutil.rmtree(TMP, ignore_errors=True)
    fails = sum(1 for _, ok in RESULTS if not ok)
    print("SUMMARY %d passed, %d failed" % (len(RESULTS) - fails, fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
