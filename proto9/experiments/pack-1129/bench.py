#!/usr/bin/env python3
"""bench: real numbers for the pack tool on this machine (build time, proc start through aos-daemon, file access in the merged view, memory and process count, user namespace depth, and a comparison with mini --kernels); writes results/bench.json and prints a table."""

import argparse
import ctypes
import fcntl
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import common as C  # noqa: E402

pk = C.pk
MINI = os.path.normpath(os.path.join(C.HERE, "..", "..", "mini-sandbox", "mini.py"))
AOS_HOME = os.path.normpath(os.path.join(C.HERE, "..", "..", "..", "proto8"))
NS_GET_PARENT = 0xB702
OUT = {"host": {}, "build": [], "start": {}, "access": [], "mem": {}, "userns": {}, "mini": {}, "notes": []}

LAT_C = r'''
// lat (pack-1129 copy of proto9/mini-sandbox/perf/lat.c logic): times stat, open+read+close, stat of a missing name.
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e9 + t.tv_nsec; }
static int cmp(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return x < y ? -1 : x > y; }
static int op(const char *mode, const char *p) {
  char buf[256]; struct stat st;
  if (!strcmp(mode, "stat") || !strcmp(mode, "miss")) return stat(p, &st);
  int fd = open(p, O_RDONLY); if (fd < 0) return -1;
  ssize_t r = read(fd, buf, sizeof buf); close(fd); return r < 0 ? -1 : 0;
}
int main(int argc, char **argv) {
  if (argc < 4) { fprintf(stderr, "usage: lat stat|open|miss N PATH...\n"); return 2; }
  const char *mode = argv[1]; int n = atoi(argv[2]); if (n < 1) return 2;
  double *v = malloc(sizeof(double) * n);
  for (int a = 3; a < argc; a++) {
    int bad = 0;
    for (int i = 0; i < 50; i++) op(mode, argv[a]);
    for (int i = 0; i < n; i++) { double t = now(); if (op(mode, argv[a])) bad++; v[i] = now() - t; }
    qsort(v, n, sizeof(double), cmp);
    printf("%s %s fail=%d median_us=%.3f p90_us=%.3f\n", mode, argv[a], bad, v[n / 2] / 1000, v[n * 9 / 10] / 1000);
  }
  free(v); return 0;
}
'''


def med(xs):
    return statistics.median(xs) if xs else None


def ms(x):
    return None if x is None else round(x * 1000, 2)


def mklayer(root, desc):
    os.makedirs(os.path.join(root, ".aos", "interfaces", "aos"), exist_ok=True)
    with open(os.path.join(root, ".aos", "description"), "w") as f:
        f.write(desc + "\n")
    open(os.path.join(root, ".aos", "interfaces", "aos", "layer"), "w").close()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def build(out, *argv):
    r = C.sh([sys.executable, C.PACK, "build", "-o", out] + list(argv))
    if r.returncode:
        raise RuntimeError("build failed: %s" % r.stderr)
    m = re.search(r"in ([\d.]+) ms", r.stdout)
    e = re.search(r"entries: (\d+)", r.stdout)
    w = re.search(r"winners: (\d+)", r.stdout)
    return {"internal_ms": float(m.group(1)), "entries": int(e.group(1)), "winners": int(w.group(1)), "stdout": r.stdout}


def lat_parse(out):
    res = {}
    for line in out.splitlines():
        m = re.match(r"(\w+) (\S+) fail=(\d+) median_us=([\d.]+) p90_us=([\d.]+)", line)
        if m:
            res[(m.group(1), m.group(2))] = {"fail": int(m.group(3)), "median_us": float(m.group(4)),
                                             "p90_us": float(m.group(5))}
    return res


def tree(pid):
    """pid and all its descendants (host view)."""
    kids = {}
    for p in os.listdir("/proc"):
        if not p.isdigit():
            continue
        try:
            st = open("/proc/%s/stat" % p).read()
            ppid = int(st[st.rindex(")") + 2:].split()[1])
        except (OSError, ValueError):
            continue
        kids.setdefault(ppid, []).append(int(p))
    out, todo = [], [pid]
    while todo:
        x = todo.pop()
        out.append(x)
        todo += kids.get(x, [])
    return out


def userns_depth(pid):
    try:
        fd = os.open("/proc/%d/ns/user" % pid, os.O_RDONLY)
    except OSError as e:
        return "error " + e.strerror
    n = 0
    try:
        while True:
            try:
                nfd = fcntl.ioctl(fd, NS_GET_PARENT)
            except OSError:
                return n
            os.close(fd)
            fd = nfd
            n += 1
    finally:
        os.close(fd)


