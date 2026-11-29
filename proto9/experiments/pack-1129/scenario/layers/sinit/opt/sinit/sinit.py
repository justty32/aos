#!/usr/bin/python3
"""sinit.py: a small init for aos-daemon. It starts the agents named in its config as ordinary procs (Landlock, no ctl),
opens one request socket per agent, and does only this for them: start a proc inside that agent's pack (ctl start -in),
kill, list and forget what that agent started. Everything an agent sends is untrusted.

  sinit.py CONFIG.json        (paths in its own sky; see the scenario README, "small init" mode, for the format)

Identity: the socket an agent can reach is bound only into its own sky (one folder per agent), and every connection's
peer must be that agent's own process: SO_PEERCRED / SO_PEERPIDFD -> /proc/<pid>/cgroup must be exactly the agent's
cgroup (.../p-<agent>-N/self), not a proc started inside its pack. The pack a proc starts in is the agent's (start -in
<agent>), never read from the request; the request may only name one of the packs the config allows for that agent.
"""

import json
import os
import re
import socket
import sys
import threading
import time

AOS = os.environ.get("AOS_DAEMON", "/aos")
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
}
SIGNALS = {"TERM", "KILL", "INT", "HUP", "USR1", "USR2", "STOP", "CONT", "QUIT"}
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")  # what an agent may call its proc (no dots, no spaces,
                                                          # not starting with -); the daemon name is <agent>.<name>
PACK_RE = re.compile(r"[a-z][a-z0-9-]{0,31}")         # a pack name: one plain folder name under /packs
AGENT_RE = re.compile(r"[a-z][a-z0-9-]{0,31}")
PACK_KEYS = {"env", "ns", "root_size", "uid", "locks", "net"}  # what a trusted pack.json may hand to the daemon
KEYS = {"start": ({"op", "pack", "name", "argv"}, {"cwd"}),
        "kill": ({"op", "name"}, {"signal"}),
        "list": ({"op"}, {"name"}),
        "forget": ({"op", "name"}, set())}

ctl_lock = threading.Lock()
log_lock = threading.Lock()
LOG = {"events": [], "procs": {}, "rejected": {}, "errors": [], "conns": {}, "peers_refused": []}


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


def ctl(line):
    with ctl_lock:
        t = mono()
        try:
            fd = os.open(os.path.join(AOS, "ctl"), os.O_WRONLY)
            try:
                os.write(fd, (line + "\n").encode())
            finally:
                os.close(fd)
        except OSError as e:
            st = text(os.path.join(AOS, "status"))
            err = next((l for l in st.splitlines() if l.startswith("aos_ctl_error:")), "")
            raise CtlError("%s: %s" % (e.strerror, err[len("aos_ctl_error:"):].strip()[:400]))
        return (mono() - t) * 1000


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
        LOG["procs"][name] = r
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
    except OSError:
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
    """a request we refuse; the text goes back to the agent"""


