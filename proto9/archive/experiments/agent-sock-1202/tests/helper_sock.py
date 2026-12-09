#!/usr/bin/env python3
"""Shared by the tests moved from test_agentd.py: an agent driven through its directory (sock, tools, pipes).

Requests go to DIR/sock (DIR = the agent's directory or its use link), unlike helper.request, which takes the
socket path. Importing this makes a test XDG_RUNTIME_DIR (XDG) for the whole process and removes it at exit."""
import asyncio
import atexit
import json
import os
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import types

sys.dont_write_bytecode = True                        # no __pycache__ in the repo
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper import HERE, wait_for, wipe  # noqa: E402,F401  (helper puts HERE on sys.path)
import fakellm  # noqa: E402,F401
import core.text  # noqa: E402
from core import agent as _agent, brain_fake, brain_http, definition, errors, fifo, install, main as _main  # noqa
from core import call as _call, place_agent, place_proc, settings as _settings  # noqa: E402
# Round 7 split agentd.py into core/ and parts/; the moved tests still say agentd.NAME (this namespace).
agentd = types.SimpleNamespace(
    Agent=_agent.Agent, FakeBrain=brain_fake.FakeBrain, HttpBrain=brain_http.HttpBrain, BrainError=errors.BrainError,
    SetupError=errors.SetupError, jline=core.text.jline, proc_start=place_agent.proc_start, main=_main.main,
    parse_autosave=definition.parse_autosave, MARKER=place_proc.MARKER, MARKER_TEXT=place_proc.MARKER_TEXT,
    DIR_MODE=place_proc.DIR_MODE, DECL_DIRS=install.DECL_DIRS, MAX_LINE=_call.MAX_LINE,
    FIFO_FLUSH_S=fifo.FIFO_FLUSH_S, DEFAULT_SYSTEM=_settings.DEFAULT_SYSTEM,
    TOOL_NAMES=("say", "ask", "ctl", "history.out", "state.json.out", "state.out"), FIFO_NAMES=("say.in", "ctl.in"))

core.text.quiet = True                                # keep the in-process agent quiet

# where test directories go: $AGENTD_TEST_TMP, else the system temp directory ($TMPDIR, usually /tmp)
SCRATCH = os.environ.get("AGENTD_TEST_TMP") or os.path.join(tempfile.gettempdir(), "agentd-tests-%d" % os.getuid())
os.makedirs(SCRATCH, exist_ok=True)
# per-process directories of the tests go under a test XDG_RUNTIME_DIR, never the real one
XDG = tempfile.mkdtemp(prefix="xdg-", dir=SCRATCH)
for k in ("OPENAI_BASE_URL", "OPENAI_API_KEY", "AOS_AGENT_MODEL"):
    os.environ.pop(k, None)                           # the in-process agents read the environment too
os.environ["XDG_RUNTIME_DIR"] = XDG
ENV = dict(os.environ)
ENV["PYTHONDONTWRITEBYTECODE"] = "1"
PROC_BASE = os.path.join(XDG, "aos", "proc")
atexit.register(lambda: os.path.isdir(XDG) and wipe(XDG))


def old_tools(names):
    """A directory listing, sorted, without the tools of parts added after round 7: these tests check that the
    round-7 tools are there and that sock and pipes come and go as before, not that nothing else is there."""
    return sorted(n for n in names if n in agentd.TOOL_NAMES or n == "sock" or n.endswith(".in") or n[:1] == ".")


