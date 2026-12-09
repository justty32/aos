# killmodes.py: the switchable features of aos-kernel that decide what happens to the procs under a kernel when it dies.
"""Features (AOS_KILL_MODE=a,b,...):
  none       as kernel-first-1204: kill sends SIGKILL to that one process, nothing else
  term       on SIGTERM: SIGTERM every proc I started, wait up to 1 s, SIGKILL the rest, drop cells, exit
  pdeathsig  every proc I start gets PR_SET_PDEATHSIG=SIGKILL (dies when I die)
  pgroup     every proc I start gets its own process group; kill = killpg; when it ends, killpg the leftovers
  pidns      every proc I start is pid 1 of a new user+PID namespace (dies -> its whole namespace dies)
  cgroup     every proc I start gets its own child cgroup; kill = cgroup.kill; when it ends, cgroup.kill the leftovers
  clone3     with cgroup: the child is born in its cgroup (clone3 CLONE_INTO_CGROUP) instead of moving there
  subreaper  PR_SET_CHILD_SUBREAPER on me; when a kernel I started dies, its cells move onto my roster
  dropfirst  drop a cell as soon as the exit is seen, reap afterwards (problem 1)
  ctlsock    procs_ctl is a small program (aos-kctl) talking to .ctl.sock instead of a fifo (problem 3)
"""
import ctypes, os, select, signal, socket, time
import kpids

libc = ctypes.CDLL(None, use_errno=True)
PR_SET_PDEATHSIG, PR_SET_NAME, PR_SET_CHILD_SUBREAPER = 1, 15, 36
CLONE_NEWUSER, CLONE_NEWPID = 0x10000000, 0x20000000
FEATURES = {"term", "pdeathsig", "pgroup", "pidns", "cgroup", "clone3", "subreaper", "dropfirst", "ctlsock"}


def prctl(op, arg):
    if libc.prctl(op, ctypes.c_ulong(arg), 0, 0, 0) != 0:
        e = ctypes.get_errno()
        raise OSError(e, os.strerror(e))


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


def own_cgroup():
    with open("/proc/self/cgroup") as f:
        for line in f:
            if line.startswith("0::"):
                return "/sys/fs/cgroup" + line[3:].strip()
    return None


