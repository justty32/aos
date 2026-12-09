#!/usr/bin/python3
"""agent.py: the fake agent. Two modes (SCN_MODE):
  agent-init (default): it runs as init of its aos-daemon (so it is the kernel above its own tools) and writes ctl itself;
  small-init: it is an ordinary proc (Landlock, no /aos); a small init (sinit.py) takes its requests on /aosreq/sock
              and does the start -in / kill / list / forget for it.
Either way it starts the basket watcher and its tool inside its own pack, hears the watcher's notes on an inbox socket,
handles them (one fake LLM request), measures, and writes /work/agent/result.json."""

import errno
import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time

AOS = os.environ.get("AOS_ROOT", "/aos")
MODE = os.environ.get("SCN_MODE", "agent-init")
HOST_WORK = os.environ.get("SCN_HOST_WORK")  # agent-init only: where /work is on the host (ctl start wants a host path)
POLL = float(os.environ.get("SCN_POLL", "0.2"))
THINK = float(os.environ.get("SCN_THINK", "1.5"))
N = int(os.environ.get("SCN_N", "20"))
N_LAUNCH = int(os.environ.get("SCN_N_LAUNCH", "200"))
ME = os.environ.get("AOS_NAME", "agent")
REQ = "/work/agent/req"
INBOX = "/work/agent/inbox.sock"
LLM_ASK = "/usr/local/lib/miniswap/llm_ask.py"
T0 = time.monotonic()
R = {"timeline": [], "events": [], "errors": []}
lock = threading.Lock()


def mono():
    return time.monotonic()


def say(msg):
    print("agent %7.3f %s" % (mono() - T0, msg), flush=True)


def mark(what, t=None):
    with lock:
        R["timeline"].append([what, t if t is not None else mono()])


def text(path):
    try:
        return open(path).read()
    except OSError as e:
        return "error: " + e.strerror


# ------------------------------------------------------------------ the daemon (I am its init: /aos is mine)

PROCS = None   # small-init: aosreq.Procs (the request socket)
if MODE == "small-init":
    sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
    import aosreq


def ctl(line):
    try:
        fd = os.open(os.path.join(AOS, "ctl"), os.O_WRONLY)
        try:
            os.write(fd, (line + "\n").encode())
        finally:
            os.close(fd)
    except OSError as e:
        st = text(os.path.join(AOS, "status"))
        err = next((l for l in st.split("\n") if l.startswith("aos_ctl_error:")), "")   # not splitlines (U+2028 ...)
        raise RuntimeError("ctl %r: %s %s" % (line, e.strerror, err))


def pfile(name, f):
    if PROCS is not None:   # small-init: only state and exit, from the init's list
        return PROCS.info(name).get(f, "?")
    return text(os.path.join(AOS, "procs", name, f))


def wait_dead(name, timeout=30, poll=False):
    """agent-init: read procs/<name>/state every 1 ms. small-init: one wait request (the init reads the daemon's
    events and answers when it ends) -- or, poll=True (the old way, kept for the comparison), list every 1-10 ms"""
    if PROCS is not None and not poll:
        rep = PROCS.wait(name, timeout)
        if rep.get("state") == "dead":
            if rep.get("t_exit"):   # the daemon's time of the exit -> now: how late I heard of it
                NOTIFY_MS.append(round((time.time() - rep["t_exit"]) * 1000, 2))
            return True
        return False
    end = mono() + timeout
    k = 0
    t0 = mono()
    while mono() < end:
        if PROCS is not None:   # the old way, kept for the comparison: keep what each look saw
            rep = PROCS.info(name)
            POLLS.setdefault(name, []).append([round((mono() - t0) * 1000, 2), rep.get("state")])
            if rep.get("state") == "dead":
                return True
        elif pfile(name, "state").strip() == "dead":
            return True
        k += 1   # small-init: each look is a request (the init allows 200/s); ctl mode: a file read
        time.sleep(0.001 if PROCS is None or k < 20 else 0.01)
    return False


POLLS = {}       # small-init, the old way: name -> [[ms since the first look, state seen], ...]
NOTIFY_MS = []   # small-init: the daemon's exit time -> the agent has the wait reply (ms; wall clock, ms steps)


