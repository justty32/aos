#!/usr/bin/python3
"""agent.py: the fake agent; it runs as init of its aos-daemon (so it is the kernel above its own tools): it starts the basket watcher and its tool inside its own pack (ctl start -in), hears the watcher's notes on an inbox socket, handles them (one fake LLM request), measures, and writes /work/agent/result.json."""

import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time

AOS = os.environ.get("AOS_DAEMON", "/aos")
HOST_WORK = os.environ["SCN_HOST_WORK"]      # where /work is on the host: ctl start wants a host path (see README)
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

def ctl(line):
    try:
        fd = os.open(os.path.join(AOS, "ctl"), os.O_WRONLY)
        try:
            os.write(fd, (line + "\n").encode())
        finally:
            os.close(fd)
    except OSError as e:
        st = text(os.path.join(AOS, "status"))
        err = next((l for l in st.splitlines() if l.startswith("aos_ctl_error:")), "")
        raise RuntimeError("ctl %r: %s %s" % (line, e.strerror, err))


def pfile(name, f):
    return text(os.path.join(AOS, "procs", name, f))


def wait_dead(name, timeout=30):
    end = mono() + timeout
    while mono() < end:
        if pfile(name, "state").strip() == "dead":
            return True
        time.sleep(0.001)
    return False


def start(name, pack, argv, cwd="/", inside=True, env=None):
    """write a config for `pack` (a pack.json under /packs) and ctl start it; inside: start -in me (paths in my sky)"""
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
    ctl("start %s%s/agent/req/%s.json" % ("-in %s " % ME if inside else "", HOST_WORK, name))
    return outs


def finish(name, outs):
    """after it is dead: exit, stdout, stderr; forget it; remove its files"""
    ex = pfile(name, "exit").strip()
    o, e = text(outs[0]), text(outs[1])
    try:
        ctl("forget -k " + name)
    except RuntimeError as err:
        R["errors"].append(str(err))
    for p in list(outs) + [os.path.join(REQ, name + ".json")]:
        try:
            os.unlink(p)
        except OSError:
            pass
    return ex, o, e


def cg_files(d):
    return {f: text(os.path.join(d, f)).strip() for f in ("cpu.max", "memory.max", "pids.max", "memory.swap.max")}


# ------------------------------------------------------------------ inbox (the watcher talks to me here)

inq = queue.Queue()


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
    mycg = os.path.realpath(os.path.join(AOS, "procs", ME, "cgroup"))
    v["cgroup_dir"] = mycg
    v["cgroup_files"] = cg_files(mycg)
    v["limits_seen"] = {f: text("/.aos/pack/limits/" + f).strip() for f in ("cpu", "mem", "pids", "net")}
    r = subprocess.run([sys.executable, "-c", "x = b'x' * (200 << 20); print(len(x))"], capture_output=True, text=True)
    v["mem_200m"] = {"code": r.returncode, "out": r.stdout.strip()}
    w0, c0 = mono(), time.process_time()
    while mono() - w0 < 0.4:
        pass
    v["cpu_share"] = round((time.process_time() - c0) / (mono() - w0), 3)
    v["net_devs"] = sorted(l.split(":")[0].strip() for l in open("/proc/net/dev").read().splitlines()[2:])
    return v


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
    say("up: pid %d, daemon dir %s, poll %.2f s, think %.1f s" % (os.getpid(), AOS, POLL, THINK))
    os.makedirs(REQ, exist_ok=True)
    threading.Thread(target=inbox_server, daemon=True).start()
    threading.Thread(target=handler, daemon=True).start()
    R["me"] = my_view()
    say("my cgroup %s: %s" % (R["me"]["cgroup_dir"], R["me"]["cgroup_files"]))

    # the watcher: a proc started inside my pack (its cgroup under mine), polling the basket
    w_outs = start("watcher", "watcher", ["/usr/bin/python3", "/opt/agent/watcher.py", "/work/basket", INBOX, str(POLL)])
    R["watcher_cgroup"] = os.path.realpath(os.path.join(AOS, "procs", "watcher", "cgroup"))
    if not hello.wait(10):
        R["errors"].append("watcher never said hello: " + text(w_outs[1]))
    say("watcher up in %s" % R["watcher_cgroup"])

    # THE TOOL CALL: run /usr/local/bin/tool inside my pack, under the tool pack's tighter limits and masks
    mark("agent: tool call (ctl start -in)")
    t_call = mono()
    outs = start("tool1", "tool", ["/usr/local/bin/tool", "summarize", "/data/a"], cwd="/work/c")
    t_started = mono()
    mark("ctl start returned (tool exec'd)", t_started)
    tcg = os.path.realpath(os.path.join(AOS, "procs", "tool1", "cgroup"))
    R["tool_proc"] = {"cgroup_dir": tcg, "cgroup_files": cg_files(tcg), "parent_dir": os.path.dirname(tcg),
                      "parent_files": cg_files(os.path.dirname(tcg)), "parent": pfile("tool1", "parent").strip(),
                      "locks": pfile("tool1", "locks"), "ns_lines": len(pfile("tool1", "ns").splitlines()),
                      "start_ms": round((t_started - t_call) * 1000, 2)}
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
    m = {"direct subprocess": [], "start (top level, agent pack)": [], "start -in agent (tool pack)": []}
    for i in range(N + 2):
        t = mono()
        subprocess.run(["/bin/true"])
        d = (mono() - t) * 1000
        t = mono()
        oo = start("mtop%d" % i, "agent", ["/bin/true"], inside=False)
        wait_dead("mtop%d" % i)
        a = (mono() - t) * 1000
        finish("mtop%d" % i, oo)
        t = mono()
        oo = start("min%d" % i, "tool", ["/bin/true"])
        wait_dead("min%d" % i)
        b = (mono() - t) * 1000
        finish("min%d" % i, oo)
        if i >= 2:
            m["direct subprocess"].append(d)
            m["start (top level, agent pack)"].append(a)
            m["start -in agent (tool pack)"].append(b)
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
        ctl("kill watcher TERM")
        wait_dead("watcher", 10)
    ex, o, e = finish("watcher", w_outs)
    if ex != "signal 15 SIGTERM" and not ex.startswith("code 0"):
        R["errors"].append("the watcher died early: %s: %s" % (ex, e.strip()[-800:]))
    R["watcher"] = {"exit": ex, "out": o.strip(), "err": e.strip()[-500:]}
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