def no_dups(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise Bad("duplicate key %r" % k[:40])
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
        self.done = threading.Event()
        self.exit = None

    # -- starting the agent itself (a top-level proc: ctl start with a host path; see README, daemon item 2)
    def start_self(self):
        pj = self.load_pack(self.pack, top=True)
        c = dict(pj, name=self.name, argv=self.cfg["argv"], cwd=self.cfg.get("cwd", "/"),
                 stdout=self.cfg["stdout"], stderr=self.cfg["stderr"])
        self.write_cfg(self.name, c)
        ms = ctl("start %s/cfg/%s.json" % (self.top["host_chan"], self.name))
        r = record(self.name, start_ms=round(ms, 2))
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
        return pj

    def write_cfg(self, dname, c):
        p = os.path.join("/chan/cfg", dname + ".json")
        tmp = p + ".tmp"
        with open(tmp, "w") as f:
            json.dump(c, f)
        os.replace(tmp, p)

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
                with log_lock:
                    LOG["errors"].append("accept %s: %s" % (self.name, e))
                time.sleep(0.05)
                continue
            try:
                self.take(c)
            except Exception as e:  # nothing an agent does may stop this loop
                with log_lock:
                    LOG["errors"].append("take %s: %r" % (self.name, e))
                try:
                    c.close()
                except OSError:
                    pass

    def take(self, c):
        pid, cg = peer_cgroup(c)
        if cg != self.expect_cg:
            with log_lock:
                if len(LOG["peers_refused"]) < 100:
                    LOG["peers_refused"].append({"agent": self.name, "pid": pid, "cgroup": (cg or "?")[-120:]})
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
        threading.Thread(target=self.conn_loop, args=(c,), daemon=True).start()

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
        with log_lock:
            key = "%s: %s" % (self.name, why)
            LOG["rejected"][key] = LOG["rejected"].get(key, 0) + 1

    def conn_loop(self, c):
        buf = b""
        served = 0
        try:
            while not self.done.is_set() and served < LIM["requests_per_conn"]:
                # wait for a line: idle_s for its first byte, then line_s for the rest
                t_idle = mono() + LIM["idle_s"]
                t_line = None
                while b"\n" not in buf:
                    if len(buf) >= LIM["line_bytes"]:
                        self.count("line too long")
                        self.send(c, {"ok": False, "error": "request longer than %d bytes; closing" % LIM["line_bytes"]})
                        return
                    now = mono()
                    end = t_line if t_line is not None else t_idle
                    if now >= end:
                        self.count("line timeout" if t_line is not None else "idle")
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
                if not self.send(c, out):
                    return
        except Exception as e:
            with log_lock:
                LOG["errors"].append("conn %s: %r" % (self.name, e))
        finally:
            try:
                c.close()
            except OSError:
                pass
            with self.lock:
                self.conns -= 1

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
                raise Bad("not JSON (%s)" % type(e).__name__)
            if not isinstance(req, dict):
                raise Bad("a request is one JSON object")
            op = req.get("op")
            if not isinstance(op, str) or op not in KEYS:
                raise Bad("op must be one of %s" % sorted(KEYS))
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
            self.count(str(e).split(":")[0][:60])
            note("refused", agent=self.name, why=str(e)[:200])
            return {"ok": False, "error": str(e)[:400]}
        except CtlError as e:
            self.count("daemon refused")
            note("daemon refused", agent=self.name, why=str(e)[:300])
            return {"ok": False, "error": "the daemon refused: %s" % str(e)[:400]}
        except Exception as e:
            with log_lock:
                LOG["errors"].append("handle %s: %r" % (self.name, e))
            return {"ok": False, "error": "init error (%s)" % type(e).__name__}

    def req_name(self, req):
        n = req.get("name")
        if not isinstance(n, str) or not NAME_RE.fullmatch(n):
            raise Bad("name: 1-40 of letters, digits, _ - (not starting with -)")
        return n, "%s.%s" % (self.name, n)

    def mine(self, req):
        n, dn = self.req_name(req)
        with self.lock:
            if dn not in self.owned:
                raise Bad("name %s: not a proc you started" % n)
        if pfile(dn, "parent") != self.name:   # belt and braces: the daemon's own record
            raise Bad("name %s: not a proc you started" % n)
        return n, dn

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
            if dn in self.owned:
                raise Bad("name %s: in use (forget it first)" % n)
            live = sum(1 for d, v in self.owned.items() if v.get("starting") or pfile(d, "state") == "alive")
            if live >= LIM["procs"]:
                raise Bad("too many procs: %d running (limit %d)" % (live, LIM["procs"]))
            if len(self.owned) >= LIM["names"]:
                raise Bad("too many names kept: %d (forget some)" % len(self.owned))
            self.owned[dn] = {"req": n, "pack": pack, "starting": True}
        try:
            if pfile(self.name, "state") != "alive":
                raise Bad("you are not running")   # cannot happen for a live peer; kept for clarity
            pj = self.load_pack(pack)
            outs = ("/tmp/%s.out" % n, "/tmp/%s.err" % n)   # in the agent's sky (start -in: PARENT's paths)
            c = dict(pj, name=dn, argv=argv, cwd=cwd, stdout=outs[0], stderr=outs[1])
            self.write_cfg(dn, c)
            ms = ctl("start -in %s %s/cfg/%s.json" % (self.name, self.top["host_chan"], dn))
        except Exception:
            with self.lock:
                self.owned.pop(dn, None)
            raise
        with self.lock:
            self.owned[dn] = {"req": n, "pack": pack, "outs": outs}
        record(dn, agent=self.name, pack=pack, start_ms=round(ms, 2))
        note("started", agent=self.name, name=dn, pack=pack)
        return {"name": n, "stdout": outs[0], "stderr": outs[1], "ctl_ms": round(ms, 3)}

    def op_kill(self, req):
        n, dn = self.mine(req)
        sig = req.get("signal", "TERM")
        if not isinstance(sig, str) or sig not in SIGNALS:
            raise Bad("signal: one of %s" % sorted(SIGNALS))
        if pfile(dn, "state") != "alive":
            raise Bad("name %s: not running" % n)
        ctl("kill %s %s" % (dn, sig))
        return {"name": n}

    def op_forget(self, req):
        n, dn = self.mine(req)
        if pfile(dn, "state") != "dead":
            raise Bad("name %s: still running (kill it first)" % n)
        ctl("forget -k %s" % dn)
        with self.lock:
            self.owned.pop(dn, None)
        return {"name": n}

    def op_list(self, req):
        if "name" in req:
            names = [self.mine(req)[1]]
        else:
            with self.lock:
                names = sorted(d for d, v in self.owned.items() if not v.get("starting"))
        out = []
        for dn in names:
            st = pfile(dn, "state")
            ex = pfile(dn, "exit")
            if st == "dead":
                with self.lock:
                    if dn in self.owned:
                        self.owned[dn]["dead"] = True
            out.append({"name": dn.split(".", 1)[1], "state": st, "exit": ex})
        return {"procs": out}

    # -- the agent went away
    def wait(self):
        """wait on a pidfd of the agent's main process (no polling of /aos while it runs), then confirm with the daemon"""
        m = re.search(r"ns: (\d+)", pfile(self.name, "pid"))
        try:
            pfd = os.pidfd_open(int(m.group(1)))
            __import__("select").select([pfd], [], [])
            os.close(pfd)
        except (OSError, AttributeError, ValueError):
            pass
        while pfile(self.name, "state") == "alive":
            time.sleep(0.05)
        self.exit = pfile(self.name, "exit")
        self.done.set()
        try:
            self.srv.close()
        except OSError:
            pass
        say("agent %s is gone (%s); %d procs it started are gone with it" % (self.name, self.exit, len(self.owned)))


def main():
    cfg = json.load(open(sys.argv[1]))
    LIM.update(cfg.get("limits", {}))
    top = {"host_chan": cfg["host_chan"], "host_packs": cfg["host_packs"], "cg_root": my_cgroup_root()}
    os.makedirs("/chan/cfg", exist_ok=True)
    say("up: pid %d, daemon dir %s, cgroup root %s, limits %s" % (os.getpid(), AOS, top["cg_root"], LIM))
    agents = []
    rc = 0
    for a in cfg["agents"]:
        ag = Agent(a, top)
        os.makedirs(ag.sockdir, exist_ok=True)
        ag.serve()              # the socket is there before the agent runs
        if a.get("after"):      # start only after that agent is gone (keeps the measurements apart)
            prev = next(x for x in agents if x.name == a["after"])
            prev.done.wait()
        try:
            ag.start_self()
        except Exception as e:
            LOG["errors"].append("start agent %s: %r" % (ag.name, e))
            ag.done.set()
            rc = 1
            agents.append(ag)
            continue
        agents.append(ag)
        threading.Thread(target=ag.wait, daemon=True).start()
    for ag in agents:
        ag.done.wait()
    LOG["agents"] = {ag.name: {"exit": ag.exit, "expect_cgroup": ag.expect_cg} for ag in agents}
    LOG["limits"] = LIM
    LOG["me"] = {"pid": os.getpid(), "locks": pfile(os.environ.get("AOS_NAME", "init"), "locks"), "cgroup_root": top["cg_root"],
                 "uptime_s": round(mono() - T0, 2), "threads_at_end": threading.active_count()}
    with log_lock:
        with open("/chan/init-result.json.tmp", "w") as f:
            json.dump(LOG, f, indent=1)
    os.replace("/chan/init-result.json.tmp", "/chan/init-result.json")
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