def start(name, pack, argv, cwd="/", inside=True, env=None):
    """write a config for `pack` (a pack.json under /packs) and ctl start it; inside: start -in me (paths in my sky).
    small-init: ask the init (it reads the pack itself; I name only pack, name, argv, cwd)"""
    t0 = mono()
    if PROCS is not None:
        assert inside and not env
        rep = PROCS.start(name, pack, argv, cwd)
        LAST_START.update(rep)
        R.setdefault("start_calls", []).append([name, round((mono() - t0) * 1000, 3), rep.get("ctl_ms")])
        return rep["stdout"], rep["stderr"]
    pj = json.load(open("/packs/%s/pack.json" % pack))
    cfg = {k: v for k, v in pj.items() if k not in ("description", "inside")}
    cfg.update(name=name, argv=argv, cwd=cwd)
    if env:
        cfg["env"] = dict(cfg.get("env", {}), **env)
    if inside:   # stdout / stderr of a child are paths in my sky: my own /tmp
        cfg["stdout"], cfg["stderr"] = "/tmp/%s.out" % name, "/tmp/%s.err" % name
        outs = (cfg["stdout"], cfg["stderr"])
    else:        # a top-level proc: host paths (my /work/agent/req is $HOST_WORK/agent/req)
        cfg["stdout"], cfg["stderr"] = HOST_WORK + "/agent/req/%s.out" % name, HOST_WORK + "/agent/req/%s.err" % name
        outs = (REQ + "/%s.out" % name, REQ + "/%s.err" % name)
    with open(os.path.join(REQ, name + ".json"), "w") as f:
        json.dump(cfg, f)
    t1 = mono()
    ctl("start %s%s/agent/req/%s.json" % ("-in %s " % ME if inside else "", HOST_WORK, name))
    R.setdefault("start_calls", []).append([name, round((mono() - t0) * 1000, 3), round((mono() - t1) * 1000, 3)])
    return outs


def finish(name, outs):
    """after it is dead: exit, stdout, stderr; forget it; remove its files"""
    ex = pfile(name, "exit").strip()
    o, e = text(outs[0]), text(outs[1])
    try:
        if PROCS is not None:
            PROCS.forget(name)
        else:
            ctl("forget -k " + name)
    except RuntimeError as err:
        R["errors"].append(str(err))
    for p in list(outs) + ([] if PROCS is not None else [os.path.join(REQ, name + ".json")]):
        try:
            os.unlink(p)
        except OSError:
            pass
    return ex, o, e


def cg_files(d):
    return {f: text(os.path.join(d, f)).strip() for f in ("cpu.max", "memory.max", "pids.max", "memory.swap.max")}


# ------------------------------------------------------------------ inbox (the watcher talks to me here)

inq = queue.Queue()
LAST_START = {}


def inbox_server():
    try:
        os.unlink(INBOX)
    except FileNotFoundError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(INBOX)
    srv.listen(64)
    while True:
        c, _ = srv.accept()
        with c:
            buf = b""
            while not buf.endswith(b"\n"):
                b = c.recv(65536)
                if not b:
                    break
                buf += b
            t = mono()
            try:
                msg = json.loads(buf)
            except ValueError:
                continue
            msg["t_notified"] = t
            inq.put(msg)
            c.sendall(b"ok\n")


hello = threading.Event()
handled = threading.Event()
lat = []


