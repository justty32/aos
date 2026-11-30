#!/usr/bin/python3
"""kinit.py: a minimal aos-daemon init for this experiment: procs ask it over /kreq/sock to start a sibling under the pack they see at /.aos/pack (or /.aos/parent), because a normal proc has no ctl."""
# Runs as the daemon's init (it has /aos/ctl). Listens on /kreq/sock (its writable /kreq; packs bind the same host
# folder read-only at /kreq). One JSON line in: {"argv": [...], "entry": "<path of the entry in the asker's sky>"},
# one JSON line out: {"ok": true, "name", "code", "stdout", "stderr", "asker", "pack"} or {"ok": false, "reason"}.
# Who asks: SO_PEERCRED pid -> /proc/<pid>/cgroup -> the p-<name>-<N> segments (the last one is the asker).
# Which pack: the asker's own bind at /.aos/parent when the entry path is under /.aos/parent/, else at /.aos/pack,
# looked up in the daemon's procs/<asker>/ns.json ("real" = host path of OUT/aos; the asker cannot change it).
# A pack made with --inside (a child pack) is refused: starting inside another proc is not done here.
# The new proc is a top-level proc (start -json) with that pack plus a bind of $KINIT_EXEC_SRC at /.aos/exec.
# Env: KINIT_HOST_KOUT (host path of this init's writable /kout, for the new proc's stdout/stderr),
#      KINIT_EXEC_SRC (host path of the in-sky entry). Log: /kout/kinit.log.
# 11-30: a second thread runs commands run.py drops into /kreq as run-<N>.json (checks D4, D5: aos-run --kernel /aos
# from inside the init, using the daemon's own entry); see selftest().

import errno
import json
import os
import re
import socket
import struct
import threading
import time

AOS = os.environ.get("AOS_ROOT", "/aos")
SOCK = "/kreq/sock"
KOUT = "/kout"
HOST_KOUT = os.environ["KINIT_HOST_KOUT"]
EXEC_SRC = os.environ["KINIT_EXEC_SRC"]
ctl_lock = threading.Lock()
count = [0]
count_lock = threading.Lock()


def log(msg):
    with open(os.path.join(KOUT, "kinit.log"), "a") as f:
        f.write(msg + "\n")


def ctl(line):
    with ctl_lock:
        fd = os.open(os.path.join(AOS, "ctl"), os.O_WRONLY)
        try:
            for i in range(200):   # EBUSY: another writer (the init, another caller) holds ctl; try again
                try:
                    os.write(fd, (line + "\n").encode())
                    return None
                except OSError as e:
                    if e.errno != errno.EBUSY or i == 199:
                        raise
                    os.close(fd)
                    time.sleep(0.005)
                    fd = os.open(os.path.join(AOS, "ctl"), os.O_WRONLY)
        except OSError as e:
            st = open(os.path.join(AOS, "status")).read()
            m = re.search(r"^aos_ctl_error: (.*)$", st, re.M)
            return "%s: %s" % (e.strerror, m.group(1) if m else "?")
        finally:
            os.close(fd)


def asker_of(conn):
    pid = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[0]
    cg = open("/proc/%d/cgroup" % pid).read().strip().split("::", 1)[-1]
    segs = cg.split("/")
    if not segs or segs[-1] != "self":
        return None, cg
    chain = []
    for s in segs[:-1]:
        m = re.match(r"^p-(.+)-(\d+)$", s)
        if m:
            chain.append(m.group(1))
    return (chain[-1] if chain else None), cg


def pack_of(asker, entry):
    want = "/.aos/parent" if entry.startswith("/.aos/parent/") else "/.aos/pack"
    try:
        ns = json.load(open(os.path.join(AOS, "procs", asker, "ns.json")))
    except (OSError, ValueError):
        return None, "no procs/%s/ns.json in the daemon" % asker
    real = None
    for e in ns:
        if e.get("type") == "bind" and e.get("dst") == want:
            real = e.get("real") or e.get("src")
    if not real:
        return None, "%s has no %s in its sky" % (asker, want)
    out = os.path.dirname(real.rstrip("/"))
    try:
        pj = json.load(open(os.path.join(out, "pack.json")))
    except (OSError, ValueError):
        return None, "%s (%s) is not a pack's aos folder (no pack.json next to it; a child pack's copy?)" % (want, real)
    if pj.get("inside"):
        return None, "the pack at %s is a child pack (made with --inside); this init does not start inside another proc" % want
    return (out, pj), None