def request(d, obj, raw=None, timeout=10):
    """Send one request to d/sock; return the list of reply objects."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        s.connect(os.path.join(d, "sock"))
        s.sendall(raw if raw is not None else (json.dumps(obj) + "\n").encode())
        with s.makefile("rb") as f:
            return [json.loads(line) for line in f]


def ctl(d, cmd, timeout=10):
    return request(d, {"op": "ctl", "cmd": cmd}, timeout=timeout)


def state(d):
    return ctl(d, "state")[-1]


def dump(d):
    return [x["dump"] for x in ctl(d, "dump") if "dump" in x]


def users(d):
    return [r["msg"]["content"] for r in dump(d) if r["msg"]["role"] == "user"]


def users_in_file(path):
    return [json.loads(x)["msg"]["content"] for x in slurp(path).splitlines()[1:]
            if json.loads(x)["msg"]["role"] == "user"]


def leftovers(tmp):
    """PIDs of live processes whose command line mentions tmp or whose working directory is inside it."""
    pids = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        if int(pid) == os.getpid() or not alive(int(pid)):
            continue
        try:
            with open("/proc/%s/cmdline" % pid, "rb") as f:
                hit = tmp.encode() in f.read()
            hit = hit or (os.readlink("/proc/%s/cwd" % pid) + "/").startswith(tmp + "/")
        except OSError:
            continue
        if hit:
            pids.append(int(pid))
    return pids


def kill_marked(marker):
    """SIGKILL processes whose command line contains marker (for addCleanup)."""
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open("/proc/%s/cmdline" % pid, "rb") as f:
                if marker.encode() in f.read().replace(b"\0", b" ") and int(pid) != os.getpid():
                    os.kill(int(pid), signal.SIGKILL)
        except OSError:
            pass


def mark(d):
    """Make d look like a directory agentd set up before (its marker), so planted leftovers are accepted."""
    os.makedirs(os.path.join(d, ".aos"), exist_ok=True)
    with open(os.path.join(d, agentd.MARKER), "wb") as f:
        f.write(agentd.MARKER_TEXT)


def slurp(path):
    with open(path) as f:
        return f.read()


def alive(pid):
    try:
        with open("/proc/%d/stat" % pid) as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except (FileNotFoundError, ProcessLookupError):  # gone, also between open and read
        return False


def wait_up(d, secs=10, proc=None):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        if proc is not None and proc.poll() is not None:
            raise AssertionError("agent exited with %s" % proc.returncode)
        try:
            return state(d)
        except (OSError, ValueError, IndexError):
            time.sleep(0.02)
    raise AssertionError("agent in %s did not come up" % d)


def snapshot(d):
    """name -> (kind, mode, size, mtime_ns, inode) for everything under d."""
    out = {}
    for root, dirs, files in os.walk(d):
        for n in dirs + files:
            p = os.path.join(root, n)
            st = os.lstat(p)
            out[os.path.relpath(p, d)] = (stat.S_IFMT(st.st_mode), stat.S_IMODE(st.st_mode), st.st_size,
                                          st.st_mtime_ns, st.st_ino)
    return out


class Watch:
    """inowatch.py (write mode, recursive) on a directory; .events() = the event lines seen."""

    def __init__(self, d, log):
        self.d, self.log, self.stop = d, log, log + ".stop"

    def __enter__(self):
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, "inowatch.py"), "--mode", "write",
                                   "--seconds", "120", "--stop", self.stop, "--out", self.log, self.d], env=ENV)
        wait_for(lambda: os.path.exists(self.log) and os.path.getsize(self.log) > 0, what="inowatch")
        return self

    def __exit__(self, *exc):
        time.sleep(0.3)
        open(self.stop, "w").close()
        self.p.wait(10)

    def events(self):
        """['MASK path', ...]"""
        with open(self.log) as f:
            return ["%s %s" % (x[2], x[4]) for x in (line.rstrip("\n").split("\t") for line in f
                                                     if not line.startswith("#"))]


def cpu_ns(pid):
    with open("/proc/%d/schedstat" % pid) as f:
        return int(f.read().split()[0])


def threads(pid):
    with open("/proc/%d/status" % pid) as f:
        return int(next(line.split()[1] for line in f if line.startswith("Threads:")))


class InProc:
    """Run an Agent with an in-process brain on a thread."""

    def __init__(self, d, brain, **kw):
        self.agent = agentd.Agent(d, brain, cwd=kw.pop("cwd", os.path.dirname(d)), **kw)
        self.d = d

    def __enter__(self):
        self.agent.setup()
        self.thread = threading.Thread(target=lambda: asyncio.run(self.agent.serve()), daemon=True)
        self.thread.start()
        wait_up(self.d)
        return self

    def __exit__(self, *exc):
        if self.thread.is_alive():
            try:
                ctl(self.d, "stop")
            except OSError:
                pass
            self.thread.join(10)
        assert not self.thread.is_alive()


def call(name, fn_args, cid="c1"):
    return {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(fn_args)}}


def put(path, data):
    """Write to a named pipe the way a caller would (open, write, close)."""
    fd = os.open(path, os.O_WRONLY)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def write_json(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f)


def message_problems(msgs):
    """What an OpenAI-style endpoint would refuse: every assistant tool call answered by exactly one tool message
    right after it, in order; no tool message without a call."""
    probs, pending = [], []
    for i, m in enumerate(msgs):
        if m["role"] == "tool":
            if not pending:
                probs.append("%d: tool message without a call" % i)
            elif m.get("tool_call_id") != pending.pop(0):
                probs.append("%d: tool message for the wrong call" % i)
            continue
        if pending:
            probs.append("%d: %s while %d calls are unanswered" % (i, m["role"], len(pending)))
            pending = []
        if m["role"] == "assistant" and m.get("tool_calls"):
            pending = [c["id"] for c in m["tool_calls"]]
    if pending:
        probs.append("end: %d calls unanswered" % len(pending))
    return probs


KIND = {stat.S_IFREG: "file", stat.S_IFDIR: "dir", stat.S_IFSOCK: "sock", stat.S_IFIFO: "fifo"}
