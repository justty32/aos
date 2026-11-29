#!/usr/bin/env python3
"""verify: checks four things the pack experiment had not verified -- a real FUSE file system (rofiles-fuse, sshfs) as a live and as a static layer, whether --cg io.max limits, hiding files under /proc, and a leftover check of its own pk1129v temp folders, mounts and processes."""

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import bench  # noqa: E402  (for LAT_C, the open/stat latency program)
import common as C  # noqa: E402

pk = C.pk
PACK = C.PACK
MARK = "pk1129v"  # this script's temp folders, FUSE names and helper processes all carry it
CG_ROOT = C.CG_ROOT
RESULTS = []
REC = {}
N_LAT = 2000

WATCH = r'''
import json, sys, time
p, want, limit, pause, step = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
def rd():
    try:
        with open(p) as f:
            return f.read()
    except OSError as e:
        return "ERR " + e.strerror
first = rd()
seen = [[time.monotonic(), first]]
end = time.monotonic() + limit
got = None
time.sleep(pause)
while time.monotonic() < end:
    c = rd()
    if c != seen[-1][1]:
        seen.append([time.monotonic(), c])
    if c == want:
        got = time.monotonic()
        break
    time.sleep(step)
print(json.dumps({"first": first, "seen": seen, "got": got}))
'''

PROBE = r'''
import json, os, subprocess
cmds = [("top -bn1", ["top", "-bn1"]), ("vmstat", ["vmstat"]), ("ps -e", ["ps", "-e"]), ("ps aux", ["ps", "aux"]),
        ("ps -o pid,lstart", ["ps", "-o", "pid,lstart"]), ("uptime", ["uptime"]), ("free -m", ["free", "-m"]),
        ("getconf _NPROCESSORS_ONLN", ["getconf", "_NPROCESSORS_ONLN"]), ("nproc", ["nproc"])]
res = {}
for name, argv in cmds:
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=10)
        res[name] = {"rc": r.returncode, "lines": len(r.stdout.splitlines()),
                     "err": (r.stderr.strip().splitlines() or [""])[0], "first": (r.stdout.splitlines() or [""])[0]}
        if name == "top -bn1":
            res[name]["has_load_line"] = "load average" in r.stdout
            res[name]["has_cpu_line"] = "%Cpu" in r.stdout
            res[name]["has_mem_line"] = "Mem" in r.stdout
    except FileNotFoundError:
        res[name] = {"rc": None, "err": "not installed"}
res["python os.getloadavg()"] = list(os.getloadavg())
res["python os.cpu_count()"] = os.cpu_count()
sizes = {}
for f in ("/proc/interrupts", "/proc/stat", "/proc/loadavg", "/proc/softirqs", "/proc/meminfo"):
    try:
        sizes[f] = len(open(f).read())
    except OSError as e:
        sizes[f] = "ERR " + e.strerror
res["sizes"] = sizes
try:
    open("/proc/stat", "w").write("x")
    res["write /proc/stat"] = "written"
except OSError as e:
    res["write /proc/stat"] = e.strerror
res["mounts"] = [l.split()[4] for l in open("/proc/self/mountinfo") if l.split()[4].startswith(("/proc/", "/dev/"))]
print(json.dumps(res))
'''


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, ("  -- " + str(detail)[:1200]) if detail and not ok else ""),
          flush=True)
    return ok


def info(msg):
    print("INFO " + msg, flush=True)


def sh(argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True, **kw)


def build(out, *argv):
    return sh([sys.executable, PACK, "build", "-o", out] + list(argv))


def must_build(out, *argv):
    r = build(out, *argv)
    if r.returncode:
        raise RuntimeError("build %s failed: %s %s" % (argv, r.stdout, r.stderr))
    return r


def mklayer(root, desc, at=None, hide=None):
    os.makedirs(os.path.join(root, ".aos", "interfaces", "aos"), exist_ok=True)
    open(os.path.join(root, ".aos", "description"), "w").write(desc + "\n")
    open(os.path.join(root, ".aos", "interfaces", "aos", "layer"), "w").close()
    if at:
        open(os.path.join(root, ".aos", "at"), "w").write(at + "\n")
    if hide:
        open(os.path.join(root, ".aos", "hide"), "w").write("".join(h + "\n" for h in hide))


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)


def lat_parse(out):
    return {(k[0], k[1]): v["median_us"] for k, v in bench.lat_parse(out).items()}