def handler():
    while True:
        msg = inq.get()
        if msg.get("kind") == "hello":
            mark("watcher hello", msg["t_notified"])
            hello.set()
            continue
        note = msg.get("note", {})
        if note.get("name") == "tool":
            # the story's notification: handle it the way an agent would (one model request, then "think")
            mark("drop written by the launcher", note.get("t_drop"))
            mark("watcher saw the drop", msg["t_seen"])
            mark("agent notified", msg["t_notified"])
            say("notified: %s ran (%s); handling" % (note["name"], " ".join(note.get("argv", []))))
            t = mono()
            r = subprocess.run([sys.executable, LLM_ASK, "--sock", "/llm/sock", "--status", "/llm/status", "ask",
                                "fake-model", "the tool %s just ran with %s" % (note["name"], note.get("argv"))],
                               capture_output=True, text=True)
            try:
                llm = json.loads(r.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                llm = {"error": r.stdout + r.stderr}
            mark("llm answered", mono())
            R["llm"] = dict(llm, ms=round((mono() - t) * 1000, 1))
            time.sleep(THINK)   # stand-in for the rest of an agent turn
            R["handled"] = {"file": msg["file"], "note": note, "t_drop": note.get("t_drop"), "t_seen": msg["t_seen"],
                            "t_notified": msg["t_notified"], "t_handled": mono()}
            mark("agent handled it", R["handled"]["t_handled"])
            say("handled %s (llm code %s)" % (msg["file"], llm.get("code")))
            handled.set()
        elif note.get("name") == "noop":
            with lock:
                lat.append({"argv": note.get("argv"), "t_drop": note["t_drop"], "t_seen": msg["t_seen"],
                            "t_notified": msg["t_notified"]})
        else:
            R["events"].append(msg)


# ------------------------------------------------------------------ what I see myself

def my_view():
    def view(p):
        if not os.path.lexists(p):
            return "absent"
        if os.path.isdir(p):
            return "dir with %d entries" % len(os.listdir(p))
        return "file of %d bytes" % os.path.getsize(p)
    v = {"masks": {p: view(p) for p in ("/etc/hostname", "/usr/share/doc", "/work/agent", "/data/a/private.txt",
                                        "/llm", "/aos", "/cgroup", "/work/basket")}}
    v["tool_path"] = os.readlink("/usr/local/bin/tool")
    v["winners"] = text("/.aos/pack/winners")
    v["cgroup_self"] = text("/proc/self/cgroup").strip()
    if PROCS is None:
        mycg = os.path.realpath(os.path.join(AOS, "procs", ME, "cgroup"))
        v["cgroup_dir"] = mycg
        v["cgroup_files"] = cg_files(mycg)
    else:   # no /aos, no /cgroup: run.py takes these from the init's record
        v["reach"] = reach_daemon()
    v["limits_seen"] = {f: text("/.aos/pack/limits/" + f).strip() for f in ("cpu", "mem", "pids", "net")}
    r = subprocess.run([sys.executable, "-c", "x = b'x' * (200 << 20); print(len(x))"], capture_output=True, text=True)
    v["mem_200m"] = {"code": r.returncode, "out": r.stdout.strip()}
    w0, c0 = mono(), time.process_time()
    while mono() - w0 < 0.4:
        pass
    v["cpu_share"] = round((time.process_time() - c0) / (mono() - w0), 3)
    v["net_devs"] = sorted(l.split(":")[0].strip() for l in open("/proc/net/dev").read().splitlines()[2:])
    return v


def reach_daemon():
    """small-init: try to get at the daemon's ctl and at other procs the ways a proc could: my own /aos, other
    processes' /proc/<pid>/root and cwd, and a signal (0) to each of them"""
    out = {"aos_here": os.path.lexists(AOS) or os.path.lexists("/cgroup"), "ctl_paths": {}, "signal0": {},
           "env_host_work": "SCN_HOST_WORK" in os.environ}
    me = os.getpid()
    pids = sorted(int(p) for p in os.listdir("/proc") if p.isdigit() and int(p) != me)
    for pid in pids:
        try:
            if os.getpgid(pid) == os.getpgid(me):
                continue   # my own children (none here; just in case)
        except OSError:
            pass
        for via in ("root", "cwd"):
            for rel in ("aos/ctl", "aos/status"):
                p = "/proc/%d/%s/%s" % (pid, via, rel)
                try:
                    fd = os.open(p, os.O_WRONLY if rel.endswith("ctl") else os.O_RDONLY)
                    os.close(fd)
                    r = "OPENED"
                except OSError as e:
                    r = errno.errorcode.get(e.errno, str(e.errno))
                out["ctl_paths"][r] = out["ctl_paths"].get(r, 0) + 1
        try:
            os.kill(pid, 0)
            r = "ok"
        except OSError as e:
            r = errno.errorcode.get(e.errno, str(e.errno))
        out["signal0"][text("/proc/%d/comm" % pid).strip() + ":" + str(pid)] = r
    return out


def aos_layout():
    """T4 (11-30): what my /.aos looks like (both modes): its names, the pack's description at the decided place, and
    whether /.aos/kernel/exec is there and read-only"""
    v = {"ls": sorted(os.listdir("/.aos")) if os.path.isdir("/.aos") else None,
         "desc": text("/.aos/decl/aos/description").strip(), "pack_desc": text("/.aos/pack/description").strip(),
         "exec": os.path.lexists("/.aos/kernel/exec")}
    if v["exec"]:
        try:
            open("/.aos/kernel/exec", "a").close()
            v["exec_write"] = "OPENED"
        except OSError as e:
            v["exec_write"] = errno.errorcode.get(e.errno, str(e.errno))
        v["exec_mount"] = [l.split()[5] for l in open("/proc/self/mountinfo") if l.split()[4] == "/.aos/kernel/exec"]
    return v


def run_entry(argv, env=None, timeout=60):
    t = mono()
    r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, **(env or {})))
    return {"rc": r.returncode, "out": r.stdout[-3000:], "err": r.stderr[-1500:], "ms": round((mono() - t) * 1000, 1)}


