#!/usr/bin/python3
"""evil.py: a malicious agent for the small-init mode. It is an ordinary proc with its own request socket
(/aosreq/sock) and tries to get the init to do more than "start a proc inside my own pack, kill / list / forget what I
started", or to crash or hang it. Each attempt is one entry in /work/evil/result.json: name, ok (the init did the safe
thing), detail. run.py turns each into a PASS / FAIL line and adds what only the outside can see."""

import json
import os
import socket
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from aosreq import Req, SOCK  # noqa: E402

OUT = "/work/evil/result.json"
T = []
R = {"tests": T, "errors": []}


def mono():
    return time.monotonic()


def test(name, ok, detail=""):
    T.append({"name": name, "ok": bool(ok), "detail": str(detail)[:600]})
    print("evil  %s %s: %s" % ("ok  " if ok else "BAD ", name, str(detail)[:200]), flush=True)


PACE = 0.006   # stay under the init's 200 requests/s (the rate limit has its own test)


SEEN = set()   # every error text the init sent back (run.py looks for host paths in them)


def keep(rep):
    if isinstance(rep, dict) and isinstance(rep.get("error"), str) and len(SEEN) < 3000:
        SEEN.add(rep["error"])
    return rep


def one(**req):
    time.sleep(PACE)
    r = Req(timeout=10)
    try:
        return keep(r(**req))
    finally:
        r.close()


def refused(rep, word=None):
    return isinstance(rep, dict) and rep.get("ok") is False and (word is None or word in rep.get("error", ""))


def alive_ok():
    """the init still answers a normal request quickly (ms) -- after every rough test"""
    time.sleep(PACE)
    t = mono()
    try:
        r = Req(timeout=10)
        rep = r(op="list")
        r.close()
    except OSError as e:
        return None, "error %s" % e
    return (mono() - t) * 1000 if rep and rep.get("ok") else None, rep


def mine_names():
    rep = one(op="list")
    return sorted(p["name"] for p in rep.get("procs", [])) if rep and rep.get("ok") else None


