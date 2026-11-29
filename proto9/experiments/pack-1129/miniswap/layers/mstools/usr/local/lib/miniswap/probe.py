#!/usr/bin/env python3
"""probe: print one JSON object saying what this process sees (who, where, which files, limits, declarations).

  probe.py [--repo PATH] [--marker PATH] [--uid N] [--limits]

--repo: a path on the machine (is the repo visible?); --marker: a file in the machine's /tmp (is that /tmp shared?);
--uid: your uid on the machine (for /run/user/<uid>); --limits: also try the pids and memory limits (forks until it
fails, at most 300; a child that fills 600 MB).
"""

import json
import os
import signal
import socket
import sys

DECL = os.path.join(".aos", "interfaces", "aos")


def ls(p):
    try:
        return sorted(os.listdir(p))
    except OSError as e:
        return "error: " + (e.strerror or str(e))


def read(p, n=400):
    try:
        with open(p) as f:
            return f.read(n).strip()
    except OSError as e:
        return "error: " + (e.strerror or str(e))


def writable(p):
    """Really try (os.access says yes for root on a read-only mount): make and remove a file there."""
    if not os.path.isdir(p):
        return None
    t = os.path.join(p, ".pk1129m-probe-%d" % os.getpid())
    try:
        open(t, "w").close()
        os.unlink(t)
        return True
    except OSError:
        return False


def try_pids(cap=300):
    r, w = os.pipe()
    kids, err = [], None
    for _ in range(cap):
        try:
            pid = os.fork()
        except OSError as e:
            err = e.strerror
            break
        if pid == 0:
            os.close(w)
            try:
                os.read(r, 1)
            finally:
                os._exit(0)
        kids.append(pid)
    os.close(w)
    os.close(r)
    for k in kids:
        os.waitpid(k, 0)
    return {"forks_ok": len(kids), "then": err or "cap reached"}


def try_mem(mb=600):
    pid = os.fork()
    if pid == 0:
        try:
            b = b"\x01" * (mb << 20)
            os._exit(0 if len(b) else 1)
        except MemoryError:
            os._exit(3)
    _, st = os.waitpid(pid, 0)
    if os.WIFSIGNALED(st):
        return "killed by signal %d" % os.WTERMSIG(st)
    return "exit %d" % os.WEXITSTATUS(st)


def main(argv):
    a = {}
    i = 0
    while i < len(argv):
        if argv[i] in ("--repo", "--marker", "--uid"):
            a[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            a[argv[i][2:]] = True
            i += 1
    env = os.environ.get("AOS_ENV")
    out = {
        "uid": os.getuid(),
        "uid_map": " ".join(read("/proc/self/uid_map").split()),
        "cwd": os.getcwd(),
        "cwd_writable": writable(os.getcwd()),
        "HOME": os.environ.get("HOME"),
        "home_writable": writable(os.environ.get("HOME") or "/nonexistent"),
        "env_keys": sorted(os.environ),
        "root_top": ls("/"),
        "root_writable": writable("/"),
        "tmp_writable": writable("/tmp"),
        "run": "absent" if not os.path.exists("/run") else "%d entries" % len(ls("/run")),
        "dbus_system_socket": os.path.exists("/run/dbus/system_bus_socket"),
        "home_folder": os.path.isdir("/home"),
        "sys": os.path.isdir("/sys"),
        "dev_entries": len(ls("/dev")) if os.path.isdir("/dev") else 0,
        "procs_visible": len([p for p in ls("/proc") if p.isdigit()]) if os.path.isdir("/proc") else 0,
        "hostname": socket.gethostname(),
        "net_ifaces": [l.split(":")[0].strip() for l in read("/proc/net/dev", 4000).splitlines()[2:]],
        "cgroup_line": read("/proc/self/cgroup"),
        "sys_memory_max": read("/sys/fs/cgroup/memory.max"),
        "AOS_ENV": env,
        "aos_env_top": ls(os.path.join(env, ".aos")) if env else None,
        "aos_env_kinds": ls(os.path.join(env, DECL)) if env else None,
        "slash_aos": ls("/.aos"),
        "declared_cgroup": {k: read(os.path.join(env, DECL, "cgroup", k)) for k in ("cpu", "mem", "pids")} if env and
        os.path.isdir(os.path.join(env, DECL, "cgroup")) else None,
        "declared_mask": read(os.path.join(env, DECL, "mask", "paths")) if env and os.path.isdir(
            os.path.join(env, DECL, "mask")) else None,
    }
    if a.get("uid"):
        ru = "/run/user/%s" % a["uid"]
        out["run_user"] = "absent" if not os.path.exists(ru) else "%d entries" % len(ls(ru))
    if a.get("repo"):
        out["repo_visible"] = os.path.exists(a["repo"])
    if a.get("marker"):
        out["host_tmp_marker_visible"] = os.path.exists(a["marker"])
    if env:
        p = read(os.path.join(env, DECL, "llm", "path"))
        out["llm_decl_path"] = p
        out["llm_decl_path_exists"] = os.path.exists(p) if not p.startswith("error") else False
    if a.get("limits"):
        out["pids_try"] = try_pids()
        out["mem_600m"] = try_mem()
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