class Runner:
    n = 0

    def __init__(self, d, tmp):
        self.d, self.tmp = d, tmp

    def run(self, out, script=None, uid=None, on_alive=None, timeout=60, argv=None, keep=False):
        Runner.n += 1
        pj = pk.load_pack(out)
        if uid is not None:
            pj = dict(pj, uid=uid)
        name = "v%d" % Runner.n
        r = pk.run_in(self.d, pj, argv or ["/bin/sh", "-c", script], name, tmp=self.tmp, timeout=timeout,
                      on_alive=on_alive, keep=keep)
        r["name"] = name
        return r


# ------------------------------------------------------------------ 1. real FUSE file systems

def find_sftp_server():
    for p in ("/usr/lib/ssh/sftp-server", "/usr/lib/openssh/sftp-server", "/usr/libexec/openssh/sftp-server",
              "/usr/libexec/sftp-server"):
        if os.access(p, os.X_OK):
            return p
    return None


class Fuse:
    """rofiles-fuse or sshfs over a folder of ours, run in the foreground so we hold its PID."""

    def __init__(self, kind, tmp):
        self.kind, self.tmp = kind, tmp
        self.src = os.path.join(tmp, kind + "-src")
        self.mnt = os.path.join(tmp, kind + "-mnt")
        self.proc = None
        self.log = os.path.join(tmp, kind + ".log")

    def start(self):
        mklayer(self.src, "%s mirror of a host folder (verify)" % self.kind, at="/live/" + self.kind)
        write(os.path.join(self.src, "vdata", "f.txt"), "version 1\n")
        write(os.path.join(self.src, "vdata", "g.txt"), "version 1\n")
        write(os.path.join(self.src, "vdata", "l.txt"), "latency file\n")
        os.mkdir(self.mnt)
        if self.kind == "rofiles":
            argv = ["rofiles-fuse", self.src, self.mnt, "-f", "-o", "fsname=%srofiles" % MARK]
        else:
            server = find_sftp_server()
            if not server:
                raise RuntimeError("no sftp-server found")
            fake = os.path.join(self.tmp, "fake-ssh")
            # sshfs runs "<ssh_command> ... localhost -s sftp"; ignore all that and speak sftp on stdin/stdout.
            # -d puts our marker in the server's command line, so the leftover check sees it
            write(fake, "#!/bin/sh\nexec %s -d %s\n" % (server, self.src))
            os.chmod(fake, 0o755)
            argv = ["sshfs", "-f", "-o", "ssh_command=%s,fsname=%ssshfs" % (fake, MARK), "localhost:" + self.src,
                    self.mnt]
        self.argv = argv
        with open(self.log, "w") as lg:
            self.proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=lg, stderr=lg)
        t = time.monotonic() + 5
        while time.monotonic() < t:
            if pk.fs_type(self.mnt) == pk.FUSE_MAGIC and os.path.exists(os.path.join(self.mnt, ".aos", "description")):
                return self
            if self.proc.poll() is not None:
                break
            time.sleep(0.02)
        raise RuntimeError("%s did not come up: %s" % (self.kind, open(self.log).read()))

    def stop(self):
        if self.proc is None:
            return
        sh(["fusermount3", "-u", self.mnt])
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()  # our own Popen only
            self.proc.wait(5)
            sh(["fusermount3", "-u", "-z", self.mnt])
        REC.setdefault("fuse_exit", {})[self.kind] = self.proc.returncode
        self.proc = None