class Modes:
    def __init__(self, spec, k):
        self.on = {x for x in spec.split(",") if x and x != "none"}
        bad = self.on - FEATURES
        if bad:
            raise SystemExit(f"aos-kernel: unknown AOS_KILL_MODE feature(s): {sorted(bad)}")
        self.k = k                          # the kernel module: roster, say, PROCS, track, drop, ...
        self.cg = None
        self.parent = os.getpid()

    # ---- start ----
    def start(self):
        k = self.k
        if "subreaper" in self.on:
            prctl(PR_SET_CHILD_SUBREAPER, 1)
            signal.signal(signal.SIGCHLD, self.reap_strays)
        if "term" in self.on:
            signal.signal(signal.SIGTERM, self.on_term)
        if "cgroup" in self.on:
            cg = own_cgroup()
            probe = f"{cg}/aos-probe-{os.getpid()}"
            try:
                os.mkdir(probe)
                os.rmdir(probe)
                if not os.access(f"{cg}/cgroup.procs", os.W_OK):
                    raise PermissionError(13, "cgroup.procs not writable")
            except OSError as e:
                k.say(f"cgroup: no writable cgroup subtree here ({cg}: {e}); not starting")
                raise SystemExit(125)
            self.cg = cg
        if "ctlsock" in self.on:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
            if os.path.lexists(".ctl.sock"):
                os.unlink(".ctl.sock")
            s.bind(".ctl.sock")             # cwd is the kernel dir already (setup chdir'ed)
            s.listen(16)
            self.ctl_sock = s
            k.extra[s.fileno()] = self.on_ctl_conn

    def on_ctl_conn(self):
        conn, _ = self.ctl_sock.accept()
        conn.settimeout(2)
        try:
            line = conn.recv(65536).decode(errors="replace").strip()
            conn.send(f"{self.k.handle_ctl(line)}\n".encode())
        except OSError:
            pass
        conn.close()

    # ---- start a proc ----
    def prepare(self, name):
        ctx = {}
        if self.cg:
            ctx["cg"] = f"{self.cg}/aos-{os.getpid()}-{name}"
            os.mkdir(ctx["cg"])
        return ctx

    def in_child(self, ctx, parent):
        """runs in the final child before exec."""
        if "pgroup" in self.on:
            os.setpgid(0, 0)
        if "pdeathsig" in self.on or "pidns" in self.on:
            prctl(PR_SET_PDEATHSIG, signal.SIGKILL)
            if os.getppid() != parent:      # parent died before prctl: the signal will never come
                os._exit(125)
        if "cg" in ctx:
            write(f"{ctx['cg']}/cgroup.procs", "0")

    def fork(self, ctx, child):
        """return (pid to wait on, pid of the proc itself) in our numbering."""
        me = os.getpid()
        if "pidns" not in self.on:
            born_in = "cg" in ctx and "clone3" in self.on
            pid = kpids.fork_into_cgroup(ctx["cg"]) if born_in else os.fork()
            if pid == 0:
                if born_in:
                    ctx = {}                            # already inside: nothing to migrate
                try:
                    self.in_child(ctx, me)
                    child()
                finally:
                    os._exit(125)
            return pid, pid
        r, w = os.pipe()
        c = os.fork()
        if c == 0:
            try:
                os.close(r)
                if "pdeathsig" in self.on:
                    prctl(PR_SET_PDEATHSIG, signal.SIGKILL)
                uid, gid = os.getuid(), os.getgid()
                os.unshare(CLONE_NEWUSER | CLONE_NEWPID)
                write("/proc/self/setgroups", "deny")
                write("/proc/self/uid_map", f"{uid} {uid} 1")
                write("/proc/self/gid_map", f"{gid} {gid} 1")
                d = os.fork()                       # d is pid 1 of the new namespace
                if d == 0:
                    os.close(w)
                    self.in_child(ctx, 0)           # its parent (the relay) is outside: getppid() == 0
                    child()
                libc.prctl(PR_SET_NAME, ctypes.c_char_p(b"aos-nsrelay"), 0, 0, 0)
                os.write(w, f"{d}\n".encode())
                os.closerange(3, 1 << 16)           # hold nothing of the kernel's (fifo, sockets, the caller's fds)
                _, st = os.waitpid(d, 0)
                if os.WIFSIGNALED(st):
                    signal.signal(os.WTERMSIG(st), signal.SIG_DFL)
                    os.kill(os.getpid(), os.WTERMSIG(st))
                os._exit(os.waitstatus_to_exitcode(st) if os.WIFEXITED(st) else 125)
            finally:
                os._exit(125)
        os.close(w)
        data = os.read(r, 32)
        os.close(r)
        if not data:
            os.waitpid(c, 0)
            raise OSError(0, "pidns relay failed (unshare not allowed?)")
        return c, int(data)

    # ---- kill and clean up ----
    def kill_how(self, r):
        return "cgroup.kill" if "cg" in r["ctx"] else "killpg" if "pgroup" in self.on and r["own"] else "pidfd"

    def kill(self, r, sig=signal.SIGKILL):
        how = self.kill_how(r)
        try:
            if how == "cgroup.kill" and sig == signal.SIGKILL:
                write(f"{r['ctx']['cg']}/cgroup.kill", "1")
            elif how == "killpg":
                os.killpg(r["pid"], sig)
            else:
                signal.pidfd_send_signal(r["kfd"], sig)
        except (ProcessLookupError, FileNotFoundError):
            pass

    def before_drop(self, name, r, cell):
        if "subreaper" in self.on and r["own"] and os.path.isdir(f"{cell}/procs"):
            self.adopt(name, cell)

    def after_gone(self, r):
        if "pgroup" in self.on and r["own"]:
            try:
                os.killpg(r["pid"], signal.SIGKILL)     # leftovers of its group
            except ProcessLookupError:
                pass
        cg = r["ctx"].get("cg")
        if cg and os.path.isdir(cg):
            try:
                write(f"{cg}/cgroup.kill", "1")
            except OSError:
                pass
            t0 = time.monotonic()
            while time.monotonic() - t0 < 2:
                with open(f"{cg}/cgroup.events") as f:
                    if "populated 0" in f.read():
                        break
                time.sleep(0.002)
            for d, _, _ in sorted(os.walk(cg), key=lambda x: -len(x[0])):   # nested kernels' cgroups first
                try:
                    os.rmdir(d)
                except OSError as e:
                    self.k.say(f"cgroup: cannot remove {d} ({e.strerror})")

    def adopt(self, kname, cell):
        """a kernel I started died: its children are mine now (subreaper); move its cells onto my roster."""
        k = self.k
        for sub in sorted(os.listdir(f"{cell}/procs")):
            path = f"{cell}/procs/{sub}"
            top = k.live_pid(f"{path}/.aos/proc")
            pid = k.local_pid(top) if top else None
            if pid is None:
                continue
            new = k.pick_name(sub)
            mine = False
            try:
                with open(f"/proc/{top}/stat") as f:
                    mine = int(f.read().rsplit(")", 1)[1].split()[1]) == os.getpid()
            except OSError:
                pass
            if os.path.islink(path):
                os.symlink(os.readlink(path), f"{k.PROCS}/{new}")
            else:
                os.rename(path, f"{k.PROCS}/{new}")
            k.track(new, pid, mine)
            k.say(f"subreaper: adopted {kname}/{sub} as {new} (pid {top}, {'my child now' if mine else 'not my child'})")

    def reap_strays(self, signum, frame):
        """a subreaper also inherits orphans that are on no roster (e.g. a dead proc's background kids):
        reap those zombies, or they pile up under me."""
        me, mine = str(os.getpid()), {r["pid"] for r in self.k.roster.values() if r["own"]}
        for d in os.listdir("/proc"):
            if not d.isdigit() or int(d) in mine:
                continue
            try:
                with open(f"/proc/{d}/stat") as f:
                    st = f.read().rsplit(")", 1)[1].split()
                if st[0] == "Z" and st[1] == me:
                    os.waitpid(int(d), os.WNOHANG)
            except (OSError, IndexError):
                pass

    def on_term(self, signum, frame):
        k = self.k
        own = [(n, r) for n, r in k.roster.items() if r["own"]]
        for _, r in own:
            self.kill(r, signal.SIGTERM)
        p = select.poll()
        for _, r in own:
            p.register(r["pidfd"], select.POLLIN)
        t0, left = time.monotonic(), {r["pidfd"] for _, r in own}
        while left and time.monotonic() - t0 < 1.0:
            for fd, _ in p.poll(50):
                left.discard(fd)
        for n, r in own:
            if r["pidfd"] in left:
                self.kill(r)
            k.reap(r)
            k.drop(f"{k.PROCS}/{n}")
            self.after_gone(r)
        k.say(f"term: stopped {len(own)} proc(s) I started ({len(left)} needed SIGKILL); exiting")
        os._exit(143)
