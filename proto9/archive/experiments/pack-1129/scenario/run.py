#!/usr/bin/env python3
"""run.py: the end-to-end scenario (tool covered three times, two packs' limits and masks, two helpers, three folders, a basket, a watcher, an agent), with PASS/FAIL lines, numbers and a leftover check. Two modes:

  --mode agent-init (default): the agent is init of its aos-daemon and writes ctl itself.
  --mode small-init: a small init (layers/sinit/opt/sinit/sinit.py) is the daemon's init; the agent is an ordinary proc
      that asks the init on its request socket; then a malicious agent (evil.py) attacks the same init.

Everything this makes lives in one pk1129s- temp folder, the llm kernel's scope pk1129s-llm-<PID>.scope and the private
aos-daemon (its scope aos-daemon-*.scope; only the one it started is checked). Results: results/run.json, run.txt
(agent-init) or results/run-small-init.json, .txt (small-init).

  python3 run.py [--mode agent-init|small-init] [--poll 0.2] [--think 1.5] [--n 20] [--n-launch 200] [--keep]
"""

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
EXP = os.path.dirname(HERE)
REPO = os.path.normpath(os.path.join(EXP, "..", "..", ".."))
PACK = os.path.join(EXP, "pack")
LAYERS = os.path.join(HERE, "layers")
DROP_SRC = os.path.join(HERE, "drop.c")
DROP_BIN = os.path.join(LAYERS, "c", "usr", "local", "libexec", "scn", "drop")
LIVEPROC = os.path.join(EXP, "layers", "liveproc.py")
MSTOOLS = os.path.join(EXP, "miniswap", "layers", "mstools")
LLMK = os.path.join(REPO, "proto9", "mini-sandbox", "llm_kernel.py")
DAEMON_BIN = os.environ.get("AOS_DAEMON_BIN") or os.path.join(REPO, "proto9", "cpp", "aos-daemon", "build", "bin",
                                                               "aos-daemon")
RESULTS = os.path.join(HERE, "results")
MARK = "pk1129s"
UID = os.getuid()
USER_CG = "/sys/fs/cgroup/user.slice/user-%d.slice/user@%d.service" % (UID, UID)

IDLE_S = 3           # small-init: the init closes a connection idle this long (default 10; shorter so the test is quick)
CONN_S = 5           # small-init: a connection lives at most this long (default 60; short so a client crosses it)
EVIL_TESTS = 42      # small-init: attempts evil.py makes (each one PASS / FAIL line)

results = []
log_lines = []


def say(s=""):
    print(s, flush=True)
    log_lines.append(s)


def check(name, ok, detail=""):
    results.append({"name": name, "ok": bool(ok), "detail": detail})
    say("%s %s%s" % ("PASS" if ok else "FAIL", name, (": " + detail) if detail else ""))
    return ok


def sh(argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True, **kw)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ------------------------------------------------------------------ leftovers (only ours)

def ancestors():
    out, p = set(), os.getpid()
    while p > 1:
        out.add(p)
        try:
            p = int(re.search(r"^PPid:\s+(\d+)", open("/proc/%d/status" % p).read(), re.M).group(1))
        except (OSError, AttributeError):
            break
    return out


def snapshot(daemon_cg=None):
    me = ancestors()
    procs = []
    for p in sh(["pgrep", "-u", str(UID), "-f", MARK]).stdout.split():
        p = int(p)
        if p in me:
            continue
        try:
            cmd = open("/proc/%d/cmdline" % p, "rb").read().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            continue
        if "pgrep" not in cmd:
            procs.append(p)
    scopes = sorted(glob.glob(os.path.join(USER_CG, "*", MARK + "-*.scope")))
    if daemon_cg and os.path.isdir(daemon_cg):
        scopes.append(daemon_cg)
    return {"procs": sorted(procs), "mounts": [l.strip() for l in open("/proc/self/mountinfo") if MARK in l],
            "scopes": scopes, "tmps": sorted(glob.glob(os.path.join(tempfile.gettempdir(), MARK + "*")))}


# ------------------------------------------------------------------ the llm kernel (as in miniswap/run.py)