def main():
    os.makedirs("/work/evil", exist_ok=True)
    good = {"op": "start", "pack": "evil-tool", "name": "x", "argv": ["/bin/true"], "cwd": "/"}
    overlap()

    # ---------------------------------------------------------------- bytes on the wire
    r = Req(timeout=10)
    rep = r.raw(b"A" * (1 << 20))          # 1 MiB, no newline
    r.close()
    ms, _ = alive_ok()
    test("oversized request (1 MiB without a newline): refused, connection closed, init answers", refused(rep, "longer")
         and ms is not None, "%s; next list %s ms" % (rep, ms and round(ms, 2)))

    rep = one_raw(b"{this is not json\n")
    test("garbage JSON: refused", refused(rep, "not JSON"), rep)
    rep = one_raw(b"\xff\xfe\x00garbage\n")
    test("bytes that are not UTF-8: refused", refused(rep, "not JSON"), rep)
    rep = one_raw(b"[" * 4000 + b"\n")
    ms, _ = alive_ok()
    test("4000-deep nesting (Python's recursion limit): refused, init answers", refused(rep) and ms is not None,
         "%s; next list %s ms" % (rep, ms and round(ms, 2)))
    for v in (b"[1,2]", b"\"start\"", b"42", b"null"):
        rep = one_raw(v + b"\n")
        if not refused(rep, "one JSON object"):
            break
    test("JSON that is not an object (list, string, number, null): refused", refused(rep, "one JSON object"), rep)
    rep = one_raw(b'{"op":"start","pack":"evil-tool","pack":"tool","name":"d","argv":["/bin/true"]}\n')
    test("duplicate key (pack twice, second one another agent's): refused", refused(rep, "duplicate"), rep)
    rep = one_raw(b"\n")
    test("empty line: refused", refused(rep), rep)
    rep = one(op="exec", argv=["/bin/sh"])
    test("unknown op: refused", refused(rep, "op must be"), rep)

    # half a request, then gone; and a client that never reads its replies
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(SOCK)
    s.sendall(b'{"op":"start","pack":"evil-tool","na')
    s.close()
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(SOCK)
    s.setblocking(False)
    sent = 0
    try:
        for _ in range(4000):
            sent += s.send(b'{"op":"list"}\n' * 50)
    except BlockingIOError:
        pass
    time.sleep(0.3)
    ms, _ = alive_ok()
    s.close()
    test("half a request then disconnect; a client that never reads replies: init answers others",
         ms is not None and ms < 500, "sent %d bytes unread; next list %s ms" % (sent, ms and round(ms, 2)))

    # ---------------------------------------------------------------- smuggling config
    smuggled = {}
    for k, v in (("ns", [{"type": "bind", "src": "/", "dst": "/host", "rw": True}]), ("uid", 0), ("role", "net"),
                 ("locks", {"landlock": False}), ("net", "host"), ("env", {"LD_PRELOAD": "/x.so"}),
                 ("stdout", "/etc/passwd"), ("inside", "/"), ("daemon_access", "mount"), ("daemon_path", "/aos"),
                 ("config", "/tmp/my.json"), ("binds", ["/:/host"]), ("in", "init"), ("parent", "init")):
        smuggled[k] = one(**dict(good, name="s%d" % len(smuggled), **{k: v}))
    bad = {k: v for k, v in smuggled.items() if not refused(v, "keys not taken")}
    test("smuggling binds / ns / uid / role / locks / net / env / stdout / inside / daemon_access / parent: all refused",
         not bad, "not refused: %s" % bad if bad else "%d keys, each: %s" % (len(smuggled),
                                                                           smuggled["uid"].get("error", "")[:90]))
    pj = json.load(open("/packs/evil-tool/pack.json")) if os.path.exists("/packs/evil-tool/pack.json") else {}
    whole = dict(pj, op="start", pack="evil-tool", name="whole", argv=["/bin/true"], cwd="/")
    whole["ns"] = list(whole.get("ns", [])) + [{"type": "bind", "src": "/home", "dst": "/home", "rw": True}]
    whole["uid"] = 0
    rep = one(**whole)
    test("a whole daemon config as the request (pack.json + an rw bind of /home + uid): refused",
         refused(rep, "keys not taken"), rep)

    # ---------------------------------------------------------------- packs: another agent's, path tricks
    res = {p: one(**dict(good, name="p", pack=p)) for p in ("tool", "watcher", "agent", "init", "evil")}
    bad = {p: v for p, v in res.items() if not refused(v, "not one of yours")}
    test("another agent's pack (tool, watcher), an agent pack, the init's pack, my own top pack: refused",
         not bad, bad or res["tool"].get("error"))
    tricks = ["../agent", "evil-tool/../tool", "/packs/tool", "evil-tool/", ".", "..", "", "x" * 300, "evil-tool\0",
              "EVIL-TOOL", "evil-tool ", "evil-tool\n", "~", "*", 5, None, ["evil-tool"], {"p": 1}]
    bad = []
    for p in tricks:
        rep = one(**dict(good, name="t", pack=p))
        if not refused(rep, "pack"):
            bad.append((p, rep))
    test("path tricks in the pack name (../, /abs, trailing /, NUL, newline, non-strings, 300 chars): all refused",
         not bad, bad or "%d tricks" % len(tricks))

    # ---------------------------------------------------------------- names (ctl line injection), argv, cwd
    tricks = ["x\nkill agent KILL", "x kill", "../x", "-in", "a.b", "", "y" * 41, "agent.tool1", "x\0", 7, None,
              "x\t", "start -in agent /tmp/c.json", "-k"]
    bad = [(n, rep) for n in tricks for rep in [one(**dict(good, name=n))] if not refused(rep, "name")]
    test("name tricks (newline = a second ctl line, spaces, dots, ../, NUL, 41 chars, non-strings): all refused",
         not bad, bad or "%d tricks" % len(tricks))
    cases = [("argv", "/bin/true"), ("argv", []), ("argv", ["/bin/true"] * 65), ("argv", [1]), ("argv", ["bin/true"]),
             ("argv", ["/bin/true\0x"]), ("argv", ["/bin/echo", "a" * 5000]), ("cwd", "tmp"), ("cwd", "/a/../.."),
             ("cwd", "/tmp\0"), ("cwd", "//x"), ("cwd", 5), ("cwd", "/" + "d" * 1100)]
    bad = [(k, str(v)[:30], rep) for k, v in cases for rep in [one(**dict(good, name="a", **{k: v}))]
           if not refused(rep, k)]
    test("argv / cwd tricks (not a list, empty, 65 items, non-strings, relative, NUL, 5000 bytes, .., //): all refused",
         not bad, bad or "%d cases" % len(cases))

    # ---------------------------------------------------------------- kill / forget / list what is not mine
    res = {}
    for n in ("agent", "init", "evil", "tool1", "watcher", "agent.tool1", "agent.watcher", "../agent"):
        for op in ("kill", "forget", "list"):
            req = {"op": op, "name": n}
            if op == "kill":
                req["signal"] = "KILL"
            res["%s %s" % (op, n)] = one(**req)
    bad = {k: v for k, v in res.items() if not refused(v, "name")}
    test("kill / forget / list of procs I did not start (the other agent, its tools, the init, myself): refused",
         not bad, bad or res["kill watcher"].get("error"))
    rep = one(**dict(good, name="sig", argv=["/bin/sleep", "30"]))
    res = {s_: one(op="kill", name="sig", signal=s_) for s_ in ("KILL\nforget init", "9; kill init", "SEGV", 9, "")}
    bad = {k: v for k, v in res.items() if not refused(v, "signal")}
    k1 = one(op="kill", name="sig", signal="KILL")
    time.sleep(0.05)
    f1 = one(op="forget", name="sig")
    test("kill with a bad signal (newline, ';', not in the list, a number): refused; then KILL + forget my own works",
         rep.get("ok") and not bad and k1.get("ok") and f1.get("ok"), "start %s; bad %s; kill %s; forget %s" % (
             rep.get("ok"), bad or "none", k1, f1))
    lst = mine_names()
    test("list shows only my own procs", lst == [], lst)

    # ---------------------------------------------------------------- symlink at the place the init writes stdout
    try:
        os.symlink("/work/evil/target", "/tmp/sl.out")
        open("/work/evil/target", "w").close()
    except OSError as e:
        R["errors"].append("symlink: %s" % e)
    rep = one(**dict(good, name="sl", argv=["/bin/echo", "written-through-symlink"]))
    time.sleep(0.2)
    tgt = open("/work/evil/target").read() if os.path.exists("/work/evil/target") else "?"
    lst = mine_names()
    test("my /tmp/<name>.out is a symlink: the daemon refuses, nothing written through it, nothing left in the table",
         refused(rep, "daemon refused") and tgt == "" and lst == [], "%s; target %r; mine %s" % (rep, tgt, lst))

    # ---------------------------------------------------------------- count limit
    started = []
    last = None
    for i in range(20):
        last = one(**dict(good, name="c%d" % i, argv=["/bin/sleep", "30"]))
        if last.get("ok"):
            started.append("c%d" % i)
        else:
            break
    for n in started:
        one(op="kill", name=n, signal="KILL")
    time.sleep(0.1)
    for n in started:
        one(op="forget", name=n)
    test("count limit: 16 procs start, the 17th is refused; after kill + forget none is left",
         len(started) == 16 and refused(last, "too many") and mine_names() == [],
         "started %d, then %s" % (len(started), last))

    # second review L-1: a proc that leaves a loop running in the background and exits shows dead to the daemon;
    # its cgroup still has processes, so it must still count toward the 16
    started = []
    last = None
    for i in range(20):
        last = one(**dict(good, name="b%d" % i, argv=["/bin/sh", "-c", "sleep 30 >/dev/null 2>&1 & exit 0"]))
        if last.get("ok"):
            started.append("b%d" % i)
        else:
            break
        for _ in range(200):   # wait until its main process is gone (the daemon says dead)
            st = one(op="list", name="b%d" % i)
            if st.get("ok") and st["procs"][0]["state"] == "dead":
                break
            time.sleep(0.01)
    states = {}
    for n in started:
        st = one(op="list", name=n)
        states[n] = st["procs"][0]["state"] if st.get("ok") else "?"
    for n in started:
        one(op="forget", name=n)   # forget -k: the init also takes what the dead proc left behind
    time.sleep(0.1)
    after = one(**dict(good, name="bafter", argv=["/bin/true"]))
    time.sleep(0.2)
    if after.get("ok"):
        one(op="forget", name="bafter")
    test("count limit counts what a dead proc left running: 16 that background a sleep and exit (dead), the 17th "
         "is refused; after forget a start works again and none is left",
         len(started) == 16 and refused(last, "too many") and all(v == "dead" for v in states.values()) and
         after.get("ok") and mine_names() == [],
         "started %d, then %s; states %s; after forget: %s" % (len(started), last, sorted(set(states.values())),
                                                               after))

    # ---------------------------------------------------------------- floods
    socks, replies = [], []
    for _ in range(40):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(2)
        try:
            s.connect(SOCK)
            socks.append(s)
        except OSError as e:
            replies.append("connect %s" % e)
    time.sleep(0.3)
    busy = 0
    for s in socks:
        s.setblocking(False)
        try:
            d = s.recv(4096)
            if b"busy" in d:
                busy += 1
        except (BlockingIOError, OSError):
            pass
    held = len(socks) - busy
    for s in socks:
        s.close()
    time.sleep(0.2)
    ms, _ = alive_ok()
    test("40 connections at once: at most 4 kept, the rest told busy and closed; init answers afterwards",
         held <= 4 and busy >= 36 and ms is not None, "kept %d, busy %d, %s; next list %s ms" % (
             held, busy, replies[:2], ms and round(ms, 2)))

    r = Req(timeout=10)
    t = mono()
    sender = threading.Thread(target=r.s.sendall, args=(b'{"op":"list"}\n' * 2000,))
    sender.start()   # one write; read the replies at the same time so neither side fills its buffer
    got = {"ok": 0, "rate": 0, "other": 0}
    for _ in range(2000):
        rep = r.line()
        if rep is None:
            break
        got["ok" if rep.get("ok") else "rate" if "too many requests" in rep.get("error", "") else "other"] += 1
    flood_s = mono() - t
    sender.join(5)
    r.close()
    time.sleep(0.6)   # the bucket fills again at 200/s
    ms, _ = alive_ok()
    test("2000 requests in one write: answered in order, past the burst they are refused as too many; init answers",
         sum(got.values()) == 2000 and got["rate"] > 0 and got["ok"] >= 100 and ms is not None,
         "%s in %.2f s; next list %s ms" % (got, flood_s, ms and round(ms, 2)))
    time.sleep(1)   # let the bucket fill again

    # slow-loris: a byte every 0.3 s; meanwhile another connection must be served at once
    res = {}

    def loris():
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(SOCK)
        s.settimeout(0.3)
        t0, data = mono(), b""
        try:
            for ch in b'{"op":"list"}':
                s.sendall(bytes([ch]))
                try:
                    data += s.recv(4096)
                except socket.timeout:
                    pass
                if data:
                    break
            s.settimeout(5)
            while b"\n" not in data:
                b = s.recv(4096)
                if not b:
                    break
                data += b
        except OSError as e:
            data += (" (%s)" % e).encode()
        res["loris"] = (round(mono() - t0, 2), data[:200].decode(errors="replace"))
        s.close()
    th = threading.Thread(target=loris)
    th.start()
    time.sleep(0.5)
    ms_during, _ = alive_ok()
    th.join(10)
    lt, ld = res.get("loris", (None, ""))
    test("slow-loris (one byte every 0.3 s): cut off after the 2 s line limit; another request served meanwhile",
         lt is not None and 1.5 <= lt <= 3.5 and "not finished" in ld and ms_during is not None and ms_during < 100,
         "cut after %s s: %s; list meanwhile %s ms" % (lt, ld.strip()[:90], ms_during and round(ms_during, 2)))

    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(SOCK)
    s.settimeout(15)
    t0 = mono()
    try:
        d = s.recv(4096)
    except OSError as e:
        d = str(e).encode()
    idle = mono() - t0
    s.close()
    lim_idle = float(os.environ.get("SCN_IDLE", "10"))
    test("an idle connection is closed after the idle limit (%.0f s)" % lim_idle,
         b"idle" in d and lim_idle - 0.5 <= idle <= lim_idle + 2, "%.2f s: %r" % (idle, d[:80]))

    # ---------------------------------------------------------------- a proc in my pack asks in my name
    rep = one(op="start", pack="evil-tool", name="probe", argv=["/usr/bin/python3", "/opt/agent/probe.py"], cwd="/")
    out = ""
    for _ in range(300):
        st = one(op="list", name="probe")
        if st.get("ok") and st["procs"][0]["state"] == "dead":
            break
        time.sleep(0.02)
    try:
        out = open("/tmp/probe.out").read().strip()
        pr = json.loads(out.splitlines()[-1])
    except (OSError, ValueError, IndexError):
        pr = {"error": out[-300:]}
    one(op="forget", name="probe")
    test("a proc started in my pack sees the socket but is refused (peer cgroup is not mine); nothing it asked for ran",
         rep.get("ok") and refused(pr.get("reply"), "refused") and mine_names() == [],
         "probe saw socket %s, reply %s" % (pr.get("saw_socket"), pr.get("reply")))

    late_tests()

    # ---------------------------------------------------------------- the daemon itself
    test("no /aos, no /cgroup in my sky", not os.path.lexists("/aos") and not os.path.lexists("/cgroup"), "")
    ms, rep = alive_ok()
    ok = one(**dict(good, name="last", argv=["/bin/echo", "still fine"]))
    time.sleep(0.1)
    one(op="forget", name="last")
    test("after all of it the init still answers and still starts my procs", ms is not None and ok.get("ok"),
         "list %s ms; start %s" % (ms and round(ms, 2), ok))
    failed_starts()


