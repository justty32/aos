#!/usr/bin/python3
"""sinit.py: a small init for aos-daemon. It starts the agents named in its config as ordinary procs (Landlock, no ctl),
opens one request socket per agent, and does only this for them: start a proc inside that agent's pack (ctl start -in
-json), kill, list, wait for and forget what that agent started. Everything an agent sends is untrusted.

  sinit.py CONFIG.json        (paths in its own sky; see the scenario README, "small init" mode, for the format)

Identity: the socket an agent can reach is bound only into its own sky (one folder per agent), and every connection's
peer must be that agent's own process: SO_PEERCRED / SO_PEERPIDFD -> /proc/<pid>/cgroup must be exactly the agent's
cgroup (.../p-<agent>-N/self), not a proc started inside its pack. The pack a proc starts in is the agent's (start -in
<agent>), never read from the request; the request may only name one of the packs the config allows for that agent.

Proc ends: one thread reads the daemon's events file (/aos/events, opened once, before any agent starts) and hands each
"exit <agent>.<name> ..." line to that agent's own table only; an agent's "wait" request sleeps on its own agent's
condition, never on the reader. The reader never sends to an agent and never takes a lock an agent request holds
for long: the only locks it takes are the agent's table lock and log_lock, and nobody reads /aos or writes ctl while
holding either (review of 09070522c, L-2: start used to count the live procs, up to ~30 reads of /aos, under the
table lock). "lost A..B" (the reader fell behind the daemon's ring): every agent's live procs are read once from
/aos/procs/<name>/state.
"""

import errno
import json
import os
import re
import socket
import sys
import threading
import time

AOS = os.environ.get("AOS_ROOT", "/aos")
T0 = time.monotonic()

# limits (all can be changed in the config's "limits")
LIM = {
    "line_bytes": 8192,         # one request line, newline included
    "line_s": 2.0,              # a started line must be complete within this
    "idle_s": 10.0,             # no request on a connection for this long: closed
    "conns": 4,                 # connections at once, per agent
    "procs": 16,                # live procs started for one agent
    "names": 64,                # names kept for one agent (live + dead not forgotten)
    "rate": 200.0,              # requests per second per agent (token bucket) ...
    "burst": 100,               # ... and its size
    "send_s": 2.0,              # a reply that cannot be sent within this: connection closed
    "requests_per_conn": 100000,
    "conn_s": 60.0,             # a connection lives at most this long (identity is checked once, at accept)
    "failed_starts": 20,        # starts the daemon refused, per agent, in the last failed_window_s; more: refused here
    "failed_window_s": 60.0,
    "wait_s": 30.0,             # the longest one wait request may wait (and never past the connection's age, conn_s)
}
CAP = {"errors": 100, "handler_errors": 100, "procs": 500, "rejected": 200,   # the init's own log stays bounded
       "peers_refused": 10}   # refused peers, per agent: the first 10 and the last 10 kept, all counted
SIGNALS = {"TERM", "KILL", "INT", "HUP", "USR1", "USR2", "STOP", "CONT", "QUIT"}
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")  # what an agent may call its proc (no dots, no spaces,
                                                          # not starting with -); the daemon name is <agent>.<name>
PACK_RE = re.compile(r"[a-z][a-z0-9-]{0,31}")         # a pack name: one plain folder name under /packs
AGENT_RE = re.compile(r"[a-z][a-z0-9-]{0,31}")
PACK_KEYS = {"env", "ns", "root_size", "uid", "locks", "net"}  # what a trusted pack.json may hand to the daemon
KEYS = {"start": ({"op", "pack", "name", "argv"}, {"cwd"}),
        "kill": ({"op", "name"}, {"signal"}),
        "list": ({"op"}, {"name"}),
        "wait": ({"op", "name"}, {"timeout"}),
        "forget": ({"op", "name"}, set())}

log_lock = threading.Lock()
LOG = {"events": [], "procs": {}, "rejected": {}, "errors": [], "handler_errors": [], "conns": {}, "peers_refused": {},
       "ctl_turns": {}, "reader": {"lines": 0, "exits": 0, "routed": {}, "not_ours": 0, "stale": 0, "lost": [],
                                   "max_lag_ms": 0.0, "lag_ms": [], "end": None},
       "waits": {}}
# fixed reasons for the refusal counts (the keys never hold request text); anything else counts as "other"
REASONS = {"duplicate key", "not JSON", "not UTF-8", "a request is one JSON object", "op must be one of", "keys not taken",
           "missing", "name", "pack", "argv", "argv[0]", "cwd", "signal", "too many procs", "too many names kept",
           "too many failed starts", "you are not running", "busy", "line too long", "line timeout", "idle", "rate",
           "reply not taken", "daemon refused", "connection too old", "init error", "timeout", "start too big"}
CTL_MAX = 131072   # one ctl write at most (aos-daemon README "start -json"), the newline included


def log_err(kind, msg):
    """kind "errors": the init's own failures (they make its exit code 1); "handler_errors": something unexpected while
    handling one agent request (kept, but an agent's request never changes the init's exit code)"""
    with log_lock:
        if len(LOG[kind]) < CAP[kind]:
            LOG[kind].append(msg[:500])
        else:
            LOG[kind + "_dropped"] = LOG.get(kind + "_dropped", 0) + 1


