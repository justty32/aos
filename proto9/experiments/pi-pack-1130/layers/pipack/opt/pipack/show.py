#!/usr/bin/python3
"""show.py: print what this process sees as one JSON line (pid, parent chain, cgroup, cwd, env, stdin, tty, the files
pi wrote in /work and /tmp, namespaces); run once as pi's child and once through /.aos/kernel/exec to compare.
  show.py            full JSON
  show.py --short    a few lines for a human (cgroup, parent chain), for the model-facing tests"""

import json
import os
import stat
import sys


def read(p, n=4096):
    try:
        with open(p, "rb") as f:
            return f.read(n).decode("utf-8", "replace")
    except OSError as e:
        return "ERR %s" % (e.strerror or e)


def chain():
    """pid, comm and argv[0] of this process and each parent up to pid 1 (as /proc here shows them)"""
    out, pid = [], os.getpid()
    for _ in range(20):
        st = read("/proc/%d/stat" % pid)
        if st.startswith("ERR"):
            out.append({"pid": pid, "err": st})
            break
        comm = st[st.index("(") + 1:st.rindex(")")]
        ppid = int(st[st.rindex(")") + 2:].split()[1])
        argv = read("/proc/%d/cmdline" % pid).split("\0")
        out.append({"pid": pid, "comm": comm, "argv0": argv[0], "argv1": argv[1] if len(argv) > 1 else ""})
        if ppid == 0:
            break
        pid = ppid
    return out


def fd0():
    try:
        st = os.fstat(0)
    except OSError as e:
        return "closed (%s)" % e.strerror
    kind = ("fifo" if stat.S_ISFIFO(st.st_mode) else "chr" if stat.S_ISCHR(st.st_mode) else "sock"
            if stat.S_ISSOCK(st.st_mode) else "reg" if stat.S_ISREG(st.st_mode) else "other")
    try:
        link = os.readlink("/proc/self/fd/0")
    except OSError:
        link = "?"
    return "%s %s" % (kind, link)


def facts():
    try:
        cwd = os.getcwd()
    except OSError as e:
        cwd = "ERR " + e.strerror
    seen = {}
    for p in ("/work/from-pi.txt", "/tmp/from-pi.txt", "/home/from-pi.txt", "/out/from-pi.txt"):
        seen[p] = read(p, 200).strip()
    return {
        "pid": os.getpid(), "ppid": os.getppid(), "pgid": os.getpgid(0), "sid": os.getsid(0),
        "chain": chain(), "cgroup": read("/proc/self/cgroup").strip(), "cwd": cwd, "uid": os.getuid(),
        "env": dict(os.environ), "stdin": fd0(), "isatty": [os.isatty(i) for i in (0, 1, 2)],
        "ns": {n: (os.readlink("/proc/self/ns/" + n) if os.path.exists("/proc/self/ns/" + n) else None)
               for n in ("pid", "mnt", "net", "ipc", "uts", "cgroup")},
        "seen": seen, "tmp_list": sorted(os.listdir("/tmp")) if os.path.isdir("/tmp") else None,
        "root_list": sorted(os.listdir("/")),
        "aos_exec": os.path.exists("/.aos/kernel/exec"), "aosreq": os.path.exists("/aosreq/sock"),
        "llm": os.path.exists("/llm") or os.path.exists("/llmfake"),
    }


def main():
    f = facts()
    if sys.argv[1:] == ["--short"]:
        print("cgroup: " + f["cgroup"])
        print("pid %d, parent chain: %s" % (f["pid"], " <- ".join("%d %s" % (c["pid"], c.get("comm", "?"))
                                                               for c in f["chain"])))
        print("cwd: %s; PI_MODEL in env: %s" % (f["cwd"], "PI_MODEL" in f["env"]))
        return
    print(json.dumps(f))


if __name__ == "__main__":
    main()