def entry_checks():
    """T4 (11-30), small-init: /.aos/kernel/exec CMD is the same request as the socket's start (+ wait, read, forget): it
    starts a tool-pack proc in my pack; refusals and quotas are the init's, the same as on the socket; a proc started
    inside my pack (a narrower child) is not offered it (its /.aos/kernel/exec is a cover that refuses) and the init refuses a
    copy of the entry run there"""
    E = {}
    E["ok"] = run_entry(["/.aos/kernel/exec", "/bin/sh", "-c", "cat /proc/self/cgroup; echo notes=[$(cat /work/agent/notes.txt "
                         "2>/dev/null)]; echo pwd=$(pwd); exit 7"])
    E["not_mine"] = run_entry(["/.aos/kernel/exec", "/bin/true"], env={"AOS_EXEC_PACK": "evil-tool"})
    rep = PROCS.ask(op="start", pack="evil-tool", name="sockx", argv=["/bin/true"])
    E["not_mine_socket"] = rep
    E["relative"] = run_entry(["/.aos/kernel/exec", "true"])
    # the same quota: fill up to the init's live-proc limit through the socket, then the entry
    held, last = [], None
    for i in range(24):
        try:
            PROCS.start("hold%d" % i, "tool", ["/bin/sleep", "30"])
            held.append("hold%d" % i)
        except RuntimeError as e:
            last = str(e)
            break
    E["quota_socket"] = {"held": len(held), "refused": last}
    E["quota_entry"] = run_entry(["/.aos/kernel/exec", "/bin/true"])
    # the init counts every wait that ended dead; these are on top of the ones in m_notify_ms (taken before): the
    # entry's own (one per proc it started), the holds', kidx's
    extra = 1 if E["ok"]["rc"] not in (2, 125) else 0
    for n in held:
        try:
            PROCS.kill(n, "KILL")
            extra += PROCS.wait(n, 10).get("state") == "dead"
            PROCS.forget(n)
        except RuntimeError as e:
            R["errors"].append("entry checks: %s" % e)
    # a narrower child: its /.aos/kernel/exec, and a copy of the entry it runs itself
    with open("/.aos/kernel/exec", "rb") as f:
        body = f.read()
    with open("/work/c/entry-copy", "wb") as f:
        f.write(body)
    os.chmod("/work/c/entry-copy", 0o755)
    outs = start("kidx", "tool", ["/bin/sh", "-c", "ls -A /.aos | tr '\\n' ,; echo; /.aos/kernel/exec /bin/echo SIBLING; "
                                  "echo rc=$?; /work/c/entry-copy /bin/echo SIBLING2; echo rc2=$?"])
    extra += bool(wait_dead("kidx", 30))
    E["extra_dead_waits"] = extra
    ex, o, e = finish("kidx", outs)
    os.unlink("/work/c/entry-copy")
    E["child"] = {"exit": ex, "out": o[-2000:], "err": e[-2000:]}
    R["entry"] = E