class FairCtl:
    """ctl is one file and one daemon: one write at a time. Each caller (agent, or the init itself) has at most one
    write in flight (its own lock) and waits in a FIFO ticket queue with everyone else, so between two writes of one
    agent every other waiting agent gets its turn; a slow agent delays the others by at most one write of its own."""

    def __init__(self):
        self.cv = threading.Condition()
        self.next = 0
        self.serving = 0
        self.skipped = set()   # tickets whose holder left before its turn (an exception while waiting)
        self.own = {}

    def mine(self, who):
        with self.cv:
            return self.own.setdefault(who, threading.Lock())

    def _advance(self):
        """(cv held) the current turn is over: the next ticket's, skipping those whose holders left"""
        self.serving += 1
        while self.serving in self.skipped:
            self.skipped.discard(self.serving)
            self.serving += 1
        self.cv.notify_all()

    def run(self, who, fn):
        with self.mine(who):
            with self.cv:
                t = self.next
                self.next += 1
                first = self.serving      # writes of others that go before this one: t - first
                # second review L-2: anything raised while waiting (a KeyboardInterrupt, a MemoryError) must not
                # leave the ticket taken and every later caller waiting for it forever
                try:
                    while self.serving != t:
                        self.cv.wait()
                except BaseException:
                    if self.serving == t:
                        self._advance()
                    else:
                        self.skipped.add(t)
                    raise
            try:
                return fn()
            finally:
                with self.cv:
                    self._advance()
                with log_lock:   # for the run's checks: how many writes of others went first, at most
                    r = LOG["ctl_turns"].setdefault(who, {"n": 0, "max_others_first": 0})
                    r["n"] += 1
                    r["max_others_first"] = max(r["max_others_first"], t - first)


CTL = FairCtl()
CONN = threading.local()   # per connection thread: t_end (its age limit; a wait never runs past it)


def mono():
    return time.monotonic()


def say(msg):
    print("init  %7.3f %s" % (mono() - T0, msg), flush=True)


def note(kind, **kw):
    with log_lock:
        if len(LOG["events"]) < 2000:
            LOG["events"].append(dict(kw, kind=kind, t=round(mono() - T0, 4)))


def text(path, limit=65536):
    try:
        with open(path) as f:
            return f.read(limit)
    except OSError as e:
        return "error: " + e.strerror


# ------------------------------------------------------------------ the daemon (only this file touches ctl)

class CtlError(Exception):
    pass


def ctl(line, who="init"):
    """one ctl write; who = the agent it is for (fair turns, see FairCtl). The daemon's error text can hold host paths:
    it goes to the init's log only (CtlError), the agent gets a fixed sentence."""
    def write():
        t = mono()
        try:
            fd = os.open(os.path.join(AOS, "ctl"), os.O_WRONLY)
            try:
                os.write(fd, (line + "\n").encode())
            finally:
                os.close(fd)
        except OSError as e:
            st = text(os.path.join(AOS, "status"))
            # review of 09070522c, note: split("\n"), not splitlines() (that also splits on U+2028, U+0085, ...)
            err = next((l for l in st.split("\n") if l.startswith("aos_ctl_error:")), "")
            raise CtlError("%s: %s" % (e.strerror, err[len("aos_ctl_error:"):].strip()[:400]))
        return (mono() - t) * 1000
    return CTL.run(who, write)


def start_json(cfg, parent=None, who="init"):
    """ctl start [-in PARENT] -json {...}: the whole config in the one write, no file (aos-daemon README "start -json").
    json.dumps writes one line: control characters inside strings come out as \\n, \\u0001 ..., which the daemon
    takes; ensure_ascii=False keeps non-ASCII text at its UTF-8 size (\\uXXXX would make it up to 3x longer).
    Bind sources in the config are still paths outside the daemon (pack build wrote them)."""
    line = "start %s-json %s" % ("-in %s " % parent if parent else "",
                                 json.dumps(cfg, ensure_ascii=False, separators=(",", ":")))
    if len(line.encode("utf-8")) + 1 > CTL_MAX:   # the daemon would refuse it whole (WriteTooBig); say it here
        raise Bad("start too big: the config is %d bytes, one ctl write takes at most %d" % (
            len(line.encode("utf-8")) + 1, CTL_MAX), why="start too big")
    return ctl(line, who=who)


def pfile(name, f):
    return text(os.path.join(AOS, "procs", name, f)).strip()


def cg_files(d):
    return {f: text(os.path.join(d, f)).strip() for f in ("cpu.max", "memory.max", "pids.max")}


def record(name, **extra):
    """what the daemon says about a proc right after it started (for the run's checks; the agent does not get this)"""
    cg = os.path.realpath(os.path.join(AOS, "procs", name, "cgroup"))
    r = {"cgroup_dir": cg, "cgroup_files": cg_files(cg), "parent_dir": os.path.dirname(cg),
         "parent": pfile(name, "parent"), "locks": pfile(name, "locks"), "pid": pfile(name, "pid")}
    r.update(extra)
    with log_lock:
        if name in LOG["procs"] or len(LOG["procs"]) < CAP["procs"]:
            LOG["procs"][name] = r
        else:
            LOG["procs_dropped"] = LOG.get("procs_dropped", 0) + 1
    return r


# ------------------------------------------------------------------ peers

def my_cgroup_root():
    """the daemon's cgroup folder, as /proc/<pid>/cgroup writes it (init sits in <root>/p-<init>-N/self)"""
    line = text("/proc/self/cgroup").strip()
    m = re.fullmatch(r"0::(/.*)/p-[^/]+/self", line)
    if not m:
        raise RuntimeError("cannot read my own cgroup (%r); this init needs the daemon's cgroup on" % line)
    return m.group(1)


def peer_cgroup(conn):
    """(pid, cgroup line) of the process at the other end, checked through a pidfd so a reused pid is not believed"""
    pid, uid, gid = __import__("struct").unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    pfd = None
    try:
        pfd = conn.getsockopt(socket.SOL_SOCKET, 77, 4)  # SO_PEERPIDFD (Linux 6.5)
        pfd = int.from_bytes(pfd, sys.byteorder, signed=True)
    except OSError as e:
        if e.errno != errno.ENOPROTOOPT:   # only an old kernel (no SO_PEERPIDFD) falls back to the pid alone;
            return pid, None               # ESRCH (the peer is gone) or anything else: not believed
        pfd = None
    try:
        def pidfd_pid():
            if pfd is None:
                return pid
            m = re.search(r"^Pid:\s*(-?\d+)", text("/proc/self/fdinfo/%d" % pfd), re.M)
            return int(m.group(1)) if m else -1
        if pidfd_pid() != pid:
            return pid, None
        cg = text("/proc/%d/cgroup" % pid, 4096).strip()
        if pidfd_pid() != pid:   # it went away while we read: the pid may be someone else's now
            return pid, None
        return pid, cg
    finally:
        if pfd is not None:
            os.close(pfd)