def userns_room_here():
    """How many user namespaces can still be nested below this point (each level maps 0 to the level above)."""
    code = r'''
import os
n = 0
while True:
    uid, gid = os.geteuid(), os.getegid()
    try:
        os.unshare(os.CLONE_NEWUSER)
    except OSError as e:
        print(n, e.strerror); break
    open("/proc/self/setgroups", "w").write("deny")
    open("/proc/self/uid_map", "w").write("0 %d 1" % uid)
    open("/proc/self/gid_map", "w").write("0 %d 1" % gid)
    n += 1
'''
    r = C.sh([sys.executable, "-c", code])
    return r.stdout.strip()


class B:
    def __init__(self, d, tmp, lat_dir):
        self.d, self.tmp, self.lat_dir = d, tmp, lat_dir
        self.n = 0

    def run(self, out, argv, timeout=60, on_alive=None, extra_ns=None):
        self.n += 1
        pj = pk.load_pack(out)
        return pk.run_in(self.d, pj, argv, "b%d" % self.n, tmp=self.tmp, timeout=timeout, on_alive=on_alive,
                         extra_ns=extra_ns)


def bench_build(b, tmp, reps):
    base = os.path.join(tmp, "bl")
    for count in (1, 10, 100):
        roots = []
        for i in range(count):
            r = os.path.join(base, "%d-%d" % (count, i))
            mklayer(r, "bench layer %d of %d" % (i, count))
            for j in range(20):
                write(os.path.join(r, "usr/share/packbench/%d/f%02d" % (i, j)), "layer %d file %d\n" % (i, j))
            write(os.path.join(r, "usr/share/packbench/shared.txt"), "layer %d\n" % i)
            roots.append(r)
        for with_base in (False, True):
            out = os.path.join(tmp, "pb-%d-%d" % (count, with_base))
            argv = (["--base", "/"] if with_base else []) + roots
            walls, internal, info = [], [], None
            for _ in range(reps):
                t = time.monotonic()
                info = build(out, *argv)
                walls.append(time.monotonic() - t)
                internal.append(info["internal_ms"])
            starts = []
            for _ in range(reps if with_base else 0):  # without --base there is no /bin/true to run
                r = b.run(out, ["/bin/true"])
                starts.append(r["seconds"])
                if r["code"] != 0:
                    OUT["notes"].append("start of pb-%d-%d failed: %s %s" % (count, with_base, r["exit"], r["err"][-200:]))
            row = {"layers": count, "base": with_base, "n": reps, "build_wall_ms": ms(med(walls)),
                   "build_internal_ms": round(med(internal), 2), "entries": info["entries"], "winners": info["winners"],
                   "true_start_to_dead_ms": ms(med(starts)) if starts else None,
                   "overlay_or_descend": "descend" if "merged one level down" in info["stdout"] else "overlay/bind"}
            OUT["build"].append(row)
            print("build %3d layers base=%-5s wall %7.1f ms internal %7.1f ms entries %4d winners %3d true %6s ms  %s"
                  % (count, with_base, row["build_wall_ms"], row["build_internal_ms"], row["entries"], row["winners"],
                     row["true_start_to_dead_ms"], row["overlay_or_descend"]), flush=True)


def bench_start(b, tmp, reps, plain):
    alive, dead = [], []
    for _ in range(reps):
        r = b.run(plain, ["/bin/true"])
        alive.append(r["start_seconds"])
        dead.append(r["seconds"])
    echo = []
    for _ in range(reps):
        r = b.run(plain, ["/bin/echo", "x"])
        echo.append(r["seconds"])
    OUT["start"]["proc_true"] = {"n": reps, "ctl_start_returns_ms": ms(med(alive)), "start_to_dead_ms": ms(med(dead)),
                                 "min_ms": ms(min(dead)), "max_ms": ms(max(dead)),
                                 "echo_start_to_dead_ms": ms(med(echo))}
    ds = []
    for _ in range(5):
        t = time.monotonic()
        d2 = pk.Daemon(tmp=None)
        ready = time.monotonic() - t
        t2 = time.monotonic()
        d2.cleanup()
        ds.append((ready, time.monotonic() - t2))
    OUT["start"]["daemon"] = {"n": 5, "ready_ms": ms(med([x for x, _ in ds])), "stop_ms": ms(med([y for _, y in ds]))}
    cli = []
    for _ in range(min(reps, 10)):
        t = time.monotonic()
        r = C.sh([sys.executable, C.PACK, "run", plain, "--", "/bin/true"])
        cli.append(time.monotonic() - t)
    OUT["start"]["cli_pack_run_true"] = {"n": len(cli), "wall_ms": ms(med(cli)),
                                         "what": "python3 pack run: own daemon start + proc + stop + cleanup"}
    print("start: proc /bin/true start->dead %.2f ms (ctl returns %.2f ms), echo %.2f ms; daemon ready %.1f ms, stop %.1f "
          "ms; pack run CLI %.1f ms" % (OUT["start"]["proc_true"]["start_to_dead_ms"],
                                        OUT["start"]["proc_true"]["ctl_start_returns_ms"],
                                        OUT["start"]["proc_true"]["echo_start_to_dead_ms"],
                                        OUT["start"]["daemon"]["ready_ms"], OUT["start"]["daemon"]["stop_ms"],
                                        OUT["start"]["cli_pack_run_true"]["wall_ms"]), flush=True)