def start(asker, argv, out, pj):
    with count_lock:
        count[0] += 1
        n = count[0]
    name = "%s.s%d" % (asker, n)
    cfg = {k: v for k, v in pj.items() if k not in ("description", "inside")}
    cfg["ns"] = list(cfg["ns"]) + [{"type": "bind", "src": EXEC_SRC, "dst": "/.aos/exec"}]
    cfg["env"] = dict(cfg.get("env", {}), KX_STARTED_BY=asker)
    cfg.update({"name": name, "argv": argv, "cwd": "/",
                "stdout": os.path.join(HOST_KOUT, name + ".out"), "stderr": os.path.join(HOST_KOUT, name + ".err")})
    evfd = os.open(os.path.join(AOS, "events"), os.O_RDONLY)
    try:
        err = ctl("start -json " + json.dumps(cfg, separators=(",", ":")))
        if err:
            log("start for %s refused by the daemon: %s" % (asker, err))
            return {"ok": False, "reason": "the daemon refused the start (the reason is in the init's log)"}
        pat = re.compile(r"^\d+ \S+ exit %s pid \d+ (code (\d+)|signal (\d+) )" % re.escape(name))
        buf, code = b"", None
        while code is None:
            b = os.read(evfd, 65536)
            if not b:
                break
            buf += b
            while b"\n" in buf and code is None:
                l, buf = buf.split(b"\n", 1)
                m = pat.match(l.decode("utf-8", "replace"))
                if m:
                    code = int(m.group(2)) if m.group(2) is not None else 128 + int(m.group(3))
    finally:
        os.close(evfd)
    res = {"ok": True, "name": name, "code": code, "asker": asker, "pack": out}
    for k in ("stdout", "stderr"):
        p = os.path.join(KOUT, name + (".out" if k == "stdout" else ".err"))
        try:
            res[k] = open(p, errors="replace").read()
            os.unlink(p)
        except OSError:
            res[k] = ""
    ctl("forget -k " + name)
    return res


def handle(conn):
    try:
        f = conn.makefile("rwb")
        asker, cg = asker_of(conn)
        line = f.readline(65536)
        try:
            req = json.loads(line)
            argv, entry = req["argv"], req.get("entry", "")
            ok = isinstance(argv, list) and argv and all(isinstance(a, str) for a in argv) and isinstance(entry, str)
        except Exception:
            ok = False
        if not asker:
            rep = {"ok": False, "reason": "who are you? (cgroup %s is not a proc of this daemon)" % cg}
        elif not ok:
            rep = {"ok": False, "reason": "bad request: one JSON line {\"argv\": [...], \"entry\": \"...\"}"}
        elif not argv[0].startswith("/"):
            rep = {"ok": False, "reason": "argv[0] must be an absolute path in the pack's sky"}
        else:
            pk, why = pack_of(asker, entry)
            rep = {"ok": False, "reason": why} if pk is None else start(asker, argv, pk[0], pk[1])
        log(json.dumps({"asker": asker, "cgroup": cg, "argv": req.get("argv") if ok else None,
                        "entry": req.get("entry") if ok else None, "ok": rep["ok"], "reason": rep.get("reason"),
                        "name": rep.get("name")}))
        f.write((json.dumps(rep) + "\n").encode())
        f.flush()
    except Exception as e:
        log("handler error: %r" % (e,))
    finally:
        conn.close()


def selftest():
    """run.py asks this init to run a command itself (checks D4, D5: aos-run --kernel /aos from inside the init): it drops
    /kreq/run-<N>.json ({"argv": [...]}) into the host folder behind /kreq; the result goes to /kout/run-<N>.out
    ({"rc", "stdout", "stderr"})."""
    import subprocess
    while True:
        for n in sorted(os.listdir("/kreq")):
            if not (n.startswith("run-") and n.endswith(".json")):
                continue
            p = os.path.join("/kreq", n)
            try:
                req = json.load(open(p))
                os.unlink(p)
                r = subprocess.run(req["argv"], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
                res = {"rc": r.returncode, "stdout": r.stdout, "stderr": r.stderr}
            except Exception as e:
                res = {"rc": None, "stdout": "", "stderr": repr(e)}
            tmp = os.path.join(KOUT, "." + n[:-5] + ".tmp")
            with open(tmp, "w") as f:
                json.dump(res, f)
            os.rename(tmp, os.path.join(KOUT, n[:-5] + ".out"))
        time.sleep(0.05)


def main():
    threading.Thread(target=selftest, daemon=True).start()
    try:
        os.unlink(SOCK)
    except FileNotFoundError:
        pass
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(SOCK)
    os.chmod(SOCK, 0o777)
    s.listen(16)
    log("kinit ready")
    while True:
        c, _ = s.accept()
        threading.Thread(target=handle, args=(c,), daemon=True).start()


if __name__ == "__main__":
    main()