# ------------------------------------------------------------------ one agent

class Bad(Exception):
    """a request we refuse; the text goes back to the agent. why: a fixed reason for the counts (see REASONS)"""

    def __init__(self, msg, why=None):
        super().__init__(msg)
        self.why = why


def reason(e):
    if e.why:
        return e.why
    head = str(e).split(":")[0]
    if head in REASONS:
        return head
    first = head.split(" ")[0]
    return first if first in ("name", "pack", "argv", "cwd", "signal") else "other"


NO_EXEC_ENTRY = {"type": "bind", "src": "/.aos/pack/no-exec", "dst": "/.aos/kernel/exec"}  # the parent's no-exec (pack tool)


def exec_cover(ns, parent_exec, pack="?"):
    """T4 review L3 (11-30): a child pack started inside an agent's pack must not be offered the agent's entry (the
    narrowing rule): the child's copy of the agent's /.aos/kernel/exec is covered by the agent's /.aos/pack/no-exec, the same
    way pack run --in does it. A child pack.json built before its parent got --exec has no cover: added here; a cover
    where the parent has no entry is left out (nothing to cover); a child that binds anything else at /.aos/kernel/exec is
    refused. Returns the ns to start with."""
    if not isinstance(ns, list):
        raise Bad("pack %s: ns must be a list" % pack, why="pack")
    out = [e for e in ns if e != NO_EXEC_ENTRY]
    for e in out:
        dst = e.get("dst") if isinstance(e, dict) else None
        if isinstance(dst, str) and dst.startswith("/") and os.path.normpath("/" + dst.lstrip("/")) in ("/.aos/kernel/exec",):
            raise Bad("pack %s: binds something else at /.aos/kernel/exec; refused (a child is not offered an entry)" % pack,
                      why="pack")
    if parent_exec:
        out.append(dict(NO_EXEC_ENTRY))
    return out


def strict_utf8(v):
    """every string (keys too) must encode as UTF-8; a lone surrogate (\\ud800) is a bad request. A loop, not
    recursion: a deep but valid request must not hit Python's recursion limit here"""
    todo = [v]
    while todo:
        x = todo.pop()
        if isinstance(x, str):
            try:
                x.encode("utf-8")
            except UnicodeEncodeError:
                raise Bad("not UTF-8: a string with a lone surrogate", why="not UTF-8")
        elif isinstance(x, dict):
            todo.extend(x.keys())
            todo.extend(x.values())
        elif isinstance(x, list):
            todo.extend(x)