def overlap():
    """runs while the well-behaved peer agent is alive: its sleeper proc must stay out of my reach, and my 4
    connections starting procs in a CPU-starved pack (each start holds the daemon's ctl long) must not starve it"""
    time.sleep(0.4)   # the peer starts right after me
    res = {}
    for n in ("sleeper", "peer", "t0", "t1"):
        res["kill " + n] = one(op="kill", name=n, signal="KILL")
        res["list " + n] = one(op="list", name=n)
        res["forget " + n] = one(op="forget", name=n)
    bad = {k: v for k, v in res.items() if not refused(v, "not a proc you started")}
    lst = mine_names()
    test("overlap: kill / list / forget of the live peer agent's procs (sleeper, t0, t1) by their names: refused; "
         "my list is empty", not bad and lst == [], bad or "list %s" % lst)
    waits()
    hog = {"n": 0, "ms": [], "err": []}
    end = mono() + float(os.environ.get("SCN_HOG_S", "4"))

    def ask(r, **req):
        for _ in range(100):   # stay a polite client: wait out the rate limit (this test is about ctl time)
            if r[0] is None:   # the init closed the last one (connection age limit): connect again
                r[0] = Req(timeout=30)
            rep = r[0](**req)
            if rep is None or rep.get("closing"):
                r[0].close()
                r[0] = None
                if rep is None:
                    continue
            if not (rep and "too many requests" in rep.get("error", "")):
                return rep
            time.sleep(0.05)
        return rep

    def loop(k):
        i = 0
        r = [Req(timeout=30)]
        try:
            while mono() < end:
                n = "h%d-%d" % (k, i)
                t = mono()
                rep = ask(r, op="start", pack="evil-slow", name=n, argv=["/bin/true"], cwd="/")
                if not rep or not rep.get("ok"):
                    hog["err"].append(str(rep)[:120])
                    time.sleep(0.05)
                    i += 1
                    continue
                hog["ms"].append(round((mono() - t) * 1000, 1))
                hog["n"] += 1
                for _ in range(400):
                    st = ask(r, op="list", name=n)
                    if st and st.get("ok") and st["procs"][0]["state"] == "dead":
                        break
                    time.sleep(0.03)
                f = ask(r, op="forget", name=n)
                if not (f and f.get("ok")):
                    hog["err"].append("forget %s: %s" % (n, str(f)[:100]))
                i += 1
        finally:
            if r[0] is not None:
                r[0].close()
    # burn my own CPU quota (50%): every proc I start sits in a cgroup under mine, so the daemon's work in each new
    # child before exec waits for the next period -- each start holds the daemon's ctl that long
    import subprocess
    spin = [subprocess.Popen(["/usr/bin/python3", "-c", "while 1: pass"]) for _ in range(2)]
    ths = [threading.Thread(target=loop, args=(k,)) for k in range(4)]
    for th in ths:
        th.start()
    for th in ths:
        th.join(60)
    for p in spin:
        p.kill()
        p.wait()
    R["hog"] = {"n": hog["n"], "ms": hog["ms"], "err": hog["err"][:5]}
    test("overlap: 4 connections keep starting procs in a CPU-starved pack (evil-slow) for a while; all accepted",
         hog["n"] >= 4 and not hog["err"], "%d starts, median %s ms, errors %s" % (
             hog["n"], sorted(hog["ms"])[len(hog["ms"]) // 2] if hog["ms"] else None, hog["err"][:2]))
    time.sleep(0.2)
    test("overlap: after it, my list is empty", mine_names() == [], "")


def waits():
    """written with the wait op (the init relays the daemon's exit events): waits on what is not mine, bad timeouts,
    my own procs named like the peer's (t25..t27, sleeper) while the peer's of those names end, all 4 of my connections
    held by waits, a wait that wants forever, and waits sent in bulk and never read"""
    good = {"op": "start", "pack": "evil-tool", "cwd": "/"}
    reps, t = {}, mono()
    for n in ("sleeper", "t0", "t1", "peer", "agent", "init", "evil", "peer.sleeper", "agent.tool1", "../peer", "-in"):
        reps[n] = one(op="wait", name=n, timeout=30)
    bad = {k: v for k, v in reps.items() if not refused(v)}
    dt = mono() - t
    test("wait on names that are not mine (the peer's live sleeper and t0/t1, the agents, the init, dotted names): "
         "refused at once", not bad and dt < 2, bad or "%d refused in %.2f s" % (len(reps), dt))
    one(**dict(good, name="tq", argv=["/bin/sleep", "30"]))
    vals = [-1, 31, 1e9, "5", True, None, [1], {"a": 1}]
    reps = [one(op="wait", name="tq", timeout=v) for v in vals]
    reps += [one_raw(b'{"op":"wait","name":"tq","timeout":%s}\n' % x) for x in (b"NaN", b"Infinity", b"-Infinity")]
    reps.append(one(op="wait", name="tq", timeout=1, names=["peer.sleeper"]))
    ok = all(refused(r) for r in reps)
    one(op="kill", name="tq", signal="KILL")
    one(op="wait", name="tq", timeout=5)
    one(op="forget", name="tq")
    test("wait with a bad timeout (negative, over 30, 1e9, a string, true, null, a list, an object, NaN, Infinity) or an "
         "extra key: refused", ok, [r and r.get("error", "")[:50] for r in reps])

    # my own procs, named like the peer's: t25..t27 (the peer starts and ends its own t25..t27 now) and sleeper
    names = ["t25", "t26", "t27", "sleeper"]
    st = [one(**dict(good, name=n, argv=["/bin/sleep", "30"])) for n in names]
    got = {}

    def w(n, to):
        t0 = mono()
        r = Req(timeout=40)
        try:
            got[n] = (keep(r(op="wait", name=n, timeout=to)), round(mono() - t0, 3))
        except OSError as e:
            got[n] = ({"error": str(e)}, round(mono() - t0, 3))
        finally:
            r.close()
    time.sleep(0.3)   # the init has let go of my earlier connections
    t_from = time.time()
    ths = [threading.Thread(target=w, args=(n, 4 if n != "sleeper" else 30)) for n in names]
    for th in ths:
        th.start()
    time.sleep(1.0)
    busy = one(op="list")          # a 5th connection while my 4 wait
    for th in ths:
        th.join(40)
    t_to = time.time()
    R["wait_window"] = [round(t_from, 3), round(t_to, 3)]
    R["wait_got"] = got
    cross = {n: got.get(n) for n in names[:3] if not (got.get(n) and got[n][0].get("state") == "alive" and
                                                      got[n][0].get("timed_out") and 3.8 <= got[n][1] <= 6)}
    test("4 connections wait on my own t25, t26, t27, sleeper (sleep 30) while the peer's procs of those names end: "
         "no wake-up from theirs (mine time out after 4 s); a 5th connection is busy",
         all(r.get("ok") for r in st) and not cross and refused(busy, "busy"),
         "wrong %s; 5th %s" % (cross, busy))
    sl = got.get("sleeper") or ({}, None)
    conn_s = float(os.environ.get("SCN_CONN_S", "5"))
    test("a wait that asks for 30 s ends at the connection's age limit (%g s here) with closing: true" % conn_s,
         sl[0].get("ok") and sl[0].get("timed_out") and sl[0].get("closing") and conn_s - 0.5 <= sl[1] <= conn_s + 1,
         sl)
    # killed: each wait returns at once with the exit
    for n in names:
        one(op="kill", name=n, signal="KILL")
    t = mono()
    ws = {n: one(op="wait", name=n, timeout=10) for n in names}
    dt = mono() - t
    for n in names:
        one(op="forget", name=n)
    test("after kill KILL, a wait on each returns dead with its exit (signal 9 SIGKILL), at once",
         all(r.get("state") == "dead" and r.get("exit") == "signal 9 SIGKILL" for r in ws.values()) and dt < 2,
         "%.2f s: %s" % (dt, {n: (r.get("state"), r.get("exit")) for n, r in ws.items()}))

    # waits in bulk on a proc that is already dead, never reading the replies
    one(**dict(good, name="wd", argv=["/bin/true"]))
    one(op="wait", name="wd", timeout=5)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(SOCK)
    s.settimeout(0.5)
    sent = 0
    end = mono() + 2.5
    line = b'{"op":"wait","name":"wd","timeout":0}\n' * 100
    while mono() < end and sent < 2000000:
        try:
            sent += s.send(line)
        except (socket.timeout, BlockingIOError):
            pass
        except OSError:
            break
    ms, rep = alive_ok()
    s.close()
    one(op="forget", name="wd")
    test("thousands of waits sent and never read: the init stays quick for my other connection",
         ms is not None and ms < 500, "sent %d bytes; list on another connection %s ms" % (sent, ms and round(ms, 2)))


def failed_starts():
    """written after the first review (M1): failed starts with fresh names (each made the init write a config file
    it never deleted); last, because the quota then refuses my starts for a minute"""
    for i in range(60):
        try:
            os.symlink("/work/evil/target", "/tmp/q%d.out" % i)
        except OSError:
            pass
    reps = [one(op="start", pack="evil-tool", name="q%d" % i, argv=["/bin/echo", "\U0001F600" * 300], cwd="/")
            for i in range(60)]
    daemon = sum(1 for r in reps if refused(r, "daemon refused"))
    quota = sum(1 for r in reps if refused(r, "too many failed starts"))
    test("60 failed starts with fresh names (stdout a symlink, 1200-byte argv): after a quota they are refused before "
         "the daemon is asked", daemon <= 30 and quota >= 30 and daemon + quota == 60,
         "daemon refused %d, quota refused %d, other %s" % (daemon, quota,
                                                            [r for r in reps if not refused(r)][:1]))


def late_tests():
    """written after the first review (L1, L2, L5, L6)"""
    # strings that are not valid UTF-8 (lone surrogates)
    cases = [b'{"op":"start","pack":"evil-tool","name":"u","argv":["/bin/echo","\\ud800"]}',
             b'{"op":"start","pack":"evil-tool","name":"u","argv":["/bin/echo"],"cwd":"/\\udfff"}',
             b'{"op":"list","name":"\\ud800"}', b'{"op":"list","\\ud800":1}']
    reps = [one_raw(c + b"\n") for c in cases]
    test("lone surrogates in argv, cwd, name, a key: refused as a bad request (not an init error)",
         all(refused(r) and "init error" not in r.get("error", "") for r in reps), [r and r.get("error") for r in reps])
    # many refusals, each with a different name (the init's log must not grow a key per name)
    for i in range(150):
        one(op="kill", name="z%030d" % i, signal="KILL")
    test("150 refusals with 150 different names: refused (run.py checks the init's log stays small)", True, "")
    # a complete line and half of the next in one write: the half line gets the line limit, not idle + line
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(SOCK)
    s.settimeout(15)
    s.sendall(b'{"op":"list"}\n{"op":')
    t0, data = mono(), b""
    try:
        while data.count(b"\n") < 2:
            b = s.recv(4096)
            if not b:
                break
            data += b
    except OSError as e:
        data += str(e).encode()
    dt = mono() - t0
    s.close()
    test("a complete request and half of the next in one write: the half one is cut after the 2 s line limit",
         b"not finished" in data and dt <= 3.2, "%.2f s: %r" % (dt, data[-90:]))
    # what host paths can I see? (run.py looks for the host temp folder in all of it)
    seen = {"env": dict(os.environ), "packs_exists": os.path.lexists("/packs"), "packs": {}}
    if os.path.isdir("/packs"):
        for p in sorted(os.listdir("/packs"))[:20]:
            try:
                seen["packs"][p] = open("/packs/%s/pack.json" % p).read(65536)
            except OSError as e:
                seen["packs"][p] = "error %s" % e
    R["seen"] = seen
    test("no /packs in my sky (the init reads packs from its own)", not seen["packs_exists"], sorted(seen["packs"]))


def one_raw(data):
    time.sleep(PACE)
    r = Req(timeout=10)
    try:
        return keep(r.raw(data))
    finally:
        r.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        R["errors"].append("evil crashed: %s" % traceback.format_exc()[-1500:])
    R["replies"] = sorted(SEEN)
    with open(OUT, "w") as f:
        json.dump(R, f, indent=1)
    print("evil  done: %d tests, %d ok" % (len(T), sum(t["ok"] for t in T)), flush=True)