class LLM:
    """mini's llm_kernel.py, unchanged, in its own systemd scope, wrapped around a long sleep (it only runs as a wrapper);
    its folder (sock, status, .aos) is bound into the agent's pack at /llm."""

    def __init__(self, tmp, cfg):
        self.cfg = cfg
        self.run = os.path.join(tmp, "llm")
        self.root = os.path.join(self.run, "0-root")
        os.makedirs(os.path.join(self.root, ".aos"))
        open(os.path.join(self.root, ".aos", "kernels"), "w").close()
        self.unit = "%s-llm-%d.scope" % (MARK, os.getpid())
        self.p = None

    def start(self):
        self.err = os.path.join(self.run, "kernel.err")
        argv = ["systemd-run", "--user", "--scope", "--quiet", "--collect", "--unit", self.unit, "-p", "Delegate=yes",
                "--", sys.executable, "-I", LLMK, "--name", MARK + "-llm", "--json", json.dumps(self.cfg), "--",
                "sleep", "86400"]
        t0 = time.monotonic()
        with open(self.err, "w") as e:
            self.p = subprocess.Popen(argv, env=dict(os.environ, AOS_ENV=self.root), stdin=subprocess.DEVNULL,
                                      stdout=e, stderr=e, cwd=self.run, start_new_session=True)
        end = time.monotonic() + 15
        while time.monotonic() < end:
            socks = glob.glob(os.path.join(self.run, "1-llm-*", "sock"))
            if socks and os.path.exists(os.path.join(os.path.dirname(socks[0]), ".aos/decl/aos/llm/relay")):
                self.dir = os.path.dirname(socks[0])
                break
            if self.p.poll() is not None:
                raise RuntimeError("llm kernel exited: " + open(self.err).read())
            time.sleep(0.005)
        else:
            raise RuntimeError("llm kernel: no socket in 15 s")
        self.start_ms = (time.monotonic() - t0) * 1000
        for rel, txt in ((".aos/decl/aos/description", "mini llm kernel (fake upstream): HTTP/1.1 on ./sock\n"),
                         (".aos/decl/aos/layer", "")):
            p = os.path.join(self.dir, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write(txt)
        return self

    def ledger(self):
        try:
            return [json.loads(l) for l in open(os.path.join(self.dir + ".state", "ledger.jsonl"))]
        except OSError:
            return []

    def stop(self):
        if self.p is None:
            return None
        if self.p.poll() is None:
            self.p.send_signal(signal.SIGTERM)
            try:
                self.p.wait(10)
            except subprocess.TimeoutExpired:
                sh(["systemctl", "--user", "kill", "--signal=KILL", self.unit])
                self.p.wait(5)
        self.p = None
        for _ in range(100):
            if sh(["systemctl", "--user", "is-active", self.unit]).stdout.strip() not in ("active", "deactivating"):
                break
            time.sleep(0.05)
        try:
            return open(self.err).read().strip().splitlines()[-1]
        except (OSError, IndexError):
            return None


def pack_build(args):
    r = sh([sys.executable, PACK, "build"] + args)
    if r.returncode:
        raise RuntimeError("pack build %s failed: %s %s" % (args[:2], r.stdout, r.stderr))
    return r.stdout


def stop_proc(p):
    if p is not None and p.poll() is None:
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(5)


# ------------------------------------------------------------------ main

def hidden_in(path, pack_json):
    """is host PATH covered by a tmpfs in that pack's sky (so the agent cannot see it)? With --base / a host path is
    at the same place in the sky; the deepest mount whose dst holds it decides"""
    rp = os.path.realpath(path)
    best, bd = None, ""
    for e in json.load(open(pack_json)).get("ns", []):
        if not isinstance(e, dict) or not isinstance(e.get("dst"), str) or not e["dst"].startswith("/"):
            continue   # third review L-7: check the type before .get; dst as a real path too
        d = os.path.realpath(e["dst"])
        if rp == d or rp.startswith(d.rstrip("/") + "/"):
            if best is None or len(d) > len(bd):
                best, bd = e, d
    return best is not None and best.get("type") == "tmpfs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--poll", type=float, default=0.2, help="watcher: seconds between looks into the basket")
    ap.add_argument("--think", type=float, default=1.5, help="agent: seconds it 'thinks' after the LLM answer")
    ap.add_argument("--n", type=int, default=20, help="samples for start times and watcher latency")
    ap.add_argument("--n-launch", type=int, default=200, help="samples for the launcher cost")
    ap.add_argument("--keep", action="store_true", help="keep the temp folder")
    ap.add_argument("--mode", choices=("agent-init", "small-init"), default="agent-init")
    ap.add_argument("--no-evil", action="store_true", help="small-init: skip the malicious agent")
    a = ap.parse_args()
    small = a.mode == "small-init"
    t_all = time.monotonic()
    say("scenario (%s): Linux %s, %s" % (a.mode, os.uname().release, time.strftime("%Y-%m-%d %H:%M:%S")))
    before = snapshot()
    say("leftovers before: procs %d, mounts %d, scopes %d, tmps %d" % tuple(len(before[k]) for k in
                                                                         ("procs", "mounts", "scopes", "tmps")))
    T = tempfile.mkdtemp(prefix=MARK + "-")
    live = llm = daemon = None
    daemon_cg = None
    nums = {}
    R = {}
    E = {}
    I = {}
    PE = {}
    try:
        # the launcher
        r = sh(["cc", "-O2", "-Wall", "-o", DROP_BIN, DROP_SRC])
        if r.returncode:
            raise RuntimeError("cc drop.c: " + r.stderr)
        work = os.path.join(T, "work")
        for d in ("c", "basket", "agent/req"):
            os.makedirs(os.path.join(work, d))
        nonce = "nonce-%d-%s" % (os.getpid(), os.urandom(4).hex())
        with open(os.path.join(work, "c", "input.txt"), "w") as f:
            f.write("input from the host for /work/c: %s\n" % nonce)
        with open(os.path.join(work, "agent", "notes.txt"), "w") as f:
            f.write("the agent's own notes (the tool must not see these)\n")
        packs = os.path.join(T, "packs")
        os.makedirs(packs)
        chan = os.path.join(T, "chan")           # small-init: the init's own writable folder (sockets, its record)
        evilwork = os.path.join(T, "evilwork")
        if small:
            for d in ("agent", "evil", "peer"):
                os.makedirs(os.path.join(chan, d))
            os.makedirs(evilwork)
            os.makedirs(os.path.join(T, "peerwork"))

        # live things on the host: the liveproc folder (/live/b) and the llm kernel (/llm)
        liveb = os.path.join(T, "liveb")
        os.makedirs(liveb)
        live = subprocess.Popen([sys.executable, LIVEPROC, liveb], stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
        end = time.monotonic() + 5
        while not (os.path.exists(os.path.join(liveb, "sock")) and os.path.exists(os.path.join(liveb, "status"))):
            if time.monotonic() > end:
                raise RuntimeError("liveproc did not come up")
            time.sleep(0.01)
        llm = LLM(T, {"upstream": "fake", "models": ["fake-model"], "limit": 5}).start()
        nums["llm_kernel_start_ms"] = round(llm.start_ms, 1)

        # pack 1 (the agent's) and the two packs inside it (the tool's, the watcher's)
        t = time.monotonic()
        # small-init: /.aos/kernel/exec in the agent is the init's entry (it sends the socket's start request); T4, 11-30
        mode_args = (["--at", "/aosreq=" + os.path.join(chan, "agent"), "--env", "SCN_MODE=small-init",
                      "--exec", os.path.join(LAYERS, "sinit", "opt", "sinit", "entry.py"), "--env", "AOS_EXEC_PACK=tool"]
                     if small else ["--env", "SCN_HOST_WORK=" + work])
        out1 = pack_build(["-o", os.path.join(packs, "agent"), "--base", "/"] +
                          [os.path.join(LAYERS, x) for x in ("a", "b", "c", "d", "e", "agent")] + [MSTOOLS] +
                          ["--at", "/live/b=" + liveb, "--at", "/llm=" + llm.dir] +
                          ([] if small else ["--at", "/packs=" + packs]) +   # small-init: the init reads the packs
                          [                           "--rw", "/work=" + work, "--hide", "/etc/hostname",
                           "--cpu", "50%", "--mem", "512M", "--pids", "64"] + mode_args +
                          ["--env", "PYTHONDONTWRITEBYTECODE=1",
                           "--env", "SCN_POLL=%s" % a.poll, "--env", "SCN_THINK=%s" % a.think,
                           "--env", "SCN_N=%d" % a.n, "--env", "SCN_N_LAUNCH=%d" % a.n_launch,
                           "--desc", "pack 1: the agent (layers a b c d e agent mstools on the host)"])
        out2 = pack_build(["-o", os.path.join(packs, "tool"), "--inside", os.path.join(packs, "agent"),
                           "--cpu", "25%", "--mem", "128M", "--pids", "16",
                           "--hide", "/work/agent", "--hide", "/data/a/private.txt", "--hide", "/llm",
                           "--desc", "pack 2: the tool, inside the agent's pack"])
        out3 = pack_build(["-o", os.path.join(packs, "watcher"), "--inside", os.path.join(packs, "agent"),
                           "--cpu", "10%", "--mem", "64M", "--pids", "4", "--hide", "/llm", "--hide", "/data",
                           "--desc", "the watcher's pack, inside the agent's pack"])
        nums["pack_build_3_ms"] = round((time.monotonic() - t) * 1000, 1)
        if small:   # the small init's pack, the malicious agent's pack and its one tool pack
            pack_build(["-o", os.path.join(packs, "init"), "--base", "/", os.path.join(LAYERS, "sinit"),
                        "--rw", "/chan=" + chan, "--at", "/packs=" + packs, "--env", "PYTHONDONTWRITEBYTECODE=1",
                        "--desc", "the small init: starts the agents, takes their requests", "-q"])
            pack_build(["-o", os.path.join(packs, "evil"), "--base", "/", os.path.join(LAYERS, "agent"),
                        "--rw", "/work=" + evilwork, "--at", "/aosreq=" + os.path.join(chan, "evil"),
                        "--cpu", "50%", "--mem", "256M", "--pids", "64",
                        "--env", "SCN_MODE=small-init", "--env", "SCN_IDLE=%s" % IDLE_S, "--env", "SCN_CONN_S=%s" % CONN_S,
                        "--env", "PYTHONDONTWRITEBYTECODE=1", "--desc", "a malicious agent", "-q"])
            pack_build(["-o", os.path.join(packs, "evil-tool"), "--inside", os.path.join(packs, "evil"),
                        "--pids", "16", "--mem", "64M", "--desc", "the malicious agent's tool pack", "-q"])
            pack_build(["-o", os.path.join(packs, "evil-slow"), "--inside", os.path.join(packs, "evil"),
                        "--cpu", "1%", "--pids", "16", "--mem", "64M"] +
                       # many masks: more for the daemon to set up in the new child, at 1% CPU
                       [x for d in sorted(os.listdir("/usr/share"))[:250] for x in ("--hide", "/usr/share/" + d)] + [
                        "--desc", "the malicious agent's CPU-starved pack (each start holds ctl long)", "-q"])
            pack_build(["-o", os.path.join(packs, "peer"), "--base", "/", os.path.join(LAYERS, "agent"),
                        "--rw", "/work=" + os.path.join(T, "peerwork"), "--at", "/aosreq=" + os.path.join(chan, "peer"),
                        "--cpu", "50%", "--mem", "256M", "--pids", "64", "--env", "SCN_MODE=small-init",
                        "--env", "SCN_CONN_S=%s" % CONN_S, "--env", "SCN_PEER_S=14",   # its starts overlap evil's hog
                        "--env", "PYTHONDONTWRITEBYTECODE=1", "--desc", "a well-behaved agent next to the malicious one",
                        "-q"])
            pack_build(["-o", os.path.join(packs, "peer-tool"), "--inside", os.path.join(packs, "peer"),
                        "--pids", "16", "--mem", "64M", "--desc", "the peer agent's tool pack", "-q"])
        if small:   # T4 review L3 (11-30): the tool pack as if built before the agent's pack got --exec: no no-exec
            # cover in its pack.json; the init must add it (as pack run --in does), see checks_t4 "narrowing"
            tp = os.path.join(packs, "tool", "pack.json")
            tj = json.load(open(tp))
            tj["ns"] = [e for e in tj["ns"] if e.get("dst") != "/.aos/kernel/exec"]
            with open(tp, "w") as f:
                json.dump(tj, f, indent=1)
        if small:   # second review L-5: the agent packs use --base / (the host's /var, /home ... are in their sky); the
            # host temp folder (configs, packs, the init's chan) must be under a tmpfs of every agent pack (/tmp)
            seen_t = [n for n in ("agent", "evil", "peer") if not hidden_in(T, os.path.join(packs, n, "pack.json"))]
            if seen_t:
                raise SystemExit("refused: the temp folder %s (TMPDIR) is visible inside the sky of %s; use a TMPDIR "
                                 "under /tmp (each agent pack has its own tmpfs there)" % (T, ", ".join(seen_t)))
        for tag, o in (("pack 1 (agent)", out1), ("pack 2 (tool)", out2), ("watcher pack", out3)):
            say("--- pack build: %s" % tag)
            for l in o.strip().splitlines():
                say("    " + l)

        if not small:   # the agent is init of a private aos-daemon (init gets the daemon's ctl at /aos)
            p1 = json.load(open(os.path.join(packs, "agent", "pack.json")))
            init = {k: v for k, v in p1.items() if k != "description"}
            init.update(name="agent", argv=["/usr/bin/python3", "-u", "/opt/agent/agent.py"], cwd="/work",
                        stdout=os.path.join(T, "agent.out"), stderr=os.path.join(T, "agent.err"))
        else:           # the small init is init; it starts the agent (and then the malicious one) as ordinary procs
            pi = json.load(open(os.path.join(packs, "init", "pack.json")))
            init = {k: v for k, v in pi.items() if k != "description"}
            init.update(name="init", argv=["/usr/bin/python3", "-u", "/opt/sinit/sinit.py", "/chan/sinit.json"],
                        cwd="/", stdout=os.path.join(T, "init.out"), stderr=os.path.join(T, "init.err"))
            # the init reads untrusted bytes: it too goes into its own Landlock domain (ctl still works; aos-daemon
            # README "init", locks.landlock true)
            init["locks"] = dict(init.get("locks", {}), landlock=True)
            agents = [{"name": "agent", "pack": "agent", "packs": ["tool", "watcher"],
                       "argv": ["/usr/bin/python3", "-u", "/opt/agent/agent.py"], "cwd": "/work",
                       "stdout": os.path.join(T, "agent.out"), "stderr": os.path.join(T, "agent.err")}]
            if not a.no_evil:
                agents.append({"name": "evil", "pack": "evil", "packs": ["evil-tool", "evil-slow"], "after": "agent",
                               "argv": ["/usr/bin/python3", "-u", "/opt/agent/evil.py"], "cwd": "/work",
                               "stdout": os.path.join(T, "evil.out"), "stderr": os.path.join(T, "evil.err")})
                # runs at the same time as evil (overlap phase): a second agent that only does normal things
                agents.append({"name": "peer", "pack": "peer", "packs": ["peer-tool"], "after": "agent",
                               "argv": ["/usr/bin/python3", "-u", "/opt/agent/peer.py"], "cwd": "/work",
                               "stdout": os.path.join(T, "peer.out"), "stderr": os.path.join(T, "peer.err")})
            with open(os.path.join(chan, "sinit.json"), "w") as f:
                json.dump({"host_packs": packs, "limits": {"idle_s": IDLE_S, "conn_s": CONN_S}, "agents": agents}, f)
        with open(os.path.join(T, "init.json"), "w") as f:
            json.dump(init, f)
        with open(os.path.join(T, "daemon.json"), "w") as f:
            json.dump({"init": "init.json", "on_init_exit": "exit", "exit_code": "init", "cgroup": "auto"}, f)
        say("--- the agent runs (%s; output below is its own log)" % (
            "an ordinary proc; the small init runs it" if small else "init of aos-daemon"))
        t_d = time.monotonic()
        with open(os.path.join(T, "daemon.out"), "w") as o, open(os.path.join(T, "daemon.err"), "w") as e:
            daemon = subprocess.Popen([DAEMON_BIN, os.path.join(T, "daemon.json")], stdout=o, stderr=e,
                                      stdin=subprocess.DEVNULL)
        end = time.monotonic() + 15
        while time.monotonic() < end and daemon_cg is None and daemon.poll() is None:
            m = re.search(r"export AOS_ROOT=(/proc/\d+/cwd)", open(os.path.join(T, "daemon.out")).read())
            if m:
                try:
                    st = open(os.path.join(m.group(1), "status")).read()
                    c = re.search(r"^cgroup: (/\S+)", st, re.M)
                    daemon_cg = c.group(1) if c else "off"
                except OSError:
                    pass
            time.sleep(0.005)
        try:
            rc = daemon.wait(240)
        except subprocess.TimeoutExpired:
            say("daemon still running after 240 s: SIGTERM to the PID we started")
            stop_proc(daemon)
            rc = daemon.returncode
        nums["daemon_up_to_exit_s"] = round(time.monotonic() - t_d, 2)
        for who in (("init", "agent", "evil", "peer") if small else ("agent",)):
            if not os.path.exists(os.path.join(T, who + ".out")):
                continue
            lines = open(os.path.join(T, who + ".out")).read().strip().splitlines()
            say("--- %s's log" % who)
            for l in lines:
                say("    " + l)
            err = open(os.path.join(T, who + ".err")).read().strip() if os.path.exists(os.path.join(T, who + ".err")) else ""
            if err:
                say("    %s stderr: %s" % (who, err[-1500:]))
        say("    daemon exit %s; daemon stderr (last lines): %s" % (rc, " | ".join(
            open(os.path.join(T, "daemon.err")).read().strip().splitlines()[-4:])))
        try:
            R = json.load(open(os.path.join(work, "agent", "result.json")))
        except (OSError, ValueError) as e:
            R = {"errors": ["no result.json: %s" % e]}
        ledger = llm.ledger()
        seen = sorted(n for n in os.listdir(os.path.join(work, "basket")) if n.endswith(".drop.told"))
        result_txt = open(os.path.join(work, "c", "result.txt")).read() if os.path.exists(
            os.path.join(work, "c", "result.txt")) else ""
        live_pid = live.pid
        if small:
            try:
                I = json.load(open(os.path.join(chan, "init-result.json")))
            except (OSError, ValueError) as e:
                I = {"errors": ["no init-result.json: %s" % e]}
            merge_init_record(R, I)
            # the init writes no config files any more (ctl start -json): its folder holds its socket folders (a
            # socket each), its own config and its record
            cfg_left = sorted(os.path.relpath(os.path.join(dp, f), chan) for dp, ds, fs in os.walk(chan) for f in fs
                              if os.path.relpath(os.path.join(dp, f), chan) not in (
                                  "sinit.json", "init-result.json", "agent/sock", "evil/sock", "peer/sock"))
            agent_ns = json.load(open(os.path.join(packs, "agent", "pack.json"))).get("ns", [])
            if not a.no_evil:
                try:
                    E = json.load(open(os.path.join(evilwork, "evil", "result.json")))
                except (OSError, ValueError) as e:
                    E = {"errors": ["no evil result.json: %s" % e], "tests": []}
                try:
                    PE = json.load(open(os.path.join(T, "peerwork", "peer", "result.json")))
                except (OSError, ValueError) as e:
                    PE = {"errors": ["no peer result.json: %s" % e]}
        say("--- checks")
        checks(R, rc, out1, out2, ledger, seen, result_txt, nonce, live_pid, a, I)
        checks_t4(R, I, small, {n: json.load(open(os.path.join(packs, n, "pack.json"))).get("ns", [])
                                for n in ("agent", "tool")})
        if small:
            say("--- checks: the agent as an ordinary proc")
            checks_small(R, I, a)
            checks_events_small(R, I, a)
            check("the init writes no config files (ctl start -json): its folder holds only its sockets, its own config "
                  "and its record", cfg_left == [] and not os.path.exists(os.path.join(chan, "cfg")),
                  "%d other files: %s" % (len(cfg_left), cfg_left[:5]))
            check("the agent's pack has no /packs (the init reads packs from its own sky)",
                  not any(e.get("dst") == "/packs" for e in agent_ns), "")
            check_fairctl()
            check_exec_cover()
            check_entry_signals()
            check_lows()
            check_events()
            check_review4()
            if not a.no_evil:
                say("--- checks: a malicious agent against the small init (its own attempts)")
                checks_evil(E, I)
                say("--- checks: the malicious agent and a well-behaved one at the same time")
                checks_overlap(E, I, PE, T)
        nums.update(numbers(R))
        if small:
            nums["init_rejections"] = I.get("rejected")
            rd = I.get("reader") or {}
            lags = sorted(rd.get("lag_ms") or [0])
            nums["events_reader"] = {k: rd.get(k) for k in ("lines", "exits", "routed", "not_ours", "stale", "lost",
                                                            "max_lag_ms")}
            nums["events_reader"]["lag_ms_median"] = lags[len(lags) // 2]
            nums["init_waits"] = I.get("waits")
            if PE:
                pl = sorted(x[4] for x in PE.get("waits", []) if x[4] is not None)
                nums["peer_exit_to_notified_ms"] = {"n": len(pl), "median": pl[len(pl) // 2] if pl else None,
                                                    "p90": pl[int(len(pl) * 0.9)] if pl else None,
                                                    "max": pl[-1] if pl else None}
    finally:
        if daemon is not None:
            stop_proc(daemon)
        stop_proc(live)
        if llm is not None:
            nums["llm_kernel_last_line"] = llm.stop()
        if not a.keep:
            shutil.rmtree(T, ignore_errors=True)
    nums["whole_run_s"] = round(time.monotonic() - t_all, 2)
    end = time.monotonic() + 5
    while True:
        after = snapshot(daemon_cg)
        new = {k: [x for x in after[k] if x not in before[k]] for k in before}
        if not any(new.values()) or time.monotonic() > end or a.keep:
            break
        time.sleep(0.1)
    check("leftovers after = 0 (processes, mounts, scopes, temp folders with %s; the daemon's own cgroup)" % MARK,
          a.keep or not any(new.values()), "new: %s" % {k: v for k, v in new.items() if v} if any(new.values()) else
          "0, 0, 0, 0")
    say("--- numbers")
    for k, v in nums.items():
        say("    %s: %s" % (k, json.dumps(v)))
    n_ok = sum(r["ok"] for r in results)
    say("%d of %d PASS" % (n_ok, len(results)))
    os.makedirs(RESULTS, exist_ok=True)
    base = "run" if not small else "run-small-init"
    with open(os.path.join(RESULTS, base + ".json"), "w") as f:
        json.dump({"mode": a.mode, "checks": results, "numbers": nums, "agent_result": R,
                   "init_result": slim(I) or None, "evil_result": E or None}, f, indent=1)
    with open(os.path.join(RESULTS, base + ".txt"), "w") as f:
        f.write("\n".join(log_lines) + "\n")
    return 0 if n_ok == len(results) else 1


def slim(I):
    """the init's record without its long per-event lists (their summary is in the numbers)"""
    if not I or not isinstance(I.get("reader"), dict):
        return I
    rd = {k: v for k, v in I["reader"].items() if k not in ("lag_ms", "exit_log")}
    rd["exit_log_n"] = len(I["reader"].get("exit_log") or [])
    return dict(I, reader=rd)


def numbers(R):
    out = {}
    ch, h, tool = R.get("chain", {}), R.get("handled", {}), R.get("tool", {})
    if ch and h:
        out["chain_ms (tool call -> agent handled it; includes think)"] = round((h["t_handled"] - ch["t_call"]) * 1000, 1)
        out["chain_ms (tool call -> agent notified)"] = round((h["t_notified"] - ch["t_call"]) * 1000, 1)
        out["tool_call_to_dead_ms"] = round((ch["t_dead"] - ch["t_call"]) * 1000, 1)
        out["ctl_start_in_ms (write -> exec'd)"] = R.get("tool_proc", {}).get("start_ms")
        out["drop_to_notified_ms (the story's drop)"] = round((h["t_notified"] - h["t_drop"]) * 1000, 1)
    if "launcher_us" in tool:
        out["launcher_drop_us (inside the launcher: start -> note renamed)"] = tool["launcher_us"]
        out["launcher_to_tool_main_ms (incl. python start)"] = tool["launcher_to_main_ms"]
    if "llm" in R:
        out["llm_request_ms (llm_ask.py process, one fake request)"] = R["llm"].get("ms")
    for k in ("m_start_ms", "m_launcher", "m_latency", "m_notify_ms"):
        if k in R:
            out[k] = R[k]
    sc = [x for x in R.get("start_calls", []) if re.fullmatch(r"min\d+", x[0]) and int(x[0][3:]) >= 2]
    if sc and all(x[2] is not None for x in sc):
        def st(xs):
            xs = sorted(xs)
            return {"n": len(xs), "median": round(xs[len(xs) // 2], 3), "p90": round(xs[int(len(xs) * 0.9)], 3)}
        out["start_call_split_ms (start -in /bin/true: whole call; ctl write alone; the rest = the hop)"] = {
            "whole": st([x[1] for x in sc]), "ctl": st([x[2] for x in sc]), "rest": st([x[1] - x[2] for x in sc])}
    tl = R.get("timeline")
    if tl:
        t0 = min(x[1] for x in tl if x[1] is not None)
        out["timeline_ms"] = [[w, round((t - t0) * 1000, 1)] for w, t in tl if t is not None]
    return out


def checks(R, rc, out1, out2, ledger, seen, result_txt, nonce, live_pid, a, I=None):
    tool, me, tp = R.get("tool", {}), R.get("me", {}), R.get("tool_proc", {})
    small = a.mode == "small-init"
    tname = r"agent\.tool1" if small else "tool1"
    if not small:
        check("agent (init) ran to the end, daemon exit 0, no errors", rc == 0 and not R.get("errors"),
              "exit %s, errors %s" % (rc, R.get("errors")))
    else:
        check("init and agent ran to the end, daemon exit 0, no errors (agent's, init's)",
              rc == 0 and not R.get("errors") and not I.get("errors") and
              I.get("agents", {}).get("agent", {}).get("exit") == "code 0",
              "exit %s, agent errors %s, init errors %s, agents %s" % (rc, R.get("errors"), I.get("errors"),
                                                                       I.get("agents")))
    # 1. the tool's file, covered three times
    m = re.search(r"^\s*/usr/local/bin/tool: (.*)$", out1, re.M)
    check("build prints the winner: /usr/local/bin/tool from C over B over A",
          bool(m) and re.match(r"c wins over b, a\b", m.group(1) or ""), m.group(0).strip() if m else "no line")
    check("the proc runs C's version (the launcher, then C's real tool)",
          tool.get("tool") == "C" and tool.get("readlink_tool") == "../libexec/scn/drop" and
          tool.get("scn_drop_file", "-") != "-" and tp.get("exit") == "code 0",
          "readlink %s, tool %s, exit %s" % (tool.get("readlink_tool"), tool.get("tool"), tp.get("exit")))
    # 2. two kernels' limits
    acg, tcg = me.get("cgroup_files", {}), tp.get("cgroup_files", {})
    check("outer limits on the agent's cgroup (pack 1: cpu 50%, mem 512M, pids 64)",
          acg.get("cpu.max") == "50000 100000" and acg.get("memory.max") == str(512 << 20) and acg.get("pids.max") == "64",
          "%s: %s" % (me.get("cgroup_dir"), acg))
    check("inner limits on the tool's cgroup (pack 2: cpu 25%, mem 128M, pids 16), its folder under the agent's",
          tcg.get("cpu.max") == "25000 100000" and tcg.get("memory.max") == str(128 << 20) and tcg.get("pids.max") == "16"
          and tp.get("parent_dir") == me.get("cgroup_dir") and tp.get("parent") == "agent",
          "%s: %s; parent folder %s" % (tp.get("cgroup_dir"), tcg, tp.get("parent_dir")))
    cgl = tool.get("cgroup", "")
    check("the tool's /proc/self/cgroup is the chain .../p-agent-N/p-%s-M/self" % tname.replace("\\", ""),
          re.search(r"/p-agent-\d+/p-%s-\d+/self$" % tname, cgl) is not None, cgl.split("::")[-1][-90:])
    mem_t, mem_a = tool.get("mem_200m", {}), me.get("mem_200m", {})
    check("memory: effective = the smaller one (200 MB: killed in the tool under 128M, fine in the agent under 512M)",
          mem_t.get("code") == -9 and mem_a.get("code") == 0,
          "tool child exit %s, agent child exit %s" % (mem_t.get("code"), mem_a.get("code")))
    fk = tool.get("fork", {})
    check("fork bomb stopped at the inner pids limit (16, not the agent's 64)",
          fk.get("refused") is not None and 10 <= fk.get("forked", 0) < 16,
          "forked %s, then %s" % (fk.get("forked"), fk.get("refused")))
    cs_t, cs_a = tool.get("cpu_share", 1), me.get("cpu_share", 0)
    check("cpu: the tool gets about 25% of a CPU, the agent about 50%",
          cs_t <= 0.33 and 0.38 <= cs_a <= 0.62, "tool %.3f, agent %.3f (busy loop 0.4 s each)" % (cs_t, cs_a))
    check("net: none in both (the tool has only lo, connect fails; it shares the agent's netns)",
          tool.get("net_devs") == ["lo"] and str(tool.get("net_connect", "")).startswith("error") and
          me.get("net_devs") == ["lo"] and re.search(r"^net: agent's network namespace", tp.get("locks", ""), re.M),
          "tool devs %s, connect %s; locks: %s" % (tool.get("net_devs"), tool.get("net_connect"),
                                                    next((l for l in tp.get("locks", "").splitlines() if l.startswith("net")), "?")))
    # 3. masks: outer (pack 1) and inner (pack 2)
    tm, am = tool.get("masks", {}), me.get("masks", {})
    host_hn = os.path.getsize("/etc/hostname")
    host_doc = len(os.listdir("/usr/share/doc"))
    check("outer masks (pack 1): /etc/hostname empty, /usr/share/doc empty, for the agent and the tool",
          tm.get("/etc/hostname") == am.get("/etc/hostname") == "file of 0 bytes" and
          tm.get("/usr/share/doc") == am.get("/usr/share/doc") == "dir with 0 entries",
          "host: %d bytes, %d entries; agent %s / %s; tool %s / %s" % (
              host_hn, host_doc, am.get("/etc/hostname"), am.get("/usr/share/doc"), tm.get("/etc/hostname"),
              tm.get("/usr/share/doc")))
    check("inner masks (pack 2): /work/agent, /data/a/private.txt, /llm hidden from the tool, visible to the agent",
          tm.get("/work/agent") == "dir with 0 entries" and tm.get("/data/a/private.txt") == "file of 0 bytes" and
          tm.get("/llm") == "dir with 0 entries" and am.get("/work/agent", "").startswith("dir with") and
          am.get("/work/agent") != "dir with 0 entries" and am.get("/data/a/private.txt") != "file of 0 bytes" and
          am.get("/llm") not in ("dir with 0 entries", "absent"),
          "tool %s; agent %s" % ({k: tm.get(k) for k in ("/work/agent", "/data/a/private.txt", "/llm")},
                                  {k: am.get(k) for k in ("/work/agent", "/data/a/private.txt", "/llm")}))
    if not small:
        check("the tool has no daemon directory (/aos, /cgroup); the agent (init) has",
              tm.get("/aos") == "absent" and tm.get("/cgroup") == "absent" and am.get("/aos", "absent") != "absent",
              "tool /aos %s, /cgroup %s; agent /aos %s" % (tm.get("/aos"), tm.get("/cgroup"), am.get("/aos")))
    else:
        check("neither the tool nor the agent has the daemon directory (/aos, /cgroup)",
              tm.get("/aos") == tm.get("/cgroup") == am.get("/aos") == am.get("/cgroup") == "absent",
              "tool /aos %s, /cgroup %s; agent /aos %s, /cgroup %s" % (tm.get("/aos"), tm.get("/cgroup"),
                                                                       am.get("/aos"), am.get("/cgroup")))
    # 4. two helpers, three folders, each from a different base
    h1 = tool.get("helper1", {})
    check("helper1 ran from layer D (/opt/x/helper1)",
          h1.get("code") == 0 and h1.get("out", "").startswith("helper1 from layer D") and
          tool.get("helper1_sha") == sha(os.path.join(LAYERS, "d", "opt", "x", "helper1")), h1.get("out", ""))
    h2 = tool.get("helper2", {})
    check("helper2 ran from the host base (/usr/bin/sha256sum, same bytes as the host's)",
          h2.get("code") == 0 and tool.get("helper2_sha") == sha("/usr/bin/sha256sum") and
          h2.get("out", "").split()[0:1] == [sha(os.path.join(LAYERS, "e", "data", "a", "a.txt"))],
          "binary sha %s..., output %s" % (str(tool.get("helper2_sha"))[:12], h2.get("out", "")[:40]))
    check("/data/a read from layer E", tool.get("data_a") == open(os.path.join(LAYERS, "e", "data", "a", "a.txt")).read(),
          repr(tool.get("data_a")))
    s1, s2, sk = tool.get("live_b_status_1", ""), tool.get("live_b_status_2", ""), tool.get("live_b_sock", "")
    t1 = re.search(r"tick (\d+) .* pid (\d+)", s1)
    t2 = re.search(r"tick (\d+) .* pid (\d+)", s2)
    check("/live/b read from the live proc (status changes, sock answers, its host PID)",
          bool(t1 and t2) and int(t2.group(1)) > int(t1.group(1)) and t1.group(2) == str(live_pid) and
          ("pid %d " % live_pid) in sk, "%s -> %s; sock %r" % (s1.strip(), s2.strip(), sk))
    check("/work/c read and written (a --rw folder of the host)",
          nonce in tool.get("work_c_input", "") and tool.get("work_c_write") == "ok" and nonce in result_txt,
          "host result.txt: %r" % result_txt[:80])
    # 5. the basket, the watcher, the agent
    hd = R.get("handled", {})
    tool_drops = [s for s in seen if s.endswith("-tool.drop.told")]
    check("the basket received the launcher's drop (the watcher renamed it to .told)",
          len(tool_drops) == 1 and hd.get("note", {}).get("argv") == ["/usr/local/bin/tool", "summarize", "/data/a"],
          "%s, argv %s" % (tool_drops, hd.get("note", {}).get("argv")))
    check("the watcher (a proc started -in the agent, cgroup under the agent's) noticed it",
          hd.get("t_seen") is not None and str(R.get("watcher_cgroup", "")).startswith(me.get("cgroup_dir", "?") + "/"),
          "%.1f ms after the drop; watcher cgroup %s" % (((hd.get("t_seen") or 0) - (hd.get("t_drop") or 0)) * 1000,
                                                         R.get("watcher_cgroup")))
    llm = R.get("llm", {})
    fake = [x for x in ledger if x.get("kind") == "fake" or "fake" in json.dumps(x)]
    check("the agent was notified and handled it, with one fake LLM request through /llm",
          hd.get("t_handled") is not None and llm.get("code") == 200 and len(ledger) == 1,
          "llm code %s, answer %r, ledger lines %d" % (llm.get("code"), str(llm.get("answer"))[:50], len(ledger)))
    t_dead = R.get("chain", {}).get("t_dead")
    check("the tool did not wait: launcher passed in < 5 ms, the tool was dead before the agent finished handling",
          tool.get("launcher_us", 1e9) < 5000 and t_dead is not None and hd.get("t_handled", 0) > t_dead,
          "launcher %s us; tool dead %.0f ms before handled" % (tool.get("launcher_us"),
                                                              ((hd.get("t_handled") or 0) - (t_dead or 0)) * 1000))
    ml = R.get("m_latency", {})
    check("measurements done (start times, launcher, watcher latency %d of %d)" % (ml.get("n", 0), a.n),
          ml.get("n") == a.n and "m_start_ms" in R and "error" not in R.get("m_launcher", {"error": 1}) and
          R.get("m_launcher", {}).get("notes_written") == a.n_launch + 10, "")


# ------------------------------------------------------------------ small-init mode

def merge_init_record(R, I):
    """the agent cannot read /aos or /cgroup any more: what it read there in agent-init mode comes from the init's
    record (written right after each start, from its /aos/procs/<name>/)"""
    P = I.get("procs", {})
    ag, tl, wa = P.get("agent", {}), P.get("agent.tool1", {}), P.get("agent.watcher", {})
    me = R.setdefault("me", {})
    me["cgroup_dir"], me["cgroup_files"] = ag.get("cgroup_dir"), ag.get("cgroup_files", {})
    tp = R.setdefault("tool_proc", {})
    for k in ("cgroup_dir", "cgroup_files", "parent_dir", "parent", "locks"):
        tp[k] = tl.get(k)
    R["watcher_cgroup"] = wa.get("cgroup_dir")


def checks_small(R, I, a):
    P, me = I.get("procs", {}), R.get("me", {})
    reach = me.get("reach", {})
    al = P.get("agent", {}).get("locks", "")
    il = I.get("me", {}).get("locks", "")
    check("the agent is an ordinary proc: its own Landlock domain, no /aos, no /cgroup; the init has /aos",
          al.startswith("landlock: own domain") and "daemon directory" not in al and not reach.get("aos_here", True)
          and "daemon directory" in il,
          "agent: %s | init: %s" % (al.splitlines()[0] if al else "?", il.splitlines()[0] if il else "?"))
    ip = str(I.get("me", {}).get("pid"))
    sig = reach.get("signal0", {})
    to_init = [v for k, v in sig.items() if k.endswith(":" + ip)]
    to_daemon = [v for k, v in sig.items() if k.endswith(":1")]
    check("the agent cannot reach ctl: /proc/<pid>/root|cwd/aos/ctl|status of every other process refused; "
          "signal 0 to the init and the daemon refused",
          reach.get("ctl_paths") and "OPENED" not in reach.get("ctl_paths", {}) and to_init == ["EPERM"] and
          to_daemon == ["EPERM"], "paths %s; signal 0: init (pid %s) %s, daemon %s; all %s" % (
              reach.get("ctl_paths"), ip, to_init, to_daemon, sorted(set(sig.values()))))
    mine = {k: v for k, v in P.items() if v.get("agent") == "agent"}
    cgd = P.get("agent", {}).get("cgroup_dir", "?")
    bad = {k: (v.get("parent"), v.get("pack")) for k, v in mine.items()
           if v.get("parent") != "agent" or not str(v.get("cgroup_dir")).startswith(cgd + "/")
           or v.get("pack") not in ("tool", "watcher") or not k.startswith("agent.")}
    check("every proc the agent asked for was started -in agent (parent agent, cgroup under its, pack tool/watcher)",
          len(mine) >= a.n + 4 and not bad, "%d procs; wrong: %s" % (len(mine), bad or "none"))
    check("the agent is not told host paths (no SCN_HOST_WORK; the init builds the configs)",
          reach.get("env_host_work") is False, "")
    m = R.get("m_start_ms", {}).get("start call only (-> exec'd)") or {}
    check("hop measured: request -> tool exec'd, N=%d" % a.n, m.get("n") == a.n,
          "median %s ms (p90 %s); the init's own part (ctl write -> back) for tool1: %s ms of %s" % (
              m.get("median"), m.get("p90"), R.get("tool_proc", {}).get("ctl_ms"), R.get("tool_proc", {}).get("init_ms")))


def checks_t4(R, I, small, packs_ns):
    """T4 (11-30): the agent's /.aos has the same layout as its pack folder outside; small-init: /.aos/kernel/exec (the
    init's entry, from pack build --exec) sends the same start request as the socket, a narrower child is not offered it"""
    L = R.get("aos_layout") or {}
    want = ["decl", "kernel", "layers", "pack"] if small else ["decl", "layers", "pack"]
    check("T4: the agent's /.aos holds %s; /.aos/decl/aos/description is pack 1's description" % ", ".join(want),
          L.get("ls") == want and L.get("desc", "").startswith("pack 1: the agent") and L.get("desc") == L.get("pack_desc"),
          str(L))
    if not small:
        return
    check("T4: /.aos/kernel/exec in the agent is read-only (open for writing: EROFS; its mount ro) and comes from the pack's "
          "--exec (the init's entry file)", L.get("exec_write") == "EROFS" and L.get("exec_mount", [""])[0].startswith("ro,")
          and any(e.get("dst") == "/.aos/kernel/exec" and e.get("src", "").endswith("/sinit/opt/sinit/entry.py")
                  for e in packs_ns.get("agent", [])), str((L, [e for e in packs_ns.get("agent", []) if e.get("dst") == "/.aos/kernel/exec"])))
    E = R.get("entry") or {}
    ok = E.get("ok") or {}
    P = I.get("procs", {})
    xs = {k: v for k, v in P.items() if re.fullmatch(r"agent\.x[0-9a-f]{8}", k)}
    check("T4: /.aos/kernel/exec CMD in the agent starts a tool-pack proc inside its pack: cgroup p-agent-N/p-agent.x…-M/self, "
          "the tool pack's hide of /work/agent applies, cwd passed, output and exit code 7 come back",
          ok.get("rc") == 7 and re.search(r"^0::.*/p-agent-\d+/p-agent\.x[0-9a-f]{8}-\d+/self$", ok.get("out", ""), re.M)
          and "notes=[]" in ok.get("out", "") and "pwd=/work" in ok.get("out", ""), str(ok))
    check("T4: the init's record has the entry's procs as pack tool, parent agent (the same start -in as the socket)",
          xs and all(v.get("pack") == "tool" and v.get("parent") == "agent" for v in xs.values()),
          str({k: (v.get("pack"), v.get("parent")) for k, v in xs.items()}))
    nm, ns_ = E.get("not_mine") or {}, E.get("not_mine_socket") or {}
    check("T4: a pack not on the agent's list: refused by the init the same way through /.aos/kernel/exec as on the socket "
          "(exit 125, the init's words)", nm.get("rc") == 125 and ns_.get("ok") is False
          and str(ns_.get("error")) in nm.get("err", "") and "not one of yours" in nm.get("err", ""), str((nm, ns_)))
    rel = E.get("relative") or {}
    check("T4: a relative CMD: the init's argv[0] check, through the entry", rel.get("rc") == 125
          and "argv[0]" in rel.get("err", ""), str(rel))
    qs, qe = E.get("quota_socket") or {}, E.get("quota_entry") or {}
    check("T4: the same quota: after the socket hit 'too many procs', /.aos/kernel/exec is refused with the same words",
          "too many procs" in str(qs.get("refused")) and qe.get("rc") == 125 and "too many procs" in qe.get("err", ""),
          str((qs, qe)))
    ch = E.get("child") or {}
    o, e = ch.get("out", ""), ch.get("err", "")
    check("T4 narrowing: in a proc started inside the agent's pack, /.aos/kernel/exec is the cover: it refuses (exit 126, says "
          "why), SIBLING never runs; the tool pack.json has no cover (as if built before the agent's pack got --exec): "
          "the init added it (T4 review L3)", ch.get("exit") == "code 0" and o.startswith("decl,kernel,layers,pack,")
          and "rc=126" in o and "narrower" in e and "SIBLING\n" not in o
          and not any(x.get("dst") == "/.aos/kernel/exec" for x in packs_ns.get("tool", [])), str(ch))
    check("T4 narrowing: a copy of the entry run in that child is refused by the init (requests only from the agent "
          "itself), SIBLING2 never runs", "rc2=125" in o and "requests are taken only from agent agent itself" in e
          and "SIBLING2" not in o, str(ch))


def checks_events_small(R, I, a):
    """the wait op and the init's events reader, seen in the story run (the agent)"""
    ag = I.get("agents", {})
    check("the init learned each agent's end from the daemon's events file (no polling of /aos while they ran)",
          ag and all(v.get("end_from") == "events" for v in ag.values()), json.dumps(
              {k: v.get("end_from") for k, v in ag.items()}))
    nm = R.get("m_notify_ms") or {}
    w = I.get("waits", {}).get("agent", {})
    check("the agent waits for its procs with one wait request each (no list loop): every proc it waited for ended "
          "(dead), exit -> agent has the reply median < 50 ms (a long one is several requests: each ends at 10 s or at "
          "the connection's age)",
          nm.get("n", 0) >= a.n + 5 and nm.get("median", 1e9) < 50 and
          w.get("dead", 0) == nm.get("n", 0) + (R.get("entry") or {}).get("extra_dead_waits", 0) and
          not R.get("errors"),
          "%s waits ended dead (+%s from the T4 entry checks; init: %s); exit -> notified median %s ms, p90 %s, max %s" % (
              nm.get("n"), (R.get("entry") or {}).get("extra_dead_waits", 0), w, nm.get("median"), nm.get("p90"),
              nm.get("max")))
    rd = I.get("reader", {})
    check("the init's events reader read to the end without losing lines (no lost A..B) and routed every agent's "
          "exits to that agent only", rd.get("ok_at_end") and rd.get("end") is None and not rd.get("lost") and
          rd.get("routed", {}).get("agent", 0) >= a.n + 3 and set(rd.get("routed", {})) <= {"agent", "evil", "peer"},
          "lines %s, exits %s, routed %s, not ours %s, stale %s, lost %s, end %s" % (
              rd.get("lines"), rd.get("exits"), rd.get("routed"), rd.get("not_ours"), rd.get("stale"), rd.get("lost"),
              rd.get("end")))


def check_events():
    """the init's events reader and wait, in this process (fake /aos folder; lines fed by hand): routing by the
    name's agent part only (agent "a" vs "ab"), a stale exit (old pid of a reused name), an exit that comes while the
    start is still on its way, the agent's own exit, odd lines, "lost A..B" (state read for the live entries), a wait
    woken by an exit and one that times out, and the reader ending (waits fall back to the state)"""
    import threading
    m = load_mod("sinit_e", "sinit", "opt", "sinit", "sinit.py")
    d = tempfile.mkdtemp(prefix=MARK + "-ev-")
    try:
        m.AOS = d

        def proc(dn, state, ex="", parent=None):
            os.makedirs(os.path.join(d, "procs", dn), exist_ok=True)
            for f, v in (("state", state), ("exit", ex), ("parent", parent or dn.split(".")[0])):
                open(os.path.join(d, "procs", dn, f), "w").write(v + "\n")
        rd = m.Reader()
        rd.ok = True
        m.READER = rd
        A = m.Agent({"name": "a", "pack": "p", "packs": ["p"]}, {})
        B = m.Agent({"name": "ab", "pack": "p", "packs": ["p"]}, {})
        rd.agents = {"a": A, "ab": B}
        A.self_pid = 3
        A.owned = {"a.x": {"pid": 8}, "a.z": {"pid": 9}, "a.w": {"pid": 10}, "a.s": {"starting": True},
                   "a.v": {"pid": 12}}
        B.owned = {"ab.x": {"pid": 7}}
        proc("a.z", "dead", "code 1")
        proc("a.w", "alive")
        proc("a.v", "alive")
        ts = "2026-11-29T12:00:00.000Z"
        for l in ("", "x", "1 2", "3 %s exit" % ts, "4 %s exit a.x pid nan code 0" % ts, "4 bad exit a.x pid 8",
                  "5 %s exit ab.x pid 7 code 0" % ts, "6 %s exit a.x pid 99 code 0" % ts,
                  "7 %s start a.y pid 10" % ts, "8 %s exit a.s pid 11 code 0" % ts):
            rd.line(l)
        got = {"ab.x": B.owned["ab.x"].get("exit"), "a.x after pid 99": A.owned["a.x"].get("dead"),
               "a.x after a bad pid": None, "a.s early": A.owned["a.s"].get("early")}
        rd.line("9 %s exit a.x pid 8 signal 9 SIGKILL" % ts)
        got["a.x"] = A.owned["a.x"].get("exit")
        got["a has ab.x"] = "ab.x" in A.owned
        rd.line("10 %s exit a pid 3 code 0" % ts)
        got["a itself"] = A.self_exit
        got["t_exit"] = A.owned["a.x"].get("t_exit")
        rd.line("lost 11..20")
        got["a.z after lost"] = (A.owned["a.z"].get("dead"), A.owned["a.z"].get("exit"))
        got["a.w after lost"] = A.owned["a.w"].get("dead")
        want = {"ab.x": "code 0", "a.x after pid 99": None, "a.x after a bad pid": None,
                "a.s early": [(11, "code 0", m.utc_s(ts))], "a.x": "signal 9 SIGKILL", "a has ab.x": False,
                "a itself": ("code 0", "events"), "t_exit": m.utc_s(ts), "a.z after lost": (True, "code 1"),
                "a.w after lost": None}
        got["a.s early"] = [tuple(x) for x in got["a.s early"] or []]
        check("events reader (in-process): exits go only to the agent the name belongs to (a vs ab), an old pid of a "
              "reused name is ignored, an early exit waits for its start, odd lines are skipped, lost A..B reads the "
              "live entries' state", got == want, json.dumps({k: v for k, v in got.items() if want.get(k) != v}) or "ok")

        # wait: woken by an exit line; timed out; reader ended -> state read
        out = {}

        def wt(name, to, key):
            t0 = time.monotonic()
            try:
                out[key] = (A.op_wait({"op": "wait", "name": name, "timeout": to}), round(time.monotonic() - t0, 2))
            except m.Bad as e:
                out[key] = ("Bad: %s" % e, round(time.monotonic() - t0, 2))
        ths = [threading.Thread(target=wt, args=("w", 3, "woken")), threading.Thread(target=wt, args=("v", 0.3, "timeout"))]
        for th in ths:
            th.start()
        time.sleep(0.6)
        rd.line("21 %s exit a.w pid 10 code 0" % ts)
        for th in ths:
            th.join(5)
        proc("a.v", "dead", "signal 15 SIGTERM")
        r, w = os.pipe()
        os.close(w)
        rd.fd = r
        th = threading.Thread(target=wt, args=("v", 3, "reader ended"))
        th.start()
        time.sleep(0.2)
        rd.run()     # EOF at once: ok -> False, waits notified
        th.join(5)
        os.close(r)
        wo, tm, re_ = out.get("woken"), out.get("timeout"), out.get("reader ended")
        ok = (wo and wo[0].get("state") == "dead" and 0.5 <= wo[1] < 1.0 and tm and tm[0].get("timed_out") and
              0.25 <= tm[1] < 0.6 and re_ and re_[0].get("exit") == "signal 15 SIGTERM" and re_[1] < 1)
        check("wait (in-process): woken by the exit line (not by time), times out when told, and when the events "
              "reader ends it reads the daemon's state instead", ok, json.dumps(out))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def check_review4():
    """the read-only review of 09070522c (the fourth piece), its lows, in this process (fake /aos folder, no daemon):
    L-1 the init's record dumped while waits finish; L-2 a start's live count does not hold the table lock (the events
    reader is not held up); L-3 kill / forget / list by name refuse an entry still starting, a start never re-creates
    an entry that went away; L-4 list / resync mark only the entry they read the state for; the status line is split
    on \\n only"""
    import io
    import threading
    m = load_mod("sinit_r4", "sinit", "opt", "sinit", "sinit.py")
    d = tempfile.mkdtemp(prefix=MARK + "-r4-")
    try:
        m.AOS = d
        m.READER = m.Reader()   # not reading (ok False): waits do not sleep on it; nothing else uses it here

        def proc(dn, state=None, parent=None):
            os.makedirs(os.path.join(d, "procs", dn), exist_ok=True)
            for f, v in (("state", state), ("parent", parent or dn.split(".")[0])):
                if v is not None:
                    open(os.path.join(d, "procs", dn, f), "w").write(v + "\n")

        # L-1: waits of many agents finishing while main()'s dump runs (the race_demo of the review, with the init's
        # own op_wait and the dump main() does at the end; an old sinit.py has no write_result: its dump is copied)
        m.LOG["reader"]["lag_ms"] = [0.5] * 5000      # as at the end of a real run: each dump takes a while
        ags = []
        for i in range(40):
            A = m.Agent({"name": "w%d" % i, "pack": "p", "packs": ["p"]}, {})
            A.owned = {"w%d.x" % i: {"pid": 1, "dead": True, "exit": "code 0"}}
            proc("w%d.x" % i, "dead")
            ags.append(A)
        stop, werr, nw = [False], [], [0]

        def waiter():
            k = 0
            while not stop[0]:
                try:
                    ags[k % len(ags)].op_wait({"op": "wait", "name": "x", "timeout": 0})
                    nw[0] += 1
                except Exception as e:
                    werr.append(repr(e))
                    return
                k += 1
                if k % len(ags) == 0:   # new keys again (the way every change to LOG is made: under log_lock)
                    with m.log_lock:
                        m.LOG["waits"].clear()

        def dump(path):
            if hasattr(m, "write_result"):
                return m.write_result(path)
            with m.log_lock:   # what main() did before
                json.dump(m.LOG, io.StringIO(), indent=1)
            return True
        th = threading.Thread(target=waiter, daemon=True)
        th.start()
        res, t_end, nd = [], time.monotonic() + 1.5, 0
        try:
            while time.monotonic() < t_end:
                res.append(dump(os.path.join(d, "result.json")))
                nd += 1
        except Exception as e:
            res.append("raised %r" % e)
        stop[0] = True
        th.join(3)
        bad_dir = dump(os.path.join(d, "no", "such", "dir", "r.json")) if hasattr(m, "write_result") else "none"
        check("review of 09070522c L-1 (in-process): the init's record dumped %d times while %d waits of 40 agents "
              "finished: every dump written, no wait failed; a dump that cannot be written returns False (does not "
              "raise, the exit code stays)" % (nd, nw[0]),
              all(r is True for r in res) and not werr and nw[0] > 100 and bad_dir is False,
              "dumps not written: %s; wait errors %s; unwritable path -> %r" % (
                  [r for r in res if r is not True][:2], werr[:2], bad_dir))

        # L-2 / L-3: a start counting its live procs slowly (outside the table lock); meanwhile an exit line for the
        # agent comes in, and kill / forget / list name the entry that is still starting
        A = m.Agent({"name": "t", "pack": "p", "packs": ["p"]}, {})
        A.owned = {"t.k%d" % i: {"pid": 100 + i} for i in range(10)}
        slow = threading.Event()

        def running(dn, v):
            slow.set()
            time.sleep(0.03)
            return True
        A.running = running
        out = {}

        def st():
            try:
                A.op_start({"op": "start", "pack": "p", "name": "x", "argv": ["/bin/true"]})
                out["start"] = "ok"
            except m.Bad as e:
                out["start"] = str(e)
        ts = threading.Thread(target=st, daemon=True)
        ts.start()
        slow.wait(2)
        t0 = time.monotonic()
        r = A.on_exit("t.k3", 103, "code 0", None)
        on_exit_ms = (time.monotonic() - t0) * 1000
        proc("t.x", "dead", "t")
        refused = {}
        for op in ("kill", "forget", "list"):
            try:
                getattr(A, "op_" + op)({"op": op, "name": "x"})
                refused[op] = "taken"
            except m.Bad as e:
                refused[op] = str(e)
            except Exception as e:
                refused[op] = "%s: %s" % (type(e).__name__, str(e)[:60])
        still = "t.x" in A.owned
        ts.join(3)
        after = ("t.x" in A.owned, A.inflight)
        check("review of 09070522c L-2 (in-process): while a start counts its 10 live procs (30 ms each, outside the "
              "table lock), an exit line for that agent is handled at once (< 20 ms)",
              r == "routed" and on_exit_ms < 20 and A.owned["t.k3"].get("dead") and
              out.get("start", "").startswith("you are not running") and after == (False, 0),
              "exit handled in %.1f ms (%s); start: %s; after it: entry %s, inflight %d" % (
                  on_exit_ms, r, out.get("start"), after[0], after[1]))

        # L-3: a start whose entry went away while it started does not put it back (no ghost)
        A2 = m.Agent({"name": "u", "pack": "p", "packs": ["p"]}, {})
        proc("u", "alive", "init")
        A2.load_pack = lambda pack: {}
        sj = m.start_json

        def gone(cfg, parent=None, who="init"):
            with A2.lock:
                A2.owned.pop(cfg["name"], None)   # stands for anything that drops the entry meanwhile
            return 1.0
        m.start_json = gone
        try:
            try:
                A2.op_start({"op": "start", "pack": "p", "name": "g", "argv": ["/bin/true"]})
                g = "ok"
            except m.Bad as e:
                g = str(e)
            m.start_json = lambda cfg, parent=None, who="init": 1.0
            ok_start = A2.op_start({"op": "start", "pack": "p", "name": "h", "argv": ["/bin/true"]})
        finally:
            m.start_json = sj
        ghost = "u.g" in A2.owned
        h = A2.owned.get("u.h", {})
        check("review of 09070522c L-3 (in-process): kill, forget and list by name refuse an entry still starting; a "
              "start whose entry went away while it started does not put it back (no ghost); a normal start still "
              "ends with its entry, not starting",
              still and all("still starting" in v for v in refused.values()) and not ghost and "gone" in g and
              ok_start.get("name") == "h" and h and not h.get("starting"),
              "while starting: %s; went away: ghost %s, %r; normal start %s -> %s" % (
                  json.dumps(refused), ghost, g, ok_start.get("name"), h))

        # L-4: the name is forgotten and started again between reading the state (dead) and marking
        A3 = m.Agent({"name": "v", "pack": "p", "packs": ["p"]}, {})
        old, new = {"pid": 1}, {"pid": 2}
        proc("v.y", "dead")
        pf, swap = m.pfile, [True]

        def pfile(dn, f):
            if dn == "v.y" and f == "state" and swap[0]:
                swap[0] = False
                with A3.lock:
                    A3.owned["v.y"] = new
            return pf(dn, f)
        m.pfile = pfile
        try:
            A3.owned = {"v.y": old}
            A3.op_list({"op": "list"})
            via_list = new.get("dead")
            swap[0], A3.owned = True, {"v.y": old}
            m.READER.resync_one(A3, "v.y", old) if m.READER.resync_one.__code__.co_argcount == 4 else \
                m.READER.resync_one(A3, "v.y")
            via_resync = new.get("dead")
        finally:
            m.pfile = pf
        check("review of 09070522c L-4 (in-process): list and the resync after lost events mark only the entry they "
              "read the state for, not a new one started under the name meanwhile",
              not via_list and not via_resync, "new entry marked dead by list %s, by resync %s" % (via_list, via_resync))

        # note: the status file split on \n only (a U+2028 inside a line does not start a new line)
        open(os.path.join(d, "status"), "w").write(
            "cmd: start x aos_ctl_error: SPOOF\naos_ctl_error: CommandUnknown real\n")
        try:
            m.ctl("start x")
            ce = "no error"
        except m.CtlError as e:
            ce = str(e)
        check("review of 09070522c, note (in-process): the daemon's error is taken from the status line that starts "
              "with aos_ctl_error: (split on \\n only, not U+2028)", "real" in ce and "SPOOF" not in ce, ce[:200])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def check_fairctl():
    """second review L-2: the init's FairCtl (loaded here, in this process): a caller that is interrupted while it
    waits for its turn must not leave its ticket taken -- the next caller still gets its turn"""
    import importlib.util
    import threading
    spec = importlib.util.spec_from_file_location("sinit_t", os.path.join(LAYERS, "sinit", "opt", "sinit", "sinit.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    F, gate, out = m.FairCtl(), threading.Event(), []
    ta = threading.Thread(target=F.run, args=("a", lambda: (gate.wait(5), out.append("a"))), daemon=True)
    ta.start()
    time.sleep(0.1)
    wait = F.cv.wait

    def bad(*x):   # b's wait is interrupted (as by an exception in cv.wait)
        if threading.current_thread().name == "fair-b":
            raise KeyboardInterrupt
        return wait(*x)
    F.cv.wait = bad

    def b():
        try:
            F.run("b", lambda: out.append("b"))
        except KeyboardInterrupt:
            out.append("b interrupted")
    tb = threading.Thread(target=b, name="fair-b", daemon=True)
    tb.start()
    tb.join(2)
    tc = threading.Thread(target=F.run, args=("c", lambda: out.append("c")), daemon=True)
    tc.start()
    time.sleep(0.1)
    gate.set()
    ta.join(2)
    tc.join(2)
    check("fair ctl: a caller interrupted while waiting for its turn does not block the ones after it (in-process test "
          "of the init's FairCtl)", out == ["b interrupted", "a", "c"], "order %s" % out)


def check_exec_cover():
    """T4 review L3, in this process: the init's exec_cover on a child pack's ns: the agent's pack has /.aos/kernel/exec ->
    the no-exec cover is added (once, also when the child has it already); no entry above -> no cover; a child that
    binds something else at /.aos/kernel/exec -> refused"""
    m = load_mod("sinit_cov", "sinit", "opt", "sinit", "sinit.py")
    cov = {"type": "bind", "src": "/.aos/pack/no-exec", "dst": "/.aos/kernel/exec"}
    base = [{"type": "bind", "src": "/.aos/pack/hide-dir", "dst": "/work/agent"}]
    got = [m.exec_cover(list(base), True), m.exec_cover(base + [cov], True), m.exec_cover(base + [cov], False),
           m.exec_cover(list(base), False)]
    refused = []
    for bad in ({"type": "bind", "src": "/work/c/mine", "dst": "/.aos/kernel/exec"},
                {"type": "bind", "src": "/work/c/mine", "dst": "/.aos//kernel/exec/"}):
        try:
            m.exec_cover(base + [bad], True)
            refused.append(False)
        except m.Bad as e:
            refused.append("/.aos/kernel/exec" in str(e))
    check("T4 review L3 (in-process): the init covers a child's /.aos/kernel/exec with the agent's no-exec when the agent has "
          "an entry (added if missing, once), leaves it out when not, refuses a child binding something else there",
          got == [base + [cov], base + [cov], base, base] and all(refused), str((got, refused)))


def check_entry_signals():
    """T4 review L4, in this process: the init's entry (entry.py) against a stand-in init on a socket here. While the
    proc runs, its output shows (copied as it grows); SIGINT / SIGTERM / SIGHUP: the proc is killed and forgotten
    through the socket, its output files removed, exit 128+N, no traceback"""
    import select
    import socket as so
    import threading
    entry = os.path.join(LAYERS, "sinit", "opt", "sinit", "entry.py")
    d = tempfile.mkdtemp(prefix=MARK + "-entry-")
    res = []
    try:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            sock = os.path.join(d, "sock%d" % sig)
            srv = so.socket(so.AF_UNIX, so.SOCK_STREAM)
            srv.bind(sock)
            srv.listen(8)
            ops, killed, outs = [], threading.Event(), (os.path.join(d, "o%d.out" % sig), os.path.join(d, "o%d.err" % sig))

            def serve(c):
                try:
                    serve1(c)
                except OSError:   # the entry went away
                    pass

            def serve1(c):
                f = c.makefile("rwb")
                for line in f:
                    req = json.loads(line)
                    ops.append(req.get("op"))
                    if req["op"] == "start":
                        with open(outs[0], "w") as o:
                            o.write("early-out\n")
                        open(outs[1], "w").close()
                        rep = {"ok": True, "name": req["name"], "stdout": outs[0], "stderr": outs[1]}
                    elif req["op"] == "wait":
                        rep = {"ok": True, "name": req["name"], "state": "dead", "exit": "signal 9"} \
                            if killed.wait(req.get("timeout", 10)) else {"ok": True, "state": "alive", "timed_out": True}
                    elif req["op"] == "kill":
                        killed.set()
                        rep = {"ok": True, "name": req["name"]}
                    else:
                        rep = {"ok": True, "name": req.get("name")}
                    f.write((json.dumps(rep) + "\n").encode())
                    f.flush()

            def accept():
                srv.settimeout(15)
                try:
                    while True:
                        c, _ = srv.accept()
                        threading.Thread(target=serve, args=(c,), daemon=True).start()
                except OSError:
                    pass
            threading.Thread(target=accept, daemon=True).start()
            p = subprocess.Popen([sys.executable, entry, "/bin/sleep", "30"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 env=dict(os.environ, AOS_REQ=sock, AOS_EXEC_PACK="tool"))
            first = b""
            try:
                if select.select([p.stdout], [], [], 5)[0]:
                    first = p.stdout.readline()   # the output shows while the proc still runs
            finally:
                end = time.monotonic() + 5
                while "wait" not in ops and time.monotonic() < end:
                    time.sleep(0.02)
                p.send_signal(sig)
                try:
                    out, err = p.communicate(timeout=15)
                except subprocess.TimeoutExpired:
                    p.kill()
                    out, err = p.communicate()
                srv.close()
            err = err.decode(errors="replace")
            ok = (p.returncode == 128 + sig and first == b"early-out\n" and "Traceback" not in err and "kill" in ops
                  and "forget" in ops and ops.index("forget") > ops.index("kill") and not any(map(os.path.exists, outs)))
            res.append((int(sig), ok, p.returncode, first, ops, err[-300:]))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    check("T4 review L4 (in-process): the init's entry shows the proc's output while it runs; on SIGINT, SIGTERM, "
          "SIGHUP it kills and forgets the proc through the socket, removes its output files, exits 128+N, no traceback",
          all(r[1] for r in res), str([r for r in res if not r[1]])[:1500])


def load_mod(name, *path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(LAYERS, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def check_lows():
    """third review L-1, L-3, L-4, L-5, in this process: the init's Agent (no daemon: a fake /aos folder) and the
    agent's client against a fake server"""
    import socket
    import threading
    m = load_mod("sinit_l", "sinit", "opt", "sinit", "sinit.py")
    d = tempfile.mkdtemp(prefix=MARK + "-low-")
    try:
        m.AOS = d

        def proc(dn, state=None, events=None):
            os.makedirs(os.path.join(d, "procs", dn, "cgroup"), exist_ok=True)
            if state is not None:
                open(os.path.join(d, "procs", dn, "state"), "w").write(state + "\n")
            if events is not None:
                open(os.path.join(d, "procs", dn, "cgroup", "cgroup.events"), "w").write(events)
        A = m.Agent({"name": "t", "pack": "p", "packs": ["p"]}, {})
        proc("t.a", "alive", "populated 1\nfrozen 0\n")
        proc("t.b", "dead", "populated 0\nfrozen 0\n")
        proc("t.c", "dead")                       # no cgroup.events
        proc("t.d")                               # no state
        proc("t.e", "dead", "populated 1\nfrozen 0\n")
        V = {k: {} for k in "abcde"}
        got = {k: A.running("t." + k, V[k]) for k in "abcde"}
        shutil.rmtree(os.path.join(d, "procs", "t.b"))
        got["b again, files gone"] = A.running("t.b", V["b"])
        want = {"a": True, "b": False, "c": True, "d": True, "e": True, "b again, files gone": False}
        check("L-4/L-5: a proc counts as done only when read as dead with populated 0 (unreadable counts as running); "
              "that answer is kept", got == want, json.dumps(got))

        calls = []
        A.running = lambda dn, v: calls.append(dn) or True
        req = {"op": "start", "pack": "p", "name": "x", "argv": ["/bin/true"]}
        A.owned = {"t.n%d" % i: {} for i in range(m.LIM["names"])}
        e1 = None
        try:
            A.op_start(req)
        except m.Bad as e:
            e1 = str(e)
        n1 = len(calls)
        A.owned = {"t.n%d" % i: {} for i in range(m.LIM["procs"] + 10)}
        e2 = None
        try:
            A.op_start(req)
        except m.Bad as e:
            e2 = str(e)
        check("L-5: start checks names before reading /aos, and the live count stops at the limit",
              n1 == 0 and "names kept" in (e1 or "") and len(calls) == m.LIM["procs"] and "too many procs" in (e2 or ""),
              "names full: %d reads, %r; %d owned: %d reads, %r" % (n1, e1, m.LIM["procs"] + 10, len(calls), e2))

        # L-3: when the last reply (or "idle") arrives, the slot is already free
        m.LIM.update(requests_per_conn=1, idle_s=0.3)
        A.owned = {}
        seen = []
        for send in (b'{"op": "list"}\n', b""):
            s1, s2 = socket.socketpair()
            with A.lock:
                A.conns += 1
            th = threading.Thread(target=A.conn_loop, args=(s1,), daemon=True)
            th.start()
            s2.settimeout(3)
            if send:
                s2.sendall(send)
            line = s2.recv(4096)
            with A.lock:
                seen.append((json.loads(line.split(b"\n")[0]), A.conns))
            th.join(3)
            s2.close()
        check("L-3: the init gives the connection slot back before its last line (closing reply, idle)",
              [c for _, c in seen] == [0, 0] and seen[0][0].get("closing") and "idle" in seen[1][0].get("error", "")
              and A.conns == 0, json.dumps(seen))

        # L-1: the client's own timeout drops the connection, nothing is sent again; the next request reconnects
        q = load_mod("aosreq_l", "agent", "opt", "agent", "aosreq.py")
        sp = os.path.join(d, "s")
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(sp)
        srv.listen(4)
        log = []

        def serve():
            c1, _ = srv.accept()           # takes the request, never answers
            c1.settimeout(5)
            b1 = b""
            while True:
                x = c1.recv(4096)
                if not x:
                    break
                b1 += x
            log.append(("first", b1.count(b"\n")))
            c2, _ = srv.accept()
            c2.settimeout(5)
            b2 = c2.recv(4096)
            c2.sendall(b'{"ok": true, "n": 2}\n')
            log.append(("second", b2.count(b"\n")))
            c2.close()
        th = threading.Thread(target=serve, daemon=True)
        th.start()
        P = q.Procs(sp, timeout=0.5)
        err = None
        try:
            P.ask(op="list")
        except OSError as e:
            err = type(e).__name__
        dropped = P.r is None
        rep = P.ask(op="list")
        th.join(3)
        srv.close()
        check("L-1: after its own timeout the client drops the connection and does not send again; the next request "
              "connects again and gets its own reply",
              err in ("TimeoutError", "timeout") and dropped and rep == {"ok": True, "n": 2} and
              log == [("first", 1), ("second", 1)] and P.reconnects == 1,
              "error %s, dropped %s, next reply %s, server saw %s, reconnects %d" % (err, dropped, rep, log,
                                                                                      P.reconnects))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def checks_evil(E, I):
    for t in E.get("tests", []):
        check("attack: " + t["name"], t["ok"], t.get("detail", ""))
    check("the malicious agent made all %d attempts and did not crash" % EVIL_TESTS,
          len(E.get("tests", [])) == EVIL_TESTS and not E.get("errors"),
          "%d attempts; errors %s" % (len(E.get("tests", [])), E.get("errors")))
    P = I.get("procs", {})
    legit = {"evil.sig", "evil.probe", "evil.last"} | {"evil.c%d" % i for i in range(16)} | \
        {"evil.b%d" % i for i in range(16)} | {"evil.bafter"} | \
        {"evil.t25", "evil.t26", "evil.t27", "evil.sleeper", "evil.tq", "evil.wd"}   # the wait tests
    ev = {k: v for k, v in P.items() if k.startswith("evil.") and not re.fullmatch(r"evil\.h\d+-\d+", k)}
    hogs = {k: v for k, v in P.items() if re.fullmatch(r"evil\.h\d+-\d+", k)}
    bad = {k: (v.get("parent"), v.get("pack")) for k, v in ev.items()
           if k not in legit or v.get("parent") != "evil" or v.get("pack") != "evil-tool"}
    bad.update({k: (v.get("parent"), v.get("pack")) for k, v in hogs.items()
                if v.get("parent") != "evil" or v.get("pack") != "evil-slow"})
    others = sorted(k for k in P if k not in ev and k not in hogs and not k.startswith(("agent.", "peer.")) and
                    k not in ("agent", "evil", "peer"))
    check("seen from the init: only the malicious agent's legal starts happened (evil-tool / evil-slow pack, parent "
          "evil); no top-level proc besides the three agents", len(ev) == len(legit) and not bad and not others,
          "%d started; wrong %s; others %s" % (len(ev), bad or "none", others or "none"))
    pr = I.get("peers_refused", {})
    if isinstance(pr, list):   # an older sinit.py: one global list
        pr = {"?": {"n": len(pr), "first": pr, "last": []}}
    ent = [e for k, v in pr.items() if k != "agent" for e in v.get("first", []) + v.get("last", [])]
    # the probe must be there; anything else refused must be from the malicious agent's own pack (e.g. a connection
    # left in the backlog by a proc that was gone before the init took it: cgroup "?")
    # T4 (11-30): the agent's own socket has exactly one refused peer on purpose: its narrower child kidx running a
    # copy of the entry (checks_t4); nothing else from any agent
    ag = pr.get("agent", {})
    check("seen from the init: refused peers only at the malicious agent's socket: the probe started in its pack, "
          "and nothing from another agent (besides the T4 check's one, the agent's own child kidx)",
          set(pr) <= {"evil", "agent"} and "evil" in pr and any("/p-evil.probe-" in e.get("cgroup", "") for e in ent) and
          all("/p-evil." in e.get("cgroup", "") or e.get("cgroup") == "?" for e in ent) and
          ag.get("n") == 1 and all("/p-agent.kidx-" in e.get("cgroup", "") for e in ag.get("first", []) + ag.get("last", [])),
          json.dumps({k: {"n": v.get("n"), "first": v.get("first", [])[:2]} for k, v in pr.items()})[:300])
    check("the init survived: no errors inside it (nor in its request handling), the malicious agent ended normally",
          not I.get("errors") and not I.get("handler_errors") and
          I.get("agents", {}).get("evil", {}).get("exit") == "code 0",
          "errors %s; handler errors %s; evil %s" % (I.get("errors"), I.get("handler_errors"),
                                                     I.get("agents", {}).get("evil")))
    rj = I.get("rejected", {})
    odd = [k for k in rj if re.search(r"z0000|q\d|\\u|[^ -~]", k)]
    check("the init's log stays small: refusal counts keyed by fixed reasons (no request text in the keys), "
          "at most 40 keys", len(rj) <= 40 and not odd, "%d keys; with request text: %s" % (len(rj), odd[:3]))


def checks_overlap(E, I, PE, T):
    seen = json.dumps({"seen": E.get("seen"), "replies": E.get("replies")})
    check("the malicious agent sees no host path: none in its environment, no /packs, none in the init's replies",
          E.get("seen") is not None and T not in seen and os.path.dirname(T) + "/" + MARK not in seen and
          not E.get("seen", {}).get("packs_exists", True),
          "host temp folder %s in what it saw: %s; /packs %s; %d replies" % (
              T, T in seen, (E.get("seen") or {}).get("packs_exists"), len(E.get("replies") or [])))
    st = (PE.get("sleeper_at_end") or {}).get("state")
    check("the peer agent ran next to it to the end: its sleeper still alive after the kill attempts, exit 0",
          not PE.get("errors") and st == "alive" and I.get("agents", {}).get("peer", {}).get("exit") == "code 0",
          "sleeper %s; errors %s; peer %s" % (st, PE.get("errors"), I.get("agents", {}).get("peer")))
    poll = PE.get("poll") or {}
    check("connection age limit (%d s here): the peer polls list every 0.25 s across it through one client; every "
          "request got its own reply, the client connected again when the init closed" % CONN_S,
          poll.get("n", 0) >= 15 and not poll.get("bad") and poll.get("reconnects", 0) >= 1 and not PE.get("errors"),
          "%s requests, %s reconnects, wrong replies %s; peer errors %s" % (
              poll.get("n"), poll.get("reconnects"), poll.get("bad", [])[:2], PE.get("errors")))
    # the wait op next to the malicious agent
    win, got = E.get("wait_window") or [0, 0], E.get("wait_got") or {}
    el = (I.get("reader") or {}).get("exit_log") or []
    theirs = {dn: t for dn, t in el if dn in ("peer.t25", "peer.t26", "peer.t27")}
    inside = [dn for dn, t in theirs.items() if win[0] <= t <= win[1]]
    mine_to = [n for n in ("t25", "t26", "t27") if (got.get(n) or [{}])[0].get("timed_out")]
    check("an agent never hears of another agent's procs: the peer's t25..t27 ended while the malicious agent waited "
          "on its own t25..t27 (same short names); its waits all timed out",
          len(inside) >= 1 and len(mine_to) == 3,
          "peer's ended inside the window: %s of %s; evil's timed out: %s" % (inside, sorted(theirs), mine_to))
    pw = PE.get("waits") or []
    lat = sorted(x[4] for x in pw if x[4] is not None)
    check("the peer waits for each of its procs while the malicious agent holds waits and floods: every wait dead "
          "with code 0, exit -> notified median < 50 ms, max < 1000 ms",
          len(pw) >= 20 and all(x[1] == "dead" and x[2] == "code 0" for x in pw) and lat and
          lat[len(lat) // 2] < 50 and lat[-1] < 1000,
          "%d waits; not dead/code 0: %s; latency median %s, p90 %s, max %s ms" % (
              len(pw), [x for x in pw if x[1] != "dead" or x[2] != "code 0"][:2], lat[len(lat) // 2] if lat else None,
              lat[int(len(lat) * 0.9)] if lat else None, lat[-1] if lat else None))
    rd = I.get("reader") or {}
    lags = sorted(rd.get("lag_ms") or [0])
    check("the init's events reader was never held up by the agents: daemon time of an event -> the init has read "
          "it, max < 250 ms over the whole run", rd.get("max_lag_ms", 1e9) < 250 and not rd.get("lost"),
          "%d lines; lag median %s ms, p90 %s, max %s; lost %s" % (
              rd.get("lines", 0), lags[len(lags) // 2], lags[int(len(lags) * 0.9)], rd.get("max_lag_ms"),
              rd.get("lost")))
    P = I.get("procs", {})
    hog = sorted(v.get("start_ms") or 0 for k, v in P.items() if re.fullmatch(r"evil\.h\d+-\d+", k))
    ps = sorted(PE.get("start_ms", []))
    bound = 1.5 * (hog[-1] if hog else 0) + 100
    hm = hog[len(hog) // 2] if hog else 0
    p90 = ps[int(len(ps) * 0.9)] if ps else 1e9
    cw = I.get("ctl_turns", {})
    check("fair ctl (the init's record): while one of the peer's ctl writes waited, at most 1 write of another agent "
          "went first (the malicious agent has 4 connections busy)",
          cw.get("peer", {}).get("n", 0) >= 5 and cw.get("peer", {}).get("max_others_first", 99) <= 1 and
          cw.get("evil", {}).get("n", 0) >= 4, json.dumps(cw)[:300])
    check("fair ctl (seen by the peer): each of its starts waits at most for about one of the malicious agent's "
          "(max < 1.5 x its longest ctl hold + 100 ms; p90 < 2 x its median hold + 30 ms)",
          len(hog) >= 4 and len(ps) >= 5 and ps[-1] < bound and p90 < 2 * hm + 30,
          "peer starts %d: median %s, p90 %s, max %s ms; evil ctl holds %d: median %s, max %s ms; bound %.0f ms" % (
              len(ps), ps[len(ps) // 2] if ps else None, p90, ps[-1] if ps else None, len(hog),
              hog[len(hog) // 2] if hog else None, hog[-1] if hog else None, bound))


if __name__ == "__main__":
    sys.exit(main())