def raw_overlay_lat(lat, lowers, paths, n):
    """Reference outside aos-daemon: overlay with these lowers via mount(2) (one 4 KiB option string) in unshare -Urm."""
    code = r'''
import ctypes, os, sys
libc = ctypes.CDLL(None, use_errno=True)
lowers, mnt, lat, n = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
if libc.mount(b"overlay", mnt.encode(), b"overlay", 1, ("lowerdir=" + lowers).encode()) != 0:
    print("mount failed", os.strerror(ctypes.get_errno())); sys.exit(1)
for mode in ("open", "stat", "miss"):
    args = [lat, mode, n] + [mnt + p for p in sys.argv[5:]] if mode != "miss" else [lat, mode, n, mnt + "/nothere"]
    sys.stdout.flush(); os.spawnv(os.P_WAIT, lat, args)
'''
    mnt = os.path.join(os.path.dirname(lat), "rawmnt")
    os.makedirs(mnt, exist_ok=True)
    r = C.sh(["unshare", "-Urm", sys.executable, "-c", code, ":".join(lowers), mnt, lat, str(n)] + paths)
    return r.stdout.replace(mnt, "/b")


def bench_access(b, tmp, n, live):
    lat = os.path.join(b.lat_dir, "lat")
    short = tempfile.mkdtemp(prefix=C.MARK)  # /tmp/pk1129XXXXXXXX: short layer paths (they fit the old 255-byte lowerdir; Linux < 6.8 still needs that)
    try:
        roots = []
        for i in range(100):
            r = os.path.join(short, str(i))
            mklayer(r, "access layer %d" % i)
            os.makedirs(os.path.join(r, "b"))
            roots.append(r)
        write(os.path.join(roots[0], "b", "bottom.txt"), "bottom\n")
        for k in (2, 10, 100):
            write(os.path.join(roots[k - 1], "b", "top%d.txt" % k), "top of %d\n" % k)
        latns = ["--at", "/lat=" + b.lat_dir]

        def inside(out, paths, label, nn=n):
            script = "; ".join(["/lat/lat open %d %s" % (nn, " ".join(paths)), "/lat/lat stat %d %s" % (nn, " ".join(paths)),
                                "/lat/lat miss %d %s" % (nn, os.path.dirname(paths[0]) + "/nothere")])
            r = b.run(out, ["/bin/sh", "-c", script])
            if r["code"]:
                OUT["notes"].append("%s: %s %s" % (label, r["exit"], r["err"][-300:]))
            return lat_parse(r["out"])

        def host(paths, nn=n):
            out = ""
            for mode in ("open", "stat"):
                out += C.sh([lat, mode, str(nn)] + paths).stdout
            out += C.sh([lat, "miss", str(nn), os.path.dirname(paths[0]) + "/nothere"]).stdout
            return lat_parse(out)

        def add(case, res, where, path_map, nn=n):
            for (mode, p), v in res.items():
                OUT["access"].append(dict(case=case, where=where, mode=mode, file=path_map.get(p, p), n=nn, **v))

        # host direct on the layer files
        hp = [os.path.join(roots[0], "b", "bottom.txt"), os.path.join(roots[9], "b", "top10.txt")]
        add("host direct", host(hp), "host", {hp[0]: "bottom", hp[1]: "top", os.path.dirname(hp[0]) + "/nothere": "miss"})
        # plain bind: one layer
        out = os.path.join(tmp, "acc-bind")
        build(out, "--base", "/", roots[0], *latns)
        add("plain bind (1 layer)", inside(out, ["/b/bottom.txt"], "bind"), "pack proc",
            {"/b/bottom.txt": "bottom", "/b/nothere": "miss"})
        for k in (2, 10, 100):
            out = os.path.join(tmp, "acc-ov%d" % k)
            info = build(out, "--base", "/", *(roots[:k] + latns))
            pj = pk.load_pack(out)
            kind = [e["type"] for e in pj["ns"] if e["dst"] == "/b"]
            label = "overlay %d lowers" % k if kind == ["overlay"] else "%d layers (pack fell back to per-file binds, %d " \
                "entries)" % (k, info["entries"])
            add(label, inside(out, ["/b/top%d.txt" % k, "/b/bottom.txt"], label), "pack proc",
                {"/b/top%d.txt" % k: "top", "/b/bottom.txt": "bottom", "/b/nothere": "miss"})
            if k == 100:
                lowers = [os.path.join(r, "b") for r in reversed(roots)]
                res = lat_parse(raw_overlay_lat(lat, lowers, ["/top100.txt", "/bottom.txt"], n))
                add("overlay 100 lowers (raw mount(2) in unshare -Urm, not via aos-daemon)", res, "unshare",
                    {"/b/top100.txt": "top", "/b/bottom.txt": "bottom", "/b/nothere": "miss"})
        # FUSE via --at, and the live proc folder
        nf = max(200, n // 5)
        out = os.path.join(tmp, "acc-live")
        build(out, "--base", "/", "--at", "/live/fuse=" + live.mnt, "--at", "/live/proc=" + live.live, *latns)
        hp = [os.path.join(live.mnt, "counter"), os.path.join(live.mnt, "hello")]
        res = host(hp, nf)
        add("FUSE layer (host direct)", res, "host", {hp[0]: "counter", hp[1]: "hello", os.path.dirname(hp[0]) + "/nothere": "miss"}, nf)
        add("FUSE layer via --at", inside(out, ["/live/fuse/counter", "/live/fuse/hello"], "fuse", nf), "pack proc",
            {"/live/fuse/counter": "counter", "/live/fuse/hello": "hello", "/live/fuse/nothere": "miss"}, nf)
        hp = [os.path.join(live.live, "status")]
        add("live proc folder (host direct)", host(hp), "host", {hp[0]: "status", os.path.dirname(hp[0]) + "/nothere": "miss"})
        add("live proc folder via --at", inside(out, ["/live/proc/status"], "live"), "pack proc",
            {"/live/proc/status": "status", "/live/proc/nothere": "miss"})
        for case in dict.fromkeys(r["case"] for r in OUT["access"]):
            rows = [r for r in OUT["access"] if r["case"] == case]
            print("access %-62s %s" % (case, "  ".join("%s/%s %.2f" % (r["mode"], r["file"], r["median_us"])
                                                       for r in rows)), flush=True)
    finally:
        C.cleanup_tmp(short)


def bench_mem(b, plain):
    seen = {}

    def peek(d, name):
        time.sleep(0.3)
        host = re.search(r"host: (\d+)", d.read(name, "pid") or "")
        ppid = int(host.group(1)) if host else None
        all_ = tree(d.proc.pid)
        cgdir = d.cgroup_dir()
        in_scope = []
        for dp, _, fns in os.walk(cgdir):
            if "cgroup.procs" in fns:
                in_scope += [int(x) for x in open(os.path.join(dp, "cgroup.procs")).read().split()]
        seen.update({"starter_pid_rss_kb": C.rss_kb(d.proc.pid), "daemon_rss_kb": C.rss_kb(d.pid_host),
                     "proc_rss_kb": C.rss_kb(ppid) if ppid else None,
                     "tree_processes": len(all_), "tree": [C.cmdline(p)[:80] for p in all_],
                     "scope_processes": len(in_scope), "proc_userns_depth": userns_depth(ppid) if ppid else None,
                     "daemon_userns_depth": userns_depth(d.pid_host),
                     "scope_memory_current_kb": int(open(os.path.join(cgdir, "memory.current")).read()) // 1024})
        return seen

    b.run(plain, ["/bin/sleep", "1"], on_alive=peek)
    OUT["mem"]["pack"] = seen
    print("mem pack: daemon RSS %s kB, starter RSS %s kB, proc (sleep) RSS %s kB, processes in tree %d, in scope %d, "
          "scope memory.current %s kB" % (seen["daemon_rss_kb"], seen["starter_pid_rss_kb"], seen["proc_rss_kb"],
                                          seen["tree_processes"], seen["scope_processes"],
                                          seen["scope_memory_current_kb"]), flush=True)


def bench_mini(b, tmp, n, reps, lat_dir):
    mk = os.path.join(tmp, "mk", "t")
    os.makedirs(mk)
    with open(os.path.join(mk, "hider.json"), "w") as f:
        json.dump({"description": "mask kernel hiding what the hider layer hides", "program": "mask_kernel.py",
                   "config": {"paths": [{"path": "/etc/hostname", "how": "null"},
                                        {"path": "/usr/share/doc", "how": "tmpfs"}]}}, f)
    env = dict(os.environ, MINI_KERNELS_PATH=os.path.join(tmp, "mk"), AOS_HOME=AOS_HOME)
    mini = [sys.executable, MINI, "--no-auto-mask", "--kernels", "t/hider", "--"]
    r = subprocess.run([sys.executable, MINI, "--explain", "--kernels", "t/hider"], capture_output=True, text=True, env=env)
    m = re.search(r"user namespaces: (\d+) needed", r.stdout)
    OUT["mini"]["explain"] = r.stdout.strip()
    OUT["mini"]["userns_needed_by_explain"] = int(m.group(1)) if m else None
    # startup of true
    walls = []
    for _ in range(reps):
        t = time.monotonic()
        rr = subprocess.run(mini + ["true"], capture_output=True, text=True, env=env)
        walls.append(time.monotonic() - t)
        if rr.returncode:
            OUT["notes"].append("mini true failed: %s" % rr.stderr[-300:])
    OUT["mini"]["true_wall_ms"] = {"n": reps, "median": ms(med(walls))}
    hidepack = os.path.join(tmp, "mini-cmp")
    build(hidepack, "--base", "/", os.path.join(C.LAYERS, "hider"), "--at", "/lat=" + lat_dir)
    walls = []
    for _ in range(reps):
        t = time.monotonic()
        C.sh([sys.executable, C.PACK, "run", hidepack, "--", "/bin/true"])
        walls.append(time.monotonic() - t)
    OUT["mini"]["pack_run_cli_true_wall_ms"] = {"n": reps, "median": ms(med(walls))}
    walls = []
    for _ in range(reps):
        walls.append(b.run(hidepack, ["/bin/true"])["seconds"])
    OUT["mini"]["pack_proc_in_running_daemon_true_ms"] = {"n": reps, "median": ms(med(walls))}
    # same check: hidden really hidden in mini
    rr = subprocess.run(mini + ["sh", "-c", "printf '[%s]' \"$(cat /etc/hostname)\"; ls -A /usr/share/doc | wc -l"],
                        capture_output=True, text=True, env=env)
    OUT["mini"]["hidden_check"] = rr.stdout.strip()
    # open/read on the same files
    files = ["/usr/lib/os-release", "/etc/passwd"]
    lat = os.path.join(lat_dir, "lat")
    script = "%s open %d %s; %s stat %d %s" % (lat, n, " ".join(files), lat, n, " ".join(files))
    rr = subprocess.run(mini + ["sh", "-c", script], capture_output=True, text=True, env=env)
    OUT["mini"]["lat_mini"] = {"%s %s" % k: v for k, v in lat_parse(rr.stdout).items()}
    r2 = b.run(hidepack, ["/bin/sh", "-c", script.replace(lat, "/lat/lat")])
    OUT["mini"]["lat_pack"] = {"%s %s" % k: v for k, v in lat_parse(r2["out"]).items()}
    hostres = lat_parse(C.sh(["sh", "-c", script]).stdout)
    OUT["mini"]["lat_host"] = {"%s %s" % k: v for k, v in hostres.items()}
    pj = pk.load_pack(hidepack)
    OUT["mini"]["pack_entry_for"] = {f: [pk.entry_line(e) for e in pj["ns"] if e["dst"] == "/" + f.split("/")[1]]
                                     for f in files}
    # user namespace depth of the innermost process
    marker = "2.%d" % os.getpid()
    p = subprocess.Popen(mini + ["sleep", marker], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    depth = None
    try:
        for _ in range(200):
            pids = [int(x) for x in C.sh(["pgrep", "-u", str(os.getuid()), "-f", "^sleep %s$" % marker]).stdout.split()]
            if pids:
                depth = userns_depth(pids[0])
                OUT["mini"]["tree_processes"] = len(tree(p.pid))
                OUT["mini"]["tree_rss_kb"] = sum(C.rss_kb(x) or 0 for x in tree(p.pid))
                break
            time.sleep(0.02)
    finally:
        p.wait(10)
    OUT["mini"]["innermost_userns_depth"] = depth
    print("mini: true %.1f ms (pack run CLI %.1f ms, pack proc in a running daemon %.2f ms); userns needed (explain) %s, "
          "innermost depth %s; hidden check %r" % (OUT["mini"]["true_wall_ms"]["median"],
                                                   OUT["mini"]["pack_run_cli_true_wall_ms"]["median"],
                                                   OUT["mini"]["pack_proc_in_running_daemon_true_ms"]["median"],
                                                   OUT["mini"]["userns_needed_by_explain"], depth,
                                                   OUT["mini"]["hidden_check"]), flush=True)
    for k in OUT["mini"]["lat_host"]:
        print("  %-30s host %.2f us  mini %.2f us  pack %.2f us" % (
            k, OUT["mini"]["lat_host"][k]["median_us"], OUT["mini"]["lat_mini"].get(k, {}).get("median_us", -1),
            OUT["mini"]["lat_pack"].get(k, {}).get("median_us", -1)), flush=True)


def main():
    ap = argparse.ArgumentParser(description="pack-1129 benchmarks")
    ap.add_argument("--quick", action="store_true", help="fewer repeats")
    args = ap.parse_args()
    reps, n = (3, 500) if args.quick else (20, 5000)
    breps = 3 if args.quick else 5
    OUT["host"] = {"kernel": platform.release(), "cpu": next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo")
                                                             if l.startswith("model name")), "?"),
                   "cpus": os.cpu_count(), "python": platform.python_version(), "load1": os.getloadavg()[0],
                   "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "quick": args.quick}
    before = C.snapshot()
    tmp = C.mkdtemp("b")
    os.chmod(tmp, 0o755)
    live = C.Live(tmp)
    d = None
    t0 = time.monotonic()
    try:
        lat_dir = os.path.join(tmp, "latbin")
        os.mkdir(lat_dir)
        with open(os.path.join(lat_dir, "lat.c"), "w") as f:
            f.write(LAT_C)
        r = C.sh(["cc", "-O2", "-o", os.path.join(lat_dir, "lat"), os.path.join(lat_dir, "lat.c")])
        if r.returncode:
            raise RuntimeError(r.stderr)
        live.start()
        d = pk.Daemon(tmp=tmp)
        OUT["start"]["daemon_first"] = {"ready_ms": ms(d.start_seconds)}
        b = B(d, tmp, lat_dir)
        plain = os.path.join(tmp, "plain")
        build(plain, "--base", "/", os.path.join(C.LAYERS, "hello"))
        OUT["userns"]["host_room_measured"] = userns_room_here()
        bench_start(b, tmp, reps, plain)
        bench_build(b, tmp, breps)
        bench_access(b, tmp, n, live)
        bench_mem(b, plain)
        bench_mini(b, tmp, n, min(reps, 10), lat_dir)
        dp = OUT["mem"]["pack"].get("proc_userns_depth")
        OUT["userns"].update({"pack_proc_depth": dp, "daemon_depth": OUT["mem"]["pack"].get("daemon_userns_depth"),
                              "mini_innermost_depth": OUT["mini"].get("innermost_userns_depth"),
                              "wall": 33, "pack_proc_room": 33 - dp if isinstance(dp, int) else None})
        print("userns: host room measured %s; pack proc depth %s (room %s); mini innermost depth %s"
              % (OUT["userns"]["host_room_measured"], dp, OUT["userns"]["pack_proc_room"],
                 OUT["userns"]["mini_innermost_depth"]), flush=True)
    finally:
        if d is not None:
            d.stop()
        live.stop()
        C.cleanup_tmp(tmp)
    time.sleep(0.5)
    left = C.diff(before, C.snapshot())
    OUT["leftovers"] = left
    OUT["seconds"] = round(time.monotonic() - t0, 1)
    print("leftovers: %s; %.1f s" % (json.dumps(left) if left else "none", OUT["seconds"]))
    os.makedirs(os.path.join(C.HERE, "results"), exist_ok=True)
    with open(os.path.join(C.HERE, "results", "bench%s.json" % ("-quick" if args.quick else "")), "w") as f:
        json.dump(OUT, f, indent=1)
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