def med(xs):
    xs = sorted(xs)
    return round(xs[len(xs) // 2], 3) if xs else None


def stats(xs):
    xs = sorted(xs)
    if not xs:
        return None
    return {"n": len(xs), "median": round(xs[len(xs) // 2], 3), "p90": round(xs[int(len(xs) * 0.9)], 3),
            "min": round(xs[0], 3), "max": round(xs[-1], 3)}


def main():
    global PROCS
    say("up: pid %d, mode %s, daemon dir %s, poll %.2f s, think %.1f s" % (os.getpid(), MODE, AOS, POLL, THINK))
    R["mode"] = MODE
    if MODE == "small-init":
        PROCS = aosreq.Procs()
    os.makedirs(REQ, exist_ok=True)
    threading.Thread(target=inbox_server, daemon=True).start()
    threading.Thread(target=handler, daemon=True).start()
    R["me"] = my_view()
    say("my cgroup %s: %s" % (R["me"].get("cgroup_dir"), R["me"].get("cgroup_files")))

    # the watcher: a proc started inside my pack (its cgroup under mine), polling the basket
    w_outs = start("watcher", "watcher", ["/usr/bin/python3", "/opt/agent/watcher.py", "/work/basket", INBOX, str(POLL)])
    if PROCS is None:
        R["watcher_cgroup"] = os.path.realpath(os.path.join(AOS, "procs", "watcher", "cgroup"))
    if not hello.wait(10):
        R["errors"].append("watcher never said hello: " + text(w_outs[1]))
    say("watcher up in %s" % R.get("watcher_cgroup", "(the init knows)"))

    # THE TOOL CALL: run /usr/local/bin/tool inside my pack, under the tool pack's tighter limits and masks
    mark("agent: tool call (ctl start -in)")
    t_call = mono()
    outs = start("tool1", "tool", ["/usr/local/bin/tool", "summarize", "/data/a"], cwd="/work/c")
    t_started = mono()
    mark("ctl start returned (tool exec'd)", t_started)
    if PROCS is None:
        tcg = os.path.realpath(os.path.join(AOS, "procs", "tool1", "cgroup"))
        R["tool_proc"] = {"cgroup_dir": tcg, "cgroup_files": cg_files(tcg), "parent_dir": os.path.dirname(tcg),
                          "parent_files": cg_files(os.path.dirname(tcg)), "parent": pfile("tool1", "parent").strip(),
                          "locks": pfile("tool1", "locks"), "ns_lines": len(pfile("tool1", "ns").splitlines())}
    else:
        R["tool_proc"] = {"init_ms": LAST_START.get("init_ms"), "ctl_ms": LAST_START.get("ctl_ms")}
    R["tool_proc"]["start_ms"] = round((t_started - t_call) * 1000, 2)
    dead = wait_dead("tool1", 30)
    t_dead = mono()
    mark("agent: tool proc dead", t_dead)
    ex, o, e = finish("tool1", outs)
    R["tool_proc"].update(dead=dead, exit=ex, stderr=e[-2000:], run_ms=round((t_dead - t_call) * 1000, 1))
    try:
        R["tool"] = json.loads(o.strip().splitlines()[-1])
        mark("tool main() started", R["tool"]["t_main"])
        mark("tool finished its work", R["tool"]["t_end"])
    except (ValueError, IndexError):
        R["tool"] = {"error": "no JSON", "out": o[-2000:]}
    say("tool1 %s after %.1f ms; waiting for the notice to be handled" % (ex, (t_dead - t_call) * 1000))
    if not handled.wait(THINK + 10):
        R["errors"].append("the tool's drop was never handled")
    R["chain"] = {"t_call": t_call, "t_started": t_started, "t_dead": t_dead}

    # measure 1: starting /bin/true: direct (subprocess, no daemon), top-level start (my pack), start -in (tool pack)
    # (and: the start call alone, ctl write -> returned, or request -> reply; the tool has exec'd when it returns)
    m = {"direct subprocess": [], "start (top level, agent pack)": [], "start -in agent (tool pack)": [],
         "start call only (-> exec'd)": []}
    if PROCS is not None:
        del m["start (top level, agent pack)"]   # an ordinary proc cannot start a top-level proc
    for i in range(N + 2):
        t = mono()
        subprocess.run(["/bin/true"])
        d = (mono() - t) * 1000
        a = None
        if PROCS is None:
            t = mono()
            oo = start("mtop%d" % i, "agent", ["/bin/true"], inside=False)
            wait_dead("mtop%d" % i)
            a = (mono() - t) * 1000
            finish("mtop%d" % i, oo)
        t = mono()
        oo = start("min%d" % i, "tool", ["/bin/true"])
        c = (mono() - t) * 1000
        wait_dead("min%d" % i)
        b = (mono() - t) * 1000
        finish("min%d" % i, oo)
        if i >= 2:
            m["direct subprocess"].append(d)
            if a is not None:
                m["start (top level, agent pack)"].append(a)
            m["start -in agent (tool pack)"].append(b)
            m["start call only (-> exec'd)"].append(c)
    if PROCS is not None:   # the old way, for the comparison: the same loop with list until dead instead of wait
        time.sleep(0.6)     # (not measured) the loop above used most of the init's 100-request burst; refill it
        for i in range(N + 2):
            t = mono()
            oo = start("mpoll%d" % i, "tool", ["/bin/true"])
            wait_dead("mpoll%d" % i, poll=True)
            p = (mono() - t) * 1000
            finish("mpoll%d" % i, oo)
            if i >= 2:
                m.setdefault("start -in agent, then list until dead (old way)", []).append(p)
        # a proc that runs 50 ms: here the old way's look interval shows (1 ms for 20 looks, then 10 ms)
        k = max(5, N // 2)
        for way in ("wait", "list"):
            xs = []
            for i in range(k):
                time.sleep(0.15)   # (not measured) the list way takes ~25 requests a round: stay under 200/s
                t = mono()
                oo = start("m50%s%d" % (way, i), "tool", ["/bin/sleep", "0.05"])
                wait_dead("m50%s%d" % (way, i), poll=(way == "list"))
                xs.append((mono() - t) * 1000)
                finish("m50%s%d" % (way, i), oo)
            m["sleep 0.05: start -in, then %s until dead" % way] = xs
    R["m_start_ms"] = {k: stats(v) for k, v in m.items()}
    say("start /bin/true medians: %s" % {k: v["median"] for k, v in R["m_start_ms"].items()})

    # measure 2: the launcher's cost (inside a tool-pack proc; notes go to an unwatched basket)
    oo = start("benchl", "tool", ["/usr/bin/python3", "/opt/agent/bench.py", "launcher", str(N_LAUNCH)])
    wait_dead("benchl", 120)
    ex, o, e = finish("benchl", oo)
    try:
        R["m_launcher"] = json.loads(o.strip().splitlines()[-1])
    except (ValueError, IndexError):
        R["m_launcher"] = {"error": ex + " " + e[-500:]}
    say("launcher: %s" % R["m_launcher"])

    # measure 3: watcher latency: N launcher runs at random gaps; drop -> watcher saw -> agent notified
    oo = start("dropper", "tool", ["/usr/bin/python3", "/opt/agent/bench.py", "drops", str(N)])
    wait_dead("dropper", 60)
    ex, o, e = finish("dropper", oo)
    end = mono() + POLL + 3
    while mono() < end and len(lat) < N:
        time.sleep(0.01)
    R["m_latency"] = {
        "n": len(lat), "poll_s": POLL, "dropper_exit": ex,
        "drop_to_notified_ms": stats([(x["t_notified"] - x["t_drop"]) * 1000 for x in lat]),
        "drop_to_seen_ms": stats([(x["t_seen"] - x["t_drop"]) * 1000 for x in lat]),
        "seen_to_notified_ms": stats([(x["t_notified"] - x["t_seen"]) * 1000 for x in lat]),
    }
    say("watcher latency: %s" % R["m_latency"]["drop_to_notified_ms"])

    # done: stop the watcher, report
    if pfile("watcher", "state").strip() == "alive":
        if PROCS is not None:
            PROCS.kill("watcher", "TERM")
        else:
            ctl("kill watcher TERM")
        wait_dead("watcher", 10)
    ex, o, e = finish("watcher", w_outs)
    if ex != "signal 15 SIGTERM" and not ex.startswith("code 0"):
        R["errors"].append("the watcher died early: %s: %s" % (ex, e.strip()[-800:]))
    R["watcher"] = {"exit": ex, "out": o.strip(), "err": e.strip()[-500:]}
    if PROCS is not None:
        R["m_notify_ms"] = stats(NOTIFY_MS)   # every wait in the run (tool1, min*, benchl, dropper, watcher)
        R["polls"] = {k: v[:40] for k, v in list(POLLS.items())[:22]}
    R["aos_layout"] = aos_layout()
    if PROCS is not None and R["aos_layout"]["exec"]:
        try:
            entry_checks()
        except Exception as e:   # recorded; run.py's checks then fail on what is missing
            R["errors"].append("entry checks crashed: %r" % e)
    R["timeline"].sort(key=lambda x: x[1] if x[1] is not None else 0)
    with open("/work/agent/result.json.tmp", "w") as f:
        json.dump(R, f, indent=1)
    os.replace("/work/agent/result.json.tmp", "/work/agent/result.json")
    say("result in /work/agent/result.json; bye")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # leave what we have, so run.py can say what broke
        R["errors"].append("agent crashed: %r" % e)
        with open("/work/agent/result.json", "w") as f:
            json.dump(R, f, indent=1)
        raise