def no_dups(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise Bad("duplicate key %r" % k[:40], why="duplicate key")
        d[k] = v
    return d


class Agent:
    def __init__(self, cfg, top):
        self.name = cfg["name"]
        if not AGENT_RE.fullmatch(self.name):
            raise RuntimeError("agent name %r" % self.name)
        self.pack = cfg["pack"]
        self.allowed = list(cfg["packs"])
        self.cfg = cfg
        self.top = top
        self.sockdir = os.path.join("/chan", self.name)
        self.sock = os.path.join(self.sockdir, "sock")
        self.owned = {}            # daemon name -> {"req": name, "pack": ..., "outs": ...}
        self.lock = threading.Lock()
        self.conns = 0
        self.tokens = float(LIM["burst"])
        self.t_tok = mono()
        self.expect_cg = None
        self.failed = []           # monotonic times of starts the daemon refused (quota, see LIM failed_starts)
        self.inflight = 0          # starts sent to the daemon, answer not back yet (they count toward that quota)
        self.done = threading.Event()
        self.exit = None
        self.cv = threading.Condition(self.lock)   # wait requests sleep here; the events reader notifies
        self.self_pid = None       # the agent's own main process (ns pid), from /aos/procs/<agent>/pid
        self.self_exit = None      # (exit text, how we learned it) once the agent is gone
        self.top_exec = False      # the agent's pack has /.aos/kernel/exec (then a child pack gets the no-exec cover)

    # -- starting the agent itself (a top-level proc: ctl start -json; its stdout / stderr are paths outside)
    def start_self(self):
        pj = self.load_pack(self.pack, top=True)
        self.top_exec = any(isinstance(e, dict) and e.get("dst") == "/.aos/kernel/exec" for e in pj.get("ns", []))
        c = dict(pj, name=self.name, argv=self.cfg["argv"], cwd=self.cfg.get("cwd", "/"),
                 stdout=self.cfg["stdout"], stderr=self.cfg["stderr"])
        ms = start_json(c)
        r = record(self.name, start_ms=round(ms, 2))
        m = re.search(r"ns: (\d+)", pfile(self.name, "pid"))
        with self.lock:
            self.self_pid = int(m.group(1)) if m else None
        m = re.fullmatch(r"(.*/)?(p-[^/]+)", r["cgroup_dir"])
        if not m:
            raise RuntimeError("agent %s: no cgroup folder (%r)" % (self.name, r["cgroup_dir"]))
        self.expect_cg = "0::%s/%s/self" % (self.top["cg_root"], m.group(2))
        say("started agent %s (%s), its requests must come from %s" % (self.name, m.group(2), self.expect_cg))

    def load_pack(self, pack, top=False):
        """a trusted pack.json under /packs (a folder the agents cannot write); never a path from a request"""
        d = os.path.join("/packs", pack)
        st = os.lstat(d)
        if not os.path.isdir(d) or os.path.islink(d) or st.st_uid != os.getuid():
            raise Bad("pack %s: not a plain folder of the operator" % pack)
        fd = os.open(os.path.join(d, "pack.json"), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd) as f:
            pj = json.loads(f.read(1 << 20))
        inside = pj.pop("inside", None)
        pj.pop("description", None)
        extra = set(pj) - PACK_KEYS
        if extra:
            raise Bad("pack %s: pack.json has keys this init does not pass on: %s" % (pack, sorted(extra)))
        if top:
            if inside:
                raise Bad("pack %s: built --inside, not an agent pack" % pack)
        elif os.path.normpath(str(inside)) != os.path.join(self.top["host_packs"], self.pack):
            raise Bad("pack %s: not built --inside this agent's pack" % pack)
        else:   # T4 review L3: the narrowing cover, as pack run --in adds it
            if self.top_exec and not os.path.isfile(os.path.join("/packs", self.pack, ".aos", "pack", "no-exec")):
                raise Bad("pack %s: the agent's pack %s has /.aos/kernel/exec but no .aos/pack/no-exec (built before 11-30): "
                          "rebuild it" % (pack, self.pack), why="pack")
            pj["ns"] = exec_cover(pj.get("ns"), self.top_exec, pack)
        return pj

    # -- the request socket
    def serve(self):
        try:
            os.unlink(self.sock)
        except FileNotFoundError:
            pass
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(self.sock)
        srv.listen(64)
        srv.settimeout(0.5)
        self.srv = srv
        threading.Thread(target=self.accept_loop, daemon=True, name="accept-" + self.name).start()

    def accept_loop(self):
        while not self.done.is_set():
            try:
                c, _ = self.srv.accept()
            except socket.timeout:
                continue
            except OSError as e:
                if self.done.is_set():   # the agent is gone and its socket closed
                    break
                log_err("handler_errors", "accept %s: %s" % (self.name, e))
                time.sleep(0.05)
                continue
            try:
                self.take(c)
            except Exception as e:  # nothing an agent does may stop this loop
                log_err("handler_errors", "take %s: %r" % (self.name, e))
                try:
                    c.close()
                except OSError:
                    pass

    def take(self, c):
        try:
            pid, cg = peer_cgroup(c)
        except OSError:
            pid, cg = -1, None
        if cg is None or self.expect_cg is None or cg != self.expect_cg:   # fail closed
            # per agent, first and last few (second review L-4: one agent filling a global list -- e.g. with
            # connections left in the backlog by its own procs that are gone -- hid what came after, even from others)
            e = {"pid": pid, "cgroup": (cg or "?")[-120:]}
            with log_lock:
                r = LOG["peers_refused"].setdefault(self.name, {"n": 0, "first": [], "last": []})
                r["n"] += 1
                if len(r["first"]) < CAP["peers_refused"]:
                    r["first"].append(e)
                else:
                    r["last"] = (r["last"] + [e])[-CAP["peers_refused"]:]
            self.reply_close(c, {"ok": False, "error": "refused: requests are taken only from agent %s itself, "
                                                       "not from procs started in its pack" % self.name})
            return
        with self.lock:
            if self.conns >= LIM["conns"]:
                busy = True
            else:
                busy = False
                self.conns += 1
        if busy:
            self.count("busy")
            self.reply_close(c, {"ok": False, "error": "busy: %d connections open already" % LIM["conns"]})
            return
        try:
            threading.Thread(target=self.conn_loop, args=(c,), daemon=True).start()
        except Exception:   # no thread: give the slot back
            with self.lock:
                self.conns -= 1
            raise

    def reply_close(self, c, msg):
        try:
            c.settimeout(0.2)
            c.sendall((json.dumps(msg) + "\n").encode())
        except OSError:
            pass
        try:
            c.close()
        except OSError:
            pass

    def count(self, why):
        """why: one of REASONS (never request text)"""
        if why not in REASONS:
            why = "other"
        with log_lock:
            key = "%s: %s" % (self.name, why)
            if key in LOG["rejected"] or len(LOG["rejected"]) < CAP["rejected"]:
                LOG["rejected"][key] = LOG["rejected"].get(key, 0) + 1

    def conn_loop(self, c):
        buf = b""
        served = 0
        t_end = mono() + LIM["conn_s"]
        CONN.t_end = t_end
        held = [True]

        def free():   # third review L-3: the slot is given back before the last line goes out, so a client that
            # connects again right away (after "closing", "idle", ...) is not told "busy"
            if held[0]:
                held[0] = False
                with self.lock:
                    self.conns -= 1
        try:
            while not self.done.is_set() and served < LIM["requests_per_conn"]:
                # wait for a line: idle_s for its first byte, then line_s for the rest (a part already here, sent
                # together with the line before: line_s from now). The connection's age (conn_s) is never told with
                # a line of its own -- the client would read it as the reply to its next request (second review
                # M-1): the last reply before conn_s carries "closing": true; if conn_s passes while nothing of a
                # request is here, the connection is closed without a word (the client sees EOF, connects again)
                t_idle = mono() + LIM["idle_s"]
                t_line = mono() + LIM["line_s"] if buf else None
                while b"\n" not in buf:
                    if len(buf) >= LIM["line_bytes"]:
                        self.count("line too long")
                        free()
                        self.send(c, {"ok": False, "error": "request longer than %d bytes; closing" % LIM["line_bytes"]})
                        return
                    now = mono()
                    if t_line is None and now >= t_end:
                        self.count("connection too old")
                        return
                    end = t_line if t_line is not None else min(t_idle, t_end)
                    if now >= end:   # (t_end is past only when t_line is None: that returned above)
                        self.count("line timeout" if t_line is not None else "idle")
                        free()
                        self.send(c, {"ok": False, "error": ("request not finished within %.1f s; closing" % LIM["line_s"])
                                      if t_line is not None else "idle %.0f s; closing" % LIM["idle_s"]})
                        return
                    c.settimeout(min(end - now, 0.5))
                    try:
                        b = c.recv(LIM["line_bytes"] - len(buf))
                    except socket.timeout:
                        continue
                    if not b:
                        return
                    if t_line is None:
                        t_line = mono() + LIM["line_s"]
                    buf += b
                line, buf = buf.split(b"\n", 1)
                served += 1
                if not self.take_token():
                    self.count("rate")
                    out = {"ok": False, "error": "too many requests (%.0f/s); slow down" % LIM["rate"]}
                else:
                    out = self.handle(line)
                last = mono() >= t_end or served >= LIM["requests_per_conn"] or self.done.is_set()
                if last:   # the client knows: this reply is the connection's last, connect again for the next
                    out["closing"] = True
                    free()
                if not self.send(c, out):
                    return
                if last:
                    if mono() >= t_end:
                        self.count("connection too old")
                    return
        except Exception as e:
            log_err("handler_errors", "conn %s: %r" % (self.name, e))
        finally:
            try:
                c.close()
            except OSError:
                pass
            free()

    def send(self, c, msg):
        try:
            c.settimeout(LIM["send_s"])
            c.sendall((json.dumps(msg) + "\n").encode())
            return True
        except OSError:
            self.count("reply not taken")
            return False

    def take_token(self):
        with self.lock:
            now = mono()
            self.tokens = min(LIM["burst"], self.tokens + (now - self.t_tok) * LIM["rate"])
            self.t_tok = now
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False

    # -- one request
    def handle(self, line):
        t = mono()
        try:
            try:
                req = json.loads(line.decode("utf-8"), object_pairs_hook=no_dups)
            except Bad:
                raise
            except (UnicodeDecodeError, ValueError, RecursionError) as e:
                raise Bad("not JSON (%s)" % type(e).__name__, why="not JSON")
            strict_utf8(req)
            if not isinstance(req, dict):
                raise Bad("a request is one JSON object")
            op = req.get("op")
            if not isinstance(op, str) or op not in KEYS:
                raise Bad("op must be one of %s" % sorted(KEYS), why="op must be one of")
            need, may = KEYS[op]
            extra = set(req) - need - may
            if extra:
                raise Bad("keys not taken: %s (the init builds the proc's config itself; a request names only %s)"
                          % (sorted(k[:40] for k in extra)[:10], sorted(need | may)))
            missing = need - set(req)
            if missing:
                raise Bad("missing: %s" % sorted(missing))
            out = getattr(self, "op_" + op)(req)
            out["ok"] = True
            out["init_ms"] = round((mono() - t) * 1000, 3)
            return out
        except Bad as e:
            self.count(reason(e))
            note("refused", agent=self.name, why=str(e)[:200])
            return {"ok": False, "error": str(e)[:400]}
        except CtlError as e:   # full text (may hold host paths) only in the init's log
            self.count("daemon refused")
            note("daemon refused", agent=self.name, why=str(e)[:300])
            return {"ok": False, "error": "the daemon refused the request (the reason is in the init's log)"}
        except Exception as e:
            log_err("handler_errors", "handle %s: %r" % (self.name, e))
            self.count("init error")
            return {"ok": False, "error": "init error (%s)" % type(e).__name__}

    def req_name(self, req):
        n = req.get("name")
        if not isinstance(n, str) or not NAME_RE.fullmatch(n):
            raise Bad("name: 1-40 of letters, digits, _ - (not starting with -)", why="name")
        return n, "%s.%s" % (self.name, n)

    def running(self, dn, v):
        """second review L-1: a proc counts as running while its main process is alive OR its cgroup still has
        processes (a tool that put a loop in the background and exited shows dead but keeps running). The init
        reads the cgroup's cgroup.events ("populated 1": a process anywhere under it); forget (forget -k) takes
        those leftovers. This init needs the cgroup on (my_cgroup_root), so every proc has one.
        Third review L-4: it is done only when read so -- state "dead" and "populated 0"; a file that cannot be read
        (or says something else) counts as running. L-5: that answer is final (a dead proc does not come back, and
        nothing can put a process into its cgroup: the tools have no cgroupfs), so it is kept in the owned entry
        (v; a new start under the name makes a new entry).
        Review of 09070522c, L-2: called WITHOUT self.lock (it reads /aos); the mark is set under it"""
        if v.get("done"):
            return False
        if pfile(dn, "state") != "dead":
            return True
        ev = text(os.path.join(AOS, "procs", dn, "cgroup", "cgroup.events"), 4096)
        if re.search(r"^populated 0$", ev, re.M) and not re.search(r"^populated 1$", ev, re.M):
            with self.lock:
                v["done"] = True
            return False
        return True

    def mine(self, req, starting_ok=False):
        """(name, daemon name, the table entry) of a proc this agent started. Review of 09070522c, L-3: an entry still
        "starting" (its start not back from the daemon) is refused for kill / forget / list by name -- forget could
        drop it while the start is on its way; only wait may name it (it sleeps until the start is back)"""
        n, dn = self.req_name(req)
        with self.lock:
            v = self.owned.get(dn)
            if v is None:
                raise Bad("name %s: not a proc you started" % n, why="name")
            if v.get("starting") and not starting_ok:
                raise Bad("name %s: still starting (ask again when its start is back)" % n, why="name")
        if pfile(dn, "parent") != self.name:   # belt and braces: the daemon's own record
            raise Bad("name %s: not a proc you started" % n, why="name")
        return n, dn, v

    def op_start(self, req):
        n, dn = self.req_name(req)
        pack = req["pack"]
        if not isinstance(pack, str) or not PACK_RE.fullmatch(pack):
            raise Bad("pack: one plain name (a-z 0-9 -)")
        if pack not in self.allowed:
            raise Bad("pack %s: not one of yours (%s)" % (pack, ", ".join(self.allowed)))
        argv = req["argv"]
        if not isinstance(argv, list) or not 1 <= len(argv) <= 64 or not all(isinstance(a, str) for a in argv):
            raise Bad("argv: a list of 1-64 strings")
        if any("\0" in a or len(a.encode()) > 4096 for a in argv) or sum(len(a) for a in argv) > 6000:
            raise Bad("argv: no NUL, 4096 bytes each, 6000 in all")
        if not argv[0].startswith("/"):
            raise Bad("argv[0]: an absolute path in the pack's sky")
        cwd = req.get("cwd", "/")
        if not isinstance(cwd, str) or not cwd.startswith("/") or "\0" in cwd or len(cwd) > 1024 or \
                os.path.normpath(cwd) != cwd or cwd.startswith("//"):
            raise Bad("cwd: a clean absolute path")
        with self.lock:
            # third review L-5: the cheap checks first; the live count (reads of /aos) last, and it stops at the limit
            if dn in self.owned:
                raise Bad("name %s: in use (forget it first)" % n)
            if len(self.owned) >= LIM["names"]:
                raise Bad("too many names kept: %d (forget some)" % len(self.owned))
            now = mono()
            self.failed = [t for t in self.failed if now - t < LIM["failed_window_s"]]
            # second review L-3: starts still on their way to the daemon count as failed until they are back, so
            # that several connections at once cannot get more than the quota to the daemon
            if len(self.failed) + self.inflight >= LIM["failed_starts"]:
                raise Bad("too many failed starts: %d in %.0f s (wait)" % (len(self.failed), LIM["failed_window_s"]))
            # review of 09070522c, L-2: the name is taken ("starting") and the table copied under the lock; the live
            # count reads /aos (up to ~2 reads per entry) OUTSIDE it, so the events reader (which needs this lock for
            # every exit of this agent) is not held up. A start on another connection at the same time sees this
            # entry as "starting" and counts it as live, so together they still cannot pass the limit
            mine_v = {"req": n, "pack": pack, "starting": True}
            self.owned[dn] = mine_v
            self.inflight += 1
            others = [(d, v) for d, v in self.owned.items() if d != dn]
        try:
            live = 0
            for d, v in others:
                if v.get("starting") or self.running(d, v):
                    live += 1
                    if live >= LIM["procs"]:
                        raise Bad("too many procs: %d running (limit %d)" % (live, LIM["procs"]))
            if pfile(self.name, "state") != "alive":
                raise Bad("you are not running")   # cannot happen for a live peer; kept for clarity
            pj = self.load_pack(pack)
            outs = ("/tmp/%s.out" % n, "/tmp/%s.err" % n)   # in the agent's sky (start -in: PARENT's paths)
            c = dict(pj, name=dn, argv=argv, cwd=cwd, stdout=outs[0], stderr=outs[1])
            lost0 = READER.lost_n
            ms = start_json(c, parent=self.name, who=self.name)
        except BaseException as e:
            with self.cv:
                self.inflight -= 1
                if self.owned.get(dn) is mine_v:   # only this start's own entry
                    del self.owned[dn]
                self.cv.notify_all()   # a wait on the name (another connection) ends: "forgotten"
                if isinstance(e, CtlError):
                    self.failed.append(mono())
            raise
        m = re.search(r"ns: (\d+)", pfile(dn, "pid"))
        pid = int(m.group(1)) if m else None
        with self.cv:
            self.inflight -= 1
            # review of 09070522c, L-3: never re-create the entry (setdefault made a ghost if it had been forgotten
            # meanwhile); since L-3 nothing but this start removes a "starting" entry, so this is an init bug
            gone = self.owned.get(dn) is not mine_v
            if not gone:
                early = mine_v.pop("early", [])
                mine_v.pop("starting", None)
                mine_v.update(pack=pack, outs=outs, pid=pid)
                for e_pid, ex, t_ev in early:   # its exit event came before the start was back
                    if pid is None or e_pid == pid:
                        self.mark_dead(mine_v, ex, t_ev)
                self.cv.notify_all()   # a wait that named it while it was starting
        if gone:
            log_err("handler_errors", "start %s: its entry went away while it started" % dn)
            raise Bad("name %s: gone from the table while it started (init error)" % n, why="init error")
        if READER.lost_n != lost0 or not READER.ok:   # events may have been lost while it started: read it once
            READER.resync_one(self, dn, mine_v)
        record(dn, agent=self.name, pack=pack, start_ms=round(ms, 2))
        note("started", agent=self.name, name=dn, pack=pack)
        return {"name": n, "stdout": outs[0], "stderr": outs[1], "ctl_ms": round(ms, 3)}

    def op_kill(self, req):
        n, dn, _ = self.mine(req)
        sig = req.get("signal", "TERM")
        if not isinstance(sig, str) or sig not in SIGNALS:
            raise Bad("signal: one of %s" % sorted(SIGNALS))
        if pfile(dn, "state") != "alive":
            raise Bad("name %s: not running" % n)
        ctl("kill %s %s" % (dn, sig), who=self.name)
        return {"name": n}

    def op_forget(self, req):
        n, dn, v = self.mine(req)
        if pfile(dn, "state") != "dead":
            raise Bad("name %s: still running (kill it first)" % n)
        ctl("forget -k %s" % dn, who=self.name)
        with self.cv:
            if self.owned.get(dn) is v:   # L-3/L-4: only the entry this request looked at
                del self.owned[dn]
            self.cv.notify_all()   # a wait on it (another connection) ends: "forgotten"
        return {"name": n}

    def op_list(self, req):
        if "name" in req:
            _, dn, v = self.mine(req)
            ents = [(dn, v)]
        else:
            with self.lock:
                ents = sorted(((d, v) for d, v in self.owned.items() if not v.get("starting")), key=lambda x: x[0])
        out = []
        for dn, v in ents:
            st = pfile(dn, "state")
            ex = pfile(dn, "exit")
            if st == "dead":
                with self.lock:
                    # review of 09070522c, L-4: the state was read outside the lock; mark only the entry it was read
                    # for (not one forgotten and started again under the name meanwhile)
                    if self.owned.get(dn) is v and not v.get("dead"):
                        self.mark_dead(v, ex, None)   # the exit line may still be on its way
            out.append({"name": dn.split(".", 1)[1], "state": st, "exit": ex})
        return {"procs": out}

    def op_wait(self, req):
        """wait until one of my procs has ended (its main process: state dead), at most timeout seconds (default 10,
        at most wait_s) and never past this connection's age limit. Sleeps on this agent's own condition; the events
        reader wakes it. Reply: state dead + exit + t_exit (the daemon's UTC time of the exit, seconds since 1970),
        or state alive + timed_out"""
        n, dn, v0 = self.mine(req, starting_ok=True)
        to = req.get("timeout", 10)
        if isinstance(to, bool) or not isinstance(to, (int, float)) or not 0 <= to <= LIM["wait_s"]:
            raise Bad("timeout: a number of seconds, 0 to %g" % LIM["wait_s"], why="timeout")
        t0 = mono()
        end = min(t0 + to, getattr(CONN, "t_end", t0 + to))
        with self.cv:
            while True:
                v = self.owned.get(dn)
                if v is not v0:   # forgotten (and maybe started again: that is another proc)
                    raise Bad("name %s: forgotten while you waited" % n, why="name")
                left = end - mono()
                if v.get("dead") or self.done.is_set() or not READER.ok or left <= 0:
                    break
                self.cv.wait(left)
        if not v.get("dead") and not READER.ok:   # no events (the reader ended): read the daemon's state once
            READER.resync_one(self, dn, v)
        with self.lock:   # the reply from the entry, under the table lock
            out = {"name": n, "state": "dead", "exit": v.get("exit"), "t_exit": v.get("t_exit")} if v.get("dead") \
                else {"name": n, "state": "alive", "timed_out": True}
        self.log_wait(out, mono() - t0)
        return out

    def log_wait(self, out, s):
        """review of 09070522c, L-1: the init's record of waits is changed under log_lock only (main() dumps LOG under
        it; a dict that changes size while json.dump walks it raised, and the init exited 1). The agent's entry is
        made before it starts (main), setdefault stays for a wait that comes some other way"""
        with log_lock:
            w = LOG["waits"].setdefault(self.name, {"n": 0, "dead": 0, "timed_out": 0, "max_s": 0.0})
            w["n"] += 1
            w["max_s"] = round(max(w["max_s"], s), 3)
            w["dead" if out["state"] == "dead" else "timed_out"] += 1

    def mark_dead(self, v, ex, t_ev):
        """(lock held) the entry's main process has ended"""
        v["dead"] = True
        v["exit"] = ex
        v["t_exit"] = t_ev

    def on_exit(self, dn, pid, ex, t_ev):
        """(the events reader) an exit line for a name of this agent, or for the agent itself. Only dict updates under
        this agent's lock; never a send, never a read of /aos. Returns what it did (for the reader's counts)"""
        with self.cv:
            if dn == self.name:
                if self.self_pid is None or pid is None or pid == self.self_pid:
                    self.self_exit = (ex, "events")
                    self.cv.notify_all()
                    return "routed"
                return "stale"
            v = self.owned.get(dn)
            if v is None:
                return "not ours"      # never started by this agent, or forgotten already
            if v.get("starting"):
                if len(v.setdefault("early", [])) < 4:
                    v["early"].append((pid, ex, t_ev))
                return "routed"
            if v.get("dead") and v.get("t_exit") is not None:
                return "stale"
            if pid is not None and v.get("pid") is not None and pid != v["pid"]:
                return "stale"         # an older proc of the same name (forgotten and started again)
            self.mark_dead(v, ex, t_ev)
            self.cv.notify_all()
            return "routed"

    # -- the agent went away
    def wait(self):
        """the agent's own exit comes from the events file (the reader sets self_exit); no polling while it runs.
        If the reader has ended (the events file failed), fall back to reading its state"""
        with self.cv:
            while self.self_exit is None and READER.ok:
                self.cv.wait(5)
        how = self.self_exit[1] if self.self_exit else "state (events reader ended)"
        while pfile(self.name, "state") == "alive":   # after an exit line the state is dead already (daemon README)
            time.sleep(0.05)
        self.how = how
        self.exit = pfile(self.name, "exit")
        self.done.set()
        try:
            self.srv.close()
        except OSError:
            pass
        say("agent %s is gone (%s); %d procs it started are gone with it" % (self.name, self.exit, len(self.owned)))


# ------------------------------------------------------------------ the daemon's events file

def utc_s(ts):
    """2026-11-29T11:21:22.010Z -> seconds since 1970 (None if it is not that shape)"""
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(\.\d+)?Z", ts)
    if not m:
        return None
    import calendar
    return calendar.timegm(tuple(int(x) for x in m.groups()[:6]) + (0, 0, 0)) + float(m.group(7) or 0)


class Reader:
    """one thread, one fd of /aos/events (opened before any agent starts, so no exit is missed). It only parses lines
    and hands exits to the owning agent (Agent.on_exit: dict updates under that agent's lock). An agent cannot make
    it wait: it never sends to an agent, the only locks it takes are the agents' table locks and log_lock (both held
    only for dict updates by everyone; review of 09070522c, L-2), and on "lost A..B" it reads
    /aos/procs/<name>/state for the live entries itself"""

    def __init__(self):
        self.agents = {}
        self.fd = None
        self.ok = False
        self.lost_n = 0

    def open(self):
        self.fd = os.open(os.path.join(AOS, "events"), os.O_RDONLY)
        self.ok = True
        threading.Thread(target=self.run, daemon=True, name="events").start()

    def run(self):
        buf, end = b"", "EOF"
        try:
            while True:
                b = os.read(self.fd, 65536)
                if not b:
                    break
                buf += b
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    try:
                        self.line(line.decode("utf-8", "replace"))
                    except Exception as e:   # one odd line must not stop the reader
                        log_err("handler_errors", "events line %r: %r" % (line[:100], e))
                if len(buf) > 8192:   # the daemon's lines are at most 1024 bytes
                    buf = b""
        except Exception as e:
            end = repr(e)[:200]
        self.ok = False
        with log_lock:
            LOG["reader"]["end"] = end
        for ag in list(self.agents.values()):   # waits fall back to reading the state
            with ag.cv:
                ag.cv.notify_all()

    def line(self, l):
        R = LOG["reader"]
        now = time.time()
        with log_lock:
            R["lines"] += 1
        if l.startswith("lost "):
            with log_lock:
                if len(R["lost"]) < 20:
                    R["lost"].append(l[:60])
            self.lost_n += 1
            self.resync()
            return
        p = l.split(" ")
        if len(p) < 4:
            return
        t_ev = utc_s(p[1])
        if t_ev is not None:
            lag = (now - t_ev) * 1000
            with log_lock:
                R["max_lag_ms"] = round(max(R["max_lag_ms"], lag), 2)
                if len(R["lag_ms"]) < 5000:
                    R["lag_ms"].append(round(lag, 2))
        ev = p[2:]
        if ev[0] != "exit" or len(ev) < 6 or ev[2] != "pid":
            return
        dn = ev[1]
        try:
            pid = int(ev[3])
        except ValueError:   # not the daemon's shape: skipped (a pid is always a number)
            with log_lock:
                R["odd"] = R.get("odd", 0) + 1
            return
        ex = " ".join(ev[4:])
        ag = self.agents.get(dn.split(".", 1)[0])
        what = ag.on_exit(dn, pid, ex, t_ev) if ag is not None else "not ours"
        with log_lock:
            R["exits"] += 1
            if what == "routed":
                R["routed"][ag.name] = R["routed"].get(ag.name, 0) + 1
                if len(R.setdefault("exit_log", [])) < 3000:
                    R["exit_log"].append([dn, round(now, 3)])
            else:
                key = what.replace(" ", "_")
                R[key] = R.get(key, 0) + 1

    def resync_one(self, ag, dn, v):
        """read one entry's state from the daemon (after lost events, or with no events); mark it if it is dead.
        Review of 09070522c, L-4: v is the entry the caller looked at; the state is read outside the lock, so only that
        entry is marked (not one forgotten and started again under the name meanwhile)"""
        if pfile(dn, "state") == "dead":
            ex = pfile(dn, "exit")
            with ag.cv:
                if ag.owned.get(dn) is v and not v.get("starting") and not v.get("dead"):
                    ag.mark_dead(v, ex, None)
                    ag.cv.notify_all()

    def resync(self):
        """events were lost: every agent's live entries (and the agents themselves) read once from /aos"""
        for ag in list(self.agents.values()):
            with ag.lock:
                ents = [(d, v) for d, v in ag.owned.items() if not v.get("dead") and not v.get("starting")]
            for d, v in ents:
                self.resync_one(ag, d, v)
            if ag.self_exit is None and ag.self_pid is not None and pfile(ag.name, "state") == "dead":
                with ag.cv:
                    ag.self_exit = (pfile(ag.name, "exit"), "state (after lost events)")
                    ag.cv.notify_all()


READER = Reader()


def write_result(path):
    """the init's record, written once at the end. Review of 09070522c, L-1: the text is made under log_lock (every
    change to LOG is made under it) and written after; whatever goes wrong here is said and the init's exit code
    stays what it was (a request -- e.g. a wait finishing just then -- never changes it). Returns True if written"""
    for _ in range(3):
        try:
            with log_lock:
                s = json.dumps(LOG, indent=1)
            with open(path + ".tmp", "w") as f:
                f.write(s)
            os.replace(path + ".tmp", path)
            return True
        except Exception as e:
            say("could not write %s: %r" % (path, e))
    return False


def main():
    cfg = json.load(open(sys.argv[1]))
    LIM.update(cfg.get("limits", {}))
    # host_packs: only to compare with a pack.json's "inside" (the path pack build wrote, outside the daemon); the
    # init no longer writes config files for the daemon (ctl start -json), so it has no host folder of its own
    top = {"host_packs": cfg["host_packs"], "cg_root": my_cgroup_root()}
    READER.open()   # before any agent starts: from "now", nothing missed
    say("up: pid %d, daemon dir %s, cgroup root %s, limits %s" % (os.getpid(), AOS, top["cg_root"], LIM))
    agents = []
    rc = 0
    for a in cfg["agents"]:
        ag = Agent(a, top)
        with log_lock:   # L-1: made before the agent runs; a wait only changes numbers in it
            LOG["waits"].setdefault(ag.name, {"n": 0, "dead": 0, "timed_out": 0, "max_s": 0.0})
        READER.agents[ag.name] = ag
        os.makedirs(ag.sockdir, exist_ok=True)
        ag.serve()              # the socket is there before the agent runs
        if a.get("after"):      # start only after that agent is gone (keeps the measurements apart)
            prev = next(x for x in agents if x.name == a["after"])
            prev.done.wait()
        try:
            ag.start_self()
        except Exception as e:
            log_err("errors", "start agent %s: %r" % (ag.name, e))
            ag.done.set()
            rc = 1
            agents.append(ag)
            continue
        agents.append(ag)
        threading.Thread(target=ag.wait, daemon=True).start()
    for ag in agents:
        ag.done.wait()
    LOG["agents"] = {ag.name: {"exit": ag.exit, "expect_cgroup": ag.expect_cg, "end_from": getattr(ag, "how", None)}
                     for ag in agents}
    LOG["reader"]["ok_at_end"] = READER.ok
    LOG["limits"] = LIM
    LOG["me"] = {"pid": os.getpid(), "locks": pfile(os.environ.get("AOS_NAME", "init"), "locks"), "cgroup_root": top["cg_root"],
                 "uptime_s": round(mono() - T0, 2), "threads_at_end": threading.active_count()}
    write_result("/chan/init-result.json")
    if any(ag.exit != "code 0" for ag in agents) or LOG["errors"]:
        rc = rc or 1
    say("all agents gone; errors %d; bye (%d)" % (len(LOG["errors"]), rc))
    return rc


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        LOG["errors"].append("init crashed: %r" % e)
        try:
            with open("/chan/init-result.json", "w") as f:
                json.dump(LOG, f, indent=1)
        except OSError:
            pass
        raise