def watch(x, out, path_inside, host_file, old, new, uid=None, limit=25.0, pause=0.0, step=0.05):
    """Proc reads path_inside, the host rewrites host_file 0.3 s after start, the proc waits pause s, then reads every
    step s until it sees new."""
    write(host_file, old)
    stamp = {}

    def change(d, name):
        time.sleep(0.3)
        with open(host_file, "w") as f:  # in place, like an editor that does not rename
            f.write(new)
        stamp["t_write"] = time.monotonic()

    r = x.run(out, argv=["/usr/bin/python3", "/vtools/watch.py", path_inside, new, str(limit), str(pause), str(step)], uid=uid,
              on_alive=change, timeout=limit + 10)
    try:
        res = json.loads(r["out"].strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": r["out"] + r["err"]}
    tw = stamp.get("t_write")
    res["seen"] = [[round(t - tw, 3) if tw else None, c] for t, c in res["seen"]]
    res["delay_s"] = round(res["got"] - tw, 3) if res.get("got") and tw else None
    return res


def fuse_part(x, tmp, tools):
    out = {}
    for kind in ("rofiles", "sshfs"):
        print("--- 1. real FUSE: %s" % kind, flush=True)
        f = Fuse(kind, tmp)
        rec = out[kind] = {}
        try:
            f.start()
            rec["argv"] = f.argv
            live = "/live/" + kind
            # positional (static) is refused, with the --at hint and the .aos/at suggestion
            r = sh([PACK, "check", f.mnt])
            check("%s: pack check calls the mount live" % kind, r.returncode == 1 and "is live (fuse" in r.stdout, r.stdout)
            r = build(os.path.join(tmp, kind + "-pos"), "--base", "/", f.mnt)
            rec["positional_error"] = r.stderr.strip()
            check("%s: build refuses the mount given positionally, hints --at and .aos/at %s" % (kind, live),
                  r.returncode == 2 and "--at DST=" in r.stderr and "suggests %s" % live in r.stderr, r.stderr)
            # live via --at
            pat = os.path.join(tmp, kind + "-at")
            must_build(pat, "--base", "/", "--at", "%s=%s" % (live, f.mnt), "--at", "/vtools=" + tools)
            r = x.run(pat, "cat %s/vdata/f.txt; cat /.aos/layers/%s-mnt/description; grep ' %s ' /proc/self/mountinfo"
                      % (live, kind, live))
            rec["at_uid0"] = r["out"]
            check("%s --at, uid 0 proc: reads the file and the layer's .aos" % kind,
                  r["code"] == 0 and r["out"].startswith("version 1\n") and "%s mirror" % kind in r["out"], r)
            r = x.run(pat, "cat %s/vdata/f.txt 2>&1; ls %s 2>&1" % (live, live), uid=1)
            rec["at_uid1"] = r["out"].strip()
            check("%s --at, uid 1 proc: Permission denied (no allow_other)" % kind,
                  "Permission denied" in r["out"] and "version" not in r["out"], r)
            w = watch(x, pat, live + "/vdata/f.txt", os.path.join(f.src, "vdata", "f.txt"),
                      "version 1\n", "version 2, longer, changed on the host\n")
            rec["at_change"] = w
            check("%s --at: a change made on the host side shows up inside (%s s after the write)"
                  % (kind, w.get("delay_s")), w.get("got") is not None and w["first"] == "version 1\n", w)
            if len(w.get("seen", [])) > 2:
                info("%s --at: in between the proc read %s" % (kind, [c for _, c in w["seen"][1:-1]]))
            # the same, but the first read after the change comes 1.5 s later (past the kernel's 1 s attr_timeout)
            w = watch(x, pat, live + "/vdata/f.txt", os.path.join(f.src, "vdata", "f.txt"),
                      "version 1\n", "version 3, longer again, changed on the host\n", pause=1.5, step=0.5)
            rec["at_change_late"] = w
            check("%s --at, first look 1.5 s after the change: the full new content shows up (%s s after the write)"
                  % (kind, w.get("delay_s")), w.get("got") is not None, w)
            if len(w.get("seen", [])) > 2:
                info("%s --at, late look: before the full content the proc read %s"
                     % (kind, sorted(set(c for _, c in w["seen"][1:-1]))))
            # latency: host direct (the source folder, tmpfs), host through the mount, proc through --at
            lat = os.path.join(tools, "lat")
            hs = lat_parse(sh([lat, "open", str(N_LAT), os.path.join(f.src, "vdata", "l.txt"),
                               os.path.join(f.mnt, "vdata", "l.txt")]).stdout +
                           sh([lat, "stat", str(N_LAT), os.path.join(f.src, "vdata", "l.txt"),
                               os.path.join(f.mnt, "vdata", "l.txt")]).stdout)
            r = x.run(pat, "/vtools/lat open %d %s/vdata/l.txt; /vtools/lat stat %d %s/vdata/l.txt"
                      % (N_LAT, live, N_LAT, live))
            ins = lat_parse(r["out"])
            rec["lat_us"] = {
                "host_src_open": hs.get(("open", os.path.join(f.src, "vdata", "l.txt"))),
                "host_mnt_open": hs.get(("open", os.path.join(f.mnt, "vdata", "l.txt"))),
                "at_open": ins.get(("open", live + "/vdata/l.txt")),
                "host_src_stat": hs.get(("stat", os.path.join(f.src, "vdata", "l.txt"))),
                "host_mnt_stat": hs.get(("stat", os.path.join(f.mnt, "vdata", "l.txt"))),
                "at_stat": ins.get(("stat", live + "/vdata/l.txt")),
            }
            check("%s: open+read latency measured (N=%d)" % (kind, N_LAT),
                  all(v is not None for v in rec["lat_us"].values()), rec["lat_us"])
            # static overlay lower: the tool refuses it, so build with the plain source folder and swap in the mount
            other = os.path.join(tmp, kind + "-other")
            mklayer(other, "a plain layer under the %s mount (verify)" % kind)
            write(os.path.join(other, "vdata", "other.txt"), "from the plain layer\n")
            write(os.path.join(other, "vdata", "g.txt"), "plain layer's g, should be covered\n")
            pov = os.path.join(tmp, kind + "-ov")
            must_build(pov, "--base", "/", other, f.src, "--at", "/vtools=" + tools)
            pj = pk.load_pack(pov)
            n = 0
            for e in pj["ns"]:
                if e["type"] == "overlay" and e["dst"] == "/vdata":
                    e["lower"] = [os.path.join(f.mnt, "vdata") if lw == os.path.realpath(os.path.join(f.src, "vdata"))
                                  else lw for lw in e["lower"]]
                    n += 1
                    rec["overlay_entry"] = e
            open(os.path.join(pov, "pack.json"), "w").write(pk.json_pack(pj))
            check("%s: hand-made pack has /vdata as one overlay with the mount as the top lower" % kind,
                  n == 1 and rec["overlay_entry"]["lower"][0] == os.path.join(f.mnt, "vdata"), rec.get("overlay_entry"))
            write(os.path.join(f.src, "vdata", "g.txt"), "version 1\n")
            r = x.run(pov, "cat /vdata/g.txt /vdata/other.txt; grep ' /vdata ' /proc/self/mountinfo")
            rec["ov_uid0"] = r["out"]
            check("%s as a static overlay lower, uid 0 proc: mount's file on top, plain layer's file below" % kind,
                  r["code"] == 0 and r["out"].startswith("version 1\nfrom the plain layer\n") and "overlay" in r["out"], r)
            r = x.run(pov, "id -u; cat /vdata/g.txt 2>&1", uid=1)
            rec["ov_uid1"] = r["out"].strip()
            check("%s as a static overlay lower, uid 1 proc: CAN read (overlayfs reads lowers with the mounter's "
                  "credentials, so the FUSE no-allow_other check sees uid 0 of the daemon = 1000)" % kind,
                  "version 1" in r["out"], r)
            w = watch(x, pov, "/vdata/g.txt", os.path.join(f.src, "vdata", "g.txt"),
                      "version 1\n", "version 2, longer, changed on the host\n")
            rec["ov_change"] = w
            check("%s as an overlay lower: a host change shows up inside (%s s after the write)"
                  % (kind, w.get("delay_s")), w.get("got") is not None, w)
            if len(w.get("seen", [])) > 2:
                info("%s overlay: in between the proc read %s" % (kind, [c for _, c in w["seen"][1:-1]]))
            r = x.run(pov, "/vtools/lat open %d /vdata/l.txt; /vtools/lat stat %d /vdata/l.txt" % (N_LAT, N_LAT))
            ins = lat_parse(r["out"])
            rec["lat_us"]["ov_open"] = ins.get(("open", "/vdata/l.txt"))
            rec["lat_us"]["ov_stat"] = ins.get(("stat", "/vdata/l.txt"))
            info("%s latency (median us, N=%d): %s" % (kind, N_LAT, json.dumps(rec["lat_us"])))
        finally:
            f.stop()
        check("%s: unmounted with fusermount3 -u, the FUSE process exited" % kind,
              pk.fs_type(f.mnt) != pk.FUSE_MAGIC and REC.get("fuse_exit", {}).get(kind) is not None,
              REC.get("fuse_exit"))
    REC["fuse"] = out


# ------------------------------------------------------------------ 2. io.max

def whole_disk(path):
    st = os.stat(path)
    mm = "%d:%d" % (os.major(st.st_dev), os.minor(st.st_dev))
    sysdir = "/sys/dev/block/" + mm
    if os.path.exists(os.path.join(sysdir, "partition")):
        return open(os.path.join(sysdir, "..", "dev")).read().strip(), mm
    return mm, mm


def readf(p):
    try:
        return open(p).read().strip()
    except OSError as e:
        return "ERR " + e.strerror


def io_part(x, tmp, tools):
    print("--- 2. --cg io.max", flush=True)
    rec = REC["io"] = {}
    disk, part = whole_disk(os.path.expanduser("~"))
    rec["home_device"] = {"partition": part, "whole_disk": disk}
    rec["user_service_controllers"] = readf(os.path.join(CG_ROOT, "cgroup.controllers"))
    rec["user_service_subtree_control"] = readf(os.path.join(CG_ROOT, "cgroup.subtree_control"))
    rec["root_subtree_control"] = readf("/sys/fs/cgroup/cgroup.subtree_control")
    rec["root_controllers"] = readf("/sys/fs/cgroup/cgroup.controllers")
    dcg = x.d.cgroup_dir()
    rec["daemon_cgroup"] = dcg
    rec["daemon_cgroup_controllers"] = readf(os.path.join(dcg, "cgroup.controllers")) if dcg else None
    r = sh(["systemctl", "show", "user@%d.service" % os.getuid(), "-p", "Delegate", "-p", "DelegateControllers"])
    rec["systemd_user_service"] = r.stdout.strip()
    info("home on %s (whole disk %s); user@%d.service controllers: %s; daemon cgroup controllers: %s"
         % (part, disk, os.getuid(), rec["user_service_controllers"], rec["daemon_cgroup_controllers"]))
    out = os.path.join(tmp, "io")
    must_build(out, "--base", "/", "--cg", "io.max=%s rbps=1048576" % disk, "--at", "/vtools=" + tools)
    have_io = "io" in (rec["daemon_cgroup_controllers"] or "").split()
    procs_before = sorted(os.listdir(os.path.join(x.d.dir, "procs")))
    cg_before = sorted(glob.glob(os.path.join(dcg, "p-*"))) if dcg else []
    err = None
    try:
        r = x.run(out, "echo started", timeout=30)
        rec["run"] = {"exit": r["exit"], "out": r["out"]}
    except pk.PackError as e:
        err = str(e)
        rec["error"] = err
    if not have_io:
        check("io.max: start refused with CgroupLimitFailed ... (that controller is not delegated here)",
              err is not None and "CgroupLimitFailed io.max" in err and "not delegated" in err, err or rec.get("run"))
        info("io.max error: " + (err or "-"))
        time.sleep(0.2)
        procs_after = sorted(os.listdir(os.path.join(x.d.dir, "procs")))
        cg_after = sorted(glob.glob(os.path.join(dcg, "p-*"))) if dcg else []
        check("io.max refused: no procs/<name> entry and no p-* cgroup left in the daemon",
              procs_after == procs_before and cg_after == cg_before, (procs_before, procs_after, cg_before, cg_after))
        return
    # io is delegated (not the case on the home machine on 11-29): measure a direct read under 1 MiB/s
    home_tmp = tempfile.mkdtemp(prefix=MARK + "io-", dir=os.path.expanduser("~/.cache"))
    try:
        big = os.path.join(home_tmp, "big")
        sh(["dd", "if=/dev/urandom", "of=" + big, "bs=1M", "count=4", "oflag=direct"])
        out2 = os.path.join(tmp, "io2")
        must_build(out2, "--base", "/", "--cg", "io.max=%s rbps=1048576" % disk, "--at", "/io=" + home_tmp)
        t0 = time.monotonic()
        r = x.run(out2, "dd if=/io/big of=/dev/null bs=1M iflag=direct 2>&1", timeout=60)
        rec["dd"] = {"out": r["out"], "seconds": round(time.monotonic() - t0, 2)}
        check("io.max 1 MiB/s: reading 4 MiB with O_DIRECT takes >= 3 s", rec["dd"]["seconds"] >= 3, rec["dd"])
    finally:
        shutil.rmtree(home_tmp, ignore_errors=True)


# ------------------------------------------------------------------ 3. hiding files under /proc

def proc_part(x, tmp, tools):
    print("--- 3. hiding /proc/interrupts and /proc/stat", flush=True)
    rec = REC["proc_hide"] = {}
    layer = os.path.join(tmp, "prochide")
    mklayer(layer, "hides /proc/interrupts and /proc/stat (verify)",
            hide=["/proc/interrupts", "/proc/stat", "/proc/self", "/proc/nothere", "/dev/full"])
    hidden = os.path.join(tmp, "pp")
    r = must_build(hidden, "--base", "/", layer, "--at", "/vtools=" + tools)
    rec["build_stdout"] = r.stdout
    plain = os.path.join(tmp, "pn")
    must_build(plain, "--base", "/", "--at", "/vtools=" + tools)
    ns = pk.load_pack(hidden)["ns"]
    idx = {(e["type"], e["dst"]): i for i, e in enumerate(ns)}
    ip, idv = idx.get(("proc", "/proc")), idx.get(("dev", "/dev"))
    ii, ist, ifull = idx.get(("bind", "/proc/interrupts")), idx.get(("bind", "/proc/stat")), idx.get(("bind", "/dev/full"))
    check("build: /proc/interrupts, /proc/stat get a bind of the empty file, after the proc entry",
          None not in (ip, ii, ist) and ii > ip and ist > ip and ns[ii]["src"].endswith("/aos/hide-file"),
          (ip, ii, ist))
    check("build: /dev/full is hidden after the dev entry; /proc/self (symlink) skipped, /proc/nothere absent",
          None not in (idv, ifull) and ifull > idv and "/proc/self skipped-symlink" in r.stdout
          and "/proc/nothere absent" in r.stdout, r.stdout)
    host_sizes = {f: len(open(f).read()) for f in ("/proc/interrupts", "/proc/stat")}
    rec["host_sizes"] = host_sizes
    res = {}
    for tag, out in (("plain", plain), ("hidden", hidden)):
        r = x.run(out, argv=["/usr/bin/python3", "/vtools/probe.py"], keep=True)
        try:
            res[tag] = json.loads(r["out"].strip().splitlines()[-1])
        except (ValueError, IndexError):
            res[tag] = {"error": r["out"] + r["err"]}
        res[tag]["ns_check"] = (x.d.read(r["name"], "ns_check") or "").strip()
        res[tag]["start_exit"] = r["exit"]
        try:
            x.d.ctl("forget -k " + r["name"])
        except pk.PackError as e:
            info("forget: %s" % e)
        if tag == "hidden":
            hr = x.run(out, "head -c 4 /dev/full | wc -c; head -c 4 /dev/zero | wc -c")
            res[tag]["dev_full_zero_bytes"] = hr["out"].split()
    rec["probe"] = res
    h, p = res["hidden"], res["plain"]
    check("daemon accepts binds over procfs files: the proc started, mountinfo has /proc/interrupts and /proc/stat, "
          "ns_check %s" % h.get("ns_check"),
          h.get("start_exit") == "code 0" and "/proc/interrupts" in h.get("mounts", []) and "/proc/stat" in h.get("mounts", []),
          h)
    check("inside: /proc/interrupts and /proc/stat read empty (host: %d, %d bytes)"
          % (host_sizes["/proc/interrupts"], host_sizes["/proc/stat"]),
          h.get("sizes", {}).get("/proc/interrupts") == 0 and h.get("sizes", {}).get("/proc/stat") == 0
          and p.get("sizes", {}).get("/proc/stat", 0) > 0, h.get("sizes"))
    check("inside: writing /proc/stat fails (%s)" % h.get("write /proc/stat"),
          h.get("write /proc/stat") in ("Read-only file system", "Permission denied"), h.get("write /proc/stat"))
    check("inside: /dev/full reads 0 bytes when hidden, /dev/zero still 4",
          h.get("dev_full_zero_bytes") == ["0", "4"], h.get("dev_full_zero_bytes"))
    broke = []
    for k in [c for c in p if isinstance(p[c], dict) and "rc" in p[c]]:
        a, b = p[k], h.get(k, {})
        if a.get("rc") != b.get("rc") or a.get("err") != b.get("err") or a.get("lines") != b.get("lines"):
            broke.append(k)
            info("with /proc/stat hidden, %-26s rc %s -> %s, lines %s -> %s, stderr %r"
                 % (k, a.get("rc"), b.get("rc"), a.get("lines"), b.get("lines"), b.get("err")))
    t = h.get("top -bn1", {})
    info("top -bn1 summary lines with /proc/stat hidden: load %s, %%Cpu %s, Mem %s (plain: %s, %s, %s)"
         % (t.get("has_load_line"), t.get("has_cpu_line"), t.get("has_mem_line"),
            p.get("top -bn1", {}).get("has_load_line"), p.get("top -bn1", {}).get("has_cpu_line"),
            p.get("top -bn1", {}).get("has_mem_line")))
    info("unchanged: python os.getloadavg() %s, os.cpu_count() %s, /proc/loadavg %s bytes, /proc/softirqs %s bytes"
         % (h.get("python os.getloadavg()"), h.get("python os.cpu_count()"), h.get("sizes", {}).get("/proc/loadavg"),
            h.get("sizes", {}).get("/proc/softirqs")))
    rec["changed"] = broke
    check("recorded what changes when /proc/stat is hidden (%s)" % ", ".join(broke or ["nothing"]), True)


# ------------------------------------------------------------------ leftovers

def snapshot():
    me = {os.getpid(), os.getppid()}
    r = sh(["pgrep", "-u", str(os.getuid()), "-f", MARK])
    procs = []
    for pid in (int(p) for p in r.stdout.split()):
        if pid in me:
            continue
        cmd = C.cmdline(pid)
        if cmd != "?" and "pgrep" not in cmd:
            procs.append("%d %s" % (pid, cmd[:200]))
    mounts = [l.strip() for l in open("/proc/self/mountinfo") if MARK in l]
    tmps = sorted(glob.glob(os.path.join(tempfile.gettempdir(), MARK + "*")) +
                  glob.glob(os.path.join(os.path.expanduser("~/.cache"), MARK + "*")))
    return {"procs": procs, "mounts": mounts, "tmps": tmps}


def main():
    t0 = time.monotonic()
    before = snapshot()
    print("leftover snapshot before: %s" % json.dumps({k: len(v) for k, v in before.items()}), flush=True)
    REC["host"] = {"uname": os.uname().release, "uid": os.getuid(), "gid": os.getgid()}
    tmp = tempfile.mkdtemp(prefix=MARK + "-")
    os.chmod(tmp, 0o755)  # uid 1 procs: their stdout files live in here
    d = None
    daemon_pid = None
    try:
        tools = os.path.join(tmp, "tools")
        os.mkdir(tools)
        write(os.path.join(tools, "lat.c"), bench.LAT_C)
        r = sh(["cc", "-O2", "-o", os.path.join(tools, "lat"), os.path.join(tools, "lat.c")])
        if r.returncode:
            raise RuntimeError("cc lat: " + r.stderr)
        write(os.path.join(tools, "watch.py"), WATCH)
        write(os.path.join(tools, "probe.py"), PROBE)
        os.mkdir(os.path.join(tmp, "daemon"))
        d = pk.Daemon(tmp=os.path.join(tmp, "daemon"))
        daemon_pid = d.proc.pid
        REC["daemon"] = {"pid": daemon_pid, "cgroup": d.cgroup_dir()}
        x = Runner(d, tmp)
        for part in (fuse_part, io_part, proc_part):
            try:
                part(x, tmp, tools)
            except Exception as e:  # report and go on to the next part
                import traceback
                traceback.print_exc()
                check("%s: no exception" % part.__name__, False, repr(e))
    finally:
        if d is not None:
            REC["daemon"]["exit"] = d.stop()
        shutil.rmtree(tmp, ignore_errors=True)
    time.sleep(0.5)  # systemd collects the scope
    after = snapshot()
    left = {k: [v for v in after[k] if v not in before[k]] for k in after}
    left = {k: v for k, v in left.items() if v}
    scope = glob.glob(os.path.join(CG_ROOT, "*", "aos-daemon-%s.scope" % daemon_pid)) if daemon_pid else []
    print("leftover snapshot after: %s" % json.dumps({k: len(v) for k, v in after.items()}), flush=True)
    check("leftovers: no pk1129v processes, mounts or temp folders; our daemon's scope aos-daemon-%s gone" % daemon_pid,
          not left and not scope, json.dumps({"left": left, "scope": scope}))
    REC["leftovers"] = {"before": before, "after": after, "scope_left": scope}
    with open(os.path.join(HERE, "result.json"), "w") as f:
        json.dump({"results": [{"name": n, "ok": ok} for n, ok in RESULTS], "record": REC,
                   "seconds": round(time.monotonic() - t0, 1)}, f, indent=1, ensure_ascii=False)
        f.write("\n")
    bad = [n for n, ok in RESULTS if not ok]
    print("%d checks, %d failed, %.1f s" % (len(RESULTS), len(bad), time.monotonic() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
