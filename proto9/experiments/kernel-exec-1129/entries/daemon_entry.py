#!/usr/bin/python3
"""daemon_entry.py: a kernel entry that starts CMD as a proc through an aos-daemon's ctl, waits for it and passes back its exit code (root kernel, recipe redirect, and start -in for a live proc)."""
# Called as a kernel's .aos/kernel/exec (an executable copy, or argv[0] of a JSON argv array) by aos-exec:
#   daemon_entry.py [--in NAME] CMD [ARGS...]
# Which daemon: $AOS_CD/daemon (a symlink the root kernel keeps next to its entry), else $AOS_ROOT.
# Which sky (top level only): $AOS_KERNEL_RECIPE (a pack folder with pack.json), else $AOS_CD/../../sky.json (a ns list;
# $AOS_CD is the entry's folder K/.aos/kernel since 12-01).
# --in NAME: the daemon's "start -in NAME -json": the proc's sky is NAME's, its stdout goes to NAME's /tmp.
# Output of the proc is copied to our stdout/stderr after it ends; exit code = its code, 128+N for signal N,
# 125 when the daemon refused (the reason is printed). Timing: KEXEC_T_FILE=path appends "t_write_ns".

import errno
import json
import os
import random
import re
import shutil
import sys
import time

PROG = "daemon_entry"


def die(msg, code=125):
    sys.stderr.write("%s: error: %s\n" % (PROG, msg))
    sys.exit(code)


def daemon_dir():
    cd = os.environ.get("AOS_CD", "")
    d = os.path.join(cd, "daemon") if cd else ""
    if d and os.path.exists(os.path.join(d, "ctl")):
        return d
    r = os.environ.get("AOS_ROOT", "")
    if r and os.path.exists(os.path.join(r, "ctl")):
        return r
    die("no daemon: neither %s nor $AOS_ROOT (%s) has a ctl" % (d or "$AOS_CD/daemon", r or "unset"))


def top_sky():
    rec = os.environ.get("AOS_KERNEL_RECIPE", "")
    if rec:
        try:
            pj = json.load(open(os.path.join(rec, "pack.json")))
        except OSError as e:
            die("AOS_KERNEL_RECIPE=%s: %s" % (rec, e.strerror))
        cfg = {k: v for k, v in pj.items() if k not in ("description", "inside")}
        return cfg, "recipe " + os.path.normpath(rec)
    cd = os.environ.get("AOS_CD", "")
    p = os.path.join(cd, "..", "..", "sky.json")
    try:
        return {"ns": json.load(open(p))}, "sky " + os.path.normpath(p)
    except OSError:
        die("no sky: $AOS_KERNEL_RECIPE is unset and %s is missing" % os.path.normpath(p))


def find_cmd(c):
    if c.startswith("/"):
        return c
    for d in ("/usr/local/bin", "/usr/bin", "/bin"):
        if os.access(os.path.join(d, c), os.X_OK):
            return os.path.join(d, c)
    die("%s: not found in /usr/local/bin:/usr/bin:/bin (give an absolute path)" % c, 127)


class Events:
    def __init__(self, path):
        self.fd = os.open(path, os.O_RDONLY)
        self.buf = b""

    def lines(self):
        while True:
            while b"\n" in self.buf:
                l, self.buf = self.buf.split(b"\n", 1)
                yield l.decode("utf-8", "replace")
            b = os.read(self.fd, 65536)
            if not b:
                return
            self.buf += b


def ctl(d, line):
    fd = os.open(os.path.join(d, "ctl"), os.O_WRONLY)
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
                fd = os.open(os.path.join(d, "ctl"), os.O_WRONLY)
    except OSError as e:
        try:
            st = open(os.path.join(d, "status")).read()
            m = re.search(r"^aos_ctl_error: (.*)$", st, re.M)
            return "%s: %s" % (e.strerror, m.group(1) if m else "?")
        except OSError:
            return e.strerror
    finally:
        os.close(fd)


def main():
    args = sys.argv[1:]
    parent = None
    if args[:1] == ["--in"]:
        if len(args) < 2:
            die("--in needs a name")
        parent, args = args[1], args[2:]
    if not args:
        die("usage: %s [--in NAME] CMD [ARGS...]" % PROG, 2)
    d = daemon_dir()
    name = "kx-%d-%04x" % (os.getpid(), random.getrandbits(16))
    argv = [find_cmd(args[0])] + args[1:]
    tmp = None
    if parent is None:
        cfg, what = top_sky()
        tmp = os.path.join(os.environ.get("TMPDIR") or "/tmp", ".%s" % name)
        os.makedirs(tmp, mode=0o700)
        out, err = os.path.join(tmp, "out"), os.path.join(tmp, "err")
        read_out, read_err = out, err
        head = "start -json "
    else:
        cfg, what = {"ns": []}, "inside " + parent
        try:
            hp = re.search(r"host: (\d+)", open(os.path.join(d, "procs", parent, "pid")).read()).group(1)
        except (OSError, AttributeError):
            die("no running proc %s in %s" % (parent, d))
        out, err = "/tmp/.%s.out" % name, "/tmp/.%s.err" % name
        read_out, read_err = ("/proc/%s/root%s" % (hp, out)), ("/proc/%s/root%s" % (hp, err))
        head = "start -in %s -json " % parent
    cfg.update({"name": name, "argv": argv, "cwd": "/", "stdout": out, "stderr": err})
    if os.environ.get("KEXEC_SAY"):
        sys.stderr.write("%s: %s via %s (%s; AOS_CD %s; AOS_RUN_KERNEL %s)\n" % (
            PROG, name, d, what, os.environ.get("AOS_CD", "-"), os.environ.get("AOS_RUN_KERNEL", "-")))
    ev = Events(os.path.join(d, "events"))   # open first: "exit NAME" can not be missed
    tf = os.environ.get("KEXEC_T_FILE")
    if tf:
        with open(tf, "a") as f:
            f.write("t_write_ns %d\n" % time.monotonic_ns())
    e = ctl(d, head + json.dumps(cfg, separators=(",", ":")))
    if e:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
        die("the daemon refused: " + e)
    code = None
    pat = re.compile(r"^\d+ \S+ exit %s pid \d+ (code (\d+)|signal (\d+) )" % re.escape(name))
    for l in ev.lines():
        m = pat.match(l)
        if m:
            code = int(m.group(2)) if m.group(2) is not None else 128 + int(m.group(3))
            break
    os.close(ev.fd)
    for src, dst in ((read_out, sys.stdout), (read_err, sys.stderr)):
        try:
            with open(src, "rb") as f:
                dst.flush()
                dst.buffer.write(f.read())
                dst.flush()
        except OSError:
            pass
    ctl(d, "forget -k " + name)
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    else:
        for p in (read_out, read_err):
            try:
                os.unlink(p)
            except OSError:
                pass
    if code is None:
        die("the daemon's events ended before %s exited" % name)
    sys.exit(code)


if __name__ == "__main__":
    main()
