"""common: shared helpers of test.py and bench.py (load the pack tool, start and stop the FUSE and live-proc layers, the leftover check)."""

import glob
import importlib.machinery
import importlib.util
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
LAYERS = os.path.join(HERE, "layers")
PACK = os.path.join(HERE, "pack")
MARK = "pk1129"  # every temp folder starts with this; processes started here carry it in their argv
CG_ROOT = "/sys/fs/cgroup/user.slice/user-%d.slice/user@%d.service" % (os.getuid(), os.getuid())


def load_pack():
    loader = importlib.machinery.SourceFileLoader("packtool", PACK)
    spec = importlib.util.spec_from_loader("packtool", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


pk = load_pack()


def sh(argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True, **kw)


def mkdtemp(tag):
    return tempfile.mkdtemp(prefix=MARK + tag + "-")


# ------------------------------------------------------------------ live layers

class Live:
    """The FUSE layer and the live-proc layer, started here and always cleaned up."""

    def __init__(self, tmp):
        self.tmp = tmp
        self.fuse_bin = os.path.join(tmp, "fuselayer")
        self.mnt = os.path.join(tmp, "fusemnt")
        self.live = os.path.join(tmp, "liveproc")
        self.fuse = None
        self.lp = None

    def start(self):
        r = sh(["sh", "-c", "cc -O2 -Wall -o %s %s $(pkg-config --cflags --libs fuse3)"
                % (self.fuse_bin, os.path.join(LAYERS, "fuselayer.c"))])
        if r.returncode:
            raise RuntimeError("building fuselayer failed: " + r.stderr)
        os.mkdir(self.mnt)
        os.mkdir(self.live)
        self.fuse = subprocess.Popen([self.fuse_bin, self.mnt, "-f", "-o", "fsname=pk1129fuse,subtype=pk1129"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.lp = subprocess.Popen([sys.executable, os.path.join(LAYERS, "liveproc.py"), self.live],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        t = time.monotonic() + 5
        while time.monotonic() < t:
            if os.path.exists(os.path.join(self.mnt, ".aos", "interfaces", "aos", "description")) and \
                    os.path.exists(os.path.join(self.live, "status")) and os.path.exists(os.path.join(self.live, "sock")):
                return self
            time.sleep(0.02)
        raise RuntimeError("live layers did not come up")

    def stop(self):
        if self.fuse is not None:
            sh(["fusermount3", "-u", self.mnt])
            try:
                self.fuse.wait(5)
            except subprocess.TimeoutExpired:
                self.fuse.kill()
                self.fuse.wait(5)
                sh(["fusermount3", "-u", "-z", self.mnt])
            self.fuse = None
        if self.lp is not None:
            self.lp.send_signal(signal.SIGTERM)
            try:
                self.lp.wait(5)
            except subprocess.TimeoutExpired:
                self.lp.kill()
                self.lp.wait(5)
            self.lp = None


# ------------------------------------------------------------------ leftovers

def snapshot(exclude_pids=()):
    """What is around now that this experiment could leave: processes with the marker, mounts with the marker or
    our fuse name, aos-daemon scopes, temp folders with the marker."""
    me = {os.getpid(), os.getppid()} | set(exclude_pids)
    r = sh(["pgrep", "-u", str(os.getuid()), "-f", MARK])
    procs = sorted(int(p) for p in r.stdout.split() if int(p) not in me)
    procs = [p for p in procs if _alive_not_self(p)]
    mounts = [l.strip() for l in open("/proc/self/mountinfo") if MARK in l or "pk1129" in l]
    scopes = sorted(glob.glob(os.path.join(CG_ROOT, "*", "aos-daemon-*.scope")))
    tmps = sorted(glob.glob(os.path.join(tempfile.gettempdir(), MARK + "*")))
    return {"procs": procs, "mounts": mounts, "scopes": scopes, "tmps": tmps}


def _alive_not_self(pid):
    try:
        cmd = open("/proc/%d/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode(errors="replace")
    except OSError:
        return False
    return "pgrep" not in cmd and "snapshot" not in cmd


def diff(before, after):
    out = {}
    for k in before:
        new = [x for x in after[k] if x not in before[k]]
        if new:
            out[k] = new
    return out


def cmdline(pid):
    try:
        return open("/proc/%d/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode(errors="replace").strip()
    except OSError:
        return "?"


def rss_kb(pid):
    try:
        m = re.search(r"VmRSS:\s+(\d+)", open("/proc/%d/status" % pid).read())
        return int(m.group(1)) if m else None
    except OSError:
        return None


def cleanup_tmp(path):
    if path and os.path.isdir(path):
        shutil.rmtree(path, ignore_errors=True)
