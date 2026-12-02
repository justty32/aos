#!/usr/bin/env python3
"""test_agentd.py - unit tests for agentd.py: in-process fake brain, a local fake /chat/completions server, subprocess runs."""
import asyncio
import json
import os
import shutil
import signal
import socket
import ssl
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.dont_write_bytecode = True                        # no __pycache__ in the repo
sys.path.insert(0, HERE)
import agentd  # noqa: E402
import fakellm  # noqa: E402

agentd.log = lambda msg: None                         # keep the in-process agent quiet

# where test directories go: $AGENTD_TEST_TMP, else the system temp directory ($TMPDIR, usually /tmp)
SCRATCH = os.environ.get("AGENTD_TEST_TMP") or os.path.join(tempfile.gettempdir(), "agentd-tests-%d" % os.getuid())
ENV = {k: v for k, v in os.environ.items() if k not in ("OPENAI_BASE_URL", "OPENAI_API_KEY", "AOS_AGENT_MODEL")}
ENV["PYTHONDONTWRITEBYTECODE"] = "1"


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


def wipe(d):
    """rm -rf for a tree with read-only directories."""
    for root, dirs, files in os.walk(d):
        os.chmod(root, 0o700)
        for n in dirs:
            if not os.path.islink(os.path.join(root, n)):
                os.chmod(os.path.join(root, n), 0o700)
    shutil.rmtree(d)


def slurp(path):
    with open(path) as f:
        return f.read()


def alive(pid):
    try:
        with open("/proc/%d/stat" % pid) as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def wait_for(pred, secs=5, what="condition"):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        v = pred()
        if v:
            return v
        time.sleep(0.02)
    raise AssertionError("timed out waiting for %s" % what)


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


class Base(unittest.TestCase):
    def setUp(self):
        os.makedirs(SCRATCH, exist_ok=True)
        self.tmp = tempfile.mkdtemp(prefix="t-", dir=SCRATCH)
        self.d = os.path.join(self.tmp, "bob")
        self.procs = []
        self._llm = None

    def tearDown(self):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
            p.communicate()
        for pid in leftovers(self.tmp):                  # should be none; see test_sigkill_leaves_no_child
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if self._llm:
            self._llm.stop()
        wipe(self.tmp)

    @property
    def llm(self):
        if self._llm is None:
            self._llm = fakellm.FakeLLM().start()
        return self._llm

    def http_brain(self, **kw):
        return agentd.HttpBrain(kw.pop("url", self.llm.url), kw.pop("model", "fake-model"), **kw)

    def start_proc(self, *extra, url=None, env=None, stderr=None, session=False, cwd=None):
        """Run agentd.py as its own process against the fake /chat/completions server; its cwd is self.tmp."""
        e = dict(ENV, **(env or {}))
        args = [sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d]
        if "--brain" not in extra:
            args += ["--llm-url", url or self.llm.url, "--model", "fake-model"]
        err = stderr if stderr is not None else open(os.path.join(self.tmp, "agentd.err"), "a")
        try:
            p = subprocess.Popen(args + list(extra), env=e, stderr=err, stdin=subprocess.DEVNULL,
                                 start_new_session=session, cwd=cwd or self.tmp)
        finally:
            if stderr is None:
                err.close()
        self.procs.append(p)
        return p

    def err(self):
        try:
            return slurp(os.path.join(self.tmp, "agentd.err"))
        except OSError:
            return ""

    def tool(self, name, *args, cwd=None, timeout=20, **kw):
        kw.setdefault("stdin", subprocess.DEVNULL)
        return subprocess.run([os.path.join(self.d, name), *args], cwd=cwd or self.tmp, capture_output=True,
                              text=True, timeout=timeout, env=ENV, **kw)

    def p(self, name):
        return os.path.join(self.d, name)

    def ask_bg(self, text):
        a = subprocess.Popen([self.p("ask"), text], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env=ENV)
        self.procs.append(a)
        return a


KIND = {stat.S_IFREG: "file", stat.S_IFDIR: "dir", stat.S_IFSOCK: "sock", stat.S_IFIFO: "fifo"}


class TestLayout(Base):
    def test_layout_and_permissions(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(sorted(os.listdir(self.d)), [".aos", "ask", "ctl", "ctl.in", "history.out", "save",
                                                          "say", "say.in", "sock", "state.out"])

            def km(n):
                st = os.lstat(self.p(n))
                return KIND[stat.S_IFMT(st.st_mode)], oct(stat.S_IMODE(st.st_mode))
            self.assertEqual(km("."), ("dir", "0o500"))
            for t in agentd.TOOL_NAMES:                       # tools: owner read+execute, no write
                self.assertEqual(km(t), ("file", "0o500"), t)
                self.assertTrue(os.access(self.p(t), os.X_OK) and not os.access(self.p(t), os.W_OK), t)
                with open(self.p(t), "rb") as f:
                    self.assertEqual(f.readline(), b"#!%s -I\n" % sys.executable.encode())
            self.assertEqual(km("sock"), ("sock", "0o600"))
            for f in agentd.FIFO_NAMES:                       # write-only named pipes
                self.assertEqual(km(f), ("fifo", "0o200"), f)
                self.assertEqual([os.access(self.p(f), m) for m in (os.R_OK, os.W_OK, os.X_OK)],
                                 [False, True, False], f)
            for n in agentd.DECL_DIRS:
                self.assertEqual(km(n), ("dir", "0o500"), n)
            self.assertEqual(km("save"), ("dir", "0o700"))
            self.assertEqual(os.listdir(self.p("save")), [])
            self.assertEqual(km(agentd.MARKER), ("file", "0o400"))      # "set up by agentd"
            self.assertEqual(slurp(self.p(agentd.MARKER)).encode(), agentd.MARKER_TEXT)
            decl = ".aos/decl/aos/"
            for n in ("name", "description", "util/suffix/in", "util/suffix/out"):
                self.assertEqual(km(decl + n), ("file", "0o400"), n)
            self.assertEqual(slurp(self.p(decl + "name")), "bob\n")
            self.assertIn(".in is a write-only delivery target", slurp(self.p(decl + "util/suffix/in")))
            self.assertIn(".out is a tool that prints", slurp(self.p(decl + "util/suffix/out")))
            desc = slurp(self.p(decl + "description"))
            for word in ("say TEXT", "ask TEXT", "ctl CMD", "autosave SECONDS", "cancel", "history.out",
                         "state.out", "say.in", "ctl.in", "sock", '"op": "ctl"',
                         "Nothing is written to disk unless you ask", "the whole conversation is gone",
                         "save [DIR]", "load [DIR]", "(save/ unless the agent was started with --save-dir",
                         "no limit", "(cwd in ctl state)", "4096 bytes", "more than\n  1 second", "not writable", "5 local"):
                self.assertIn(word, desc)
            self.assertNotIn(self.tmp, desc)                  # no absolute paths
            r = subprocess.run("echo x > %s" % self.p("new-file"), shell=True, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)              # nobody can create files in the directory
            ctl(self.d, "save")
            self.assertEqual(km("save/saved.jsonl"), ("file", "0o400"))
        self.assertEqual(sorted(os.listdir(self.d)),          # sock and pipes removed on a clean stop
                         [".aos", "ask", "ctl", "history.out", "save", "say", "state.out"])
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)
        r = subprocess.run("echo hello > %s" % self.p("say.in"), shell=True, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)                  # fails loudly instead of creating a plain file
        self.assertIn("ermission denied", r.stderr)
        self.assertFalse(os.path.lexists(self.p("say.in")))

    def test_refuses_foreign_or_open_directory(self):
        os.makedirs(self.d)
        os.chmod(self.d, 0o770)
        with self.assertRaises(agentd.SetupError) as cm:
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertIn("writable by group or others", str(cm.exception))
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o770)          # left alone
        os.chmod(self.d, 0o755)
        with InProc(self.d, agentd.FakeBrain()):                # 0755 is fine; it becomes 0500
            self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", "/", "--brain", "echo"],
                           capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not by you", r.stderr)

    def test_config_needs_url_and_model(self):
        base = [sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d]
        r = subprocess.run(base, capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 1)
        self.assertIn("--llm-url URL or set OPENAI_BASE_URL", r.stderr)
        self.assertIn("--model NAME or set AOS_AGENT_MODEL", r.stderr)
        r = subprocess.run(base + ["--llm-url", "http://x/v1"], capture_output=True, text=True, env=ENV)
        self.assertNotIn("OPENAI_BASE_URL", r.stderr)
        self.assertIn("AOS_AGENT_MODEL", r.stderr)
        r = subprocess.run(base + ["--llm-url", "ftp://x", "--model", "m"], capture_output=True, text=True, env=ENV)
        self.assertIn("must look like http://", r.stderr)
        self.assertFalse(os.path.exists(self.d))               # nothing made when the config is wrong
        r = subprocess.run(base + ["--llm-timeout", "nan", "--brain", "echo"], capture_output=True, text=True,
                           env=ENV)
        self.assertEqual(r.returncode, 2)
        p = self.start_proc("--brain", "echo", env={"OPENAI_BASE_URL": self.llm.url, "AOS_AGENT_MODEL": "m"})
        wait_up(self.d, proc=p)
        self.tool("ctl", "stop")
        p.wait(10)
        # environment variables are used when the options are absent; the key becomes a Bearer header
        p = subprocess.Popen(base, env=dict(ENV, OPENAI_BASE_URL=self.llm.url, AOS_AGENT_MODEL="env-model",
                                            OPENAI_API_KEY="k-1"), stderr=subprocess.DEVNULL, cwd=self.tmp)
        self.procs.append(p)
        wait_up(self.d, proc=p)
        self.assertEqual(self.tool("ask", "hi").stdout, "fake: hi\n")
        req = self.llm.requests[-1]
        self.assertEqual((req["path"], req["auth"], req["body"]["model"], req["body"]["stream"]),
                         ("/v1/chat/completions", "Bearer k-1", "env-model", False))
        self.tool("ctl", "stop")
        p.wait(10)
        p = self.start_proc("--model", "opt-model", env={"AOS_AGENT_MODEL": "env-model"})   # options win
        wait_up(self.d, proc=p)
        self.tool("ask", "hi")
        self.assertEqual((self.llm.requests[-1]["body"]["model"], self.llm.requests[-1]["auth"]), ("opt-model", None))
        self.tool("ctl", "stop")
        p.wait(10)


class TestTools(Base):
    def test_say_ask_ctl_tools(self):
        with InProc(self.d, agentd.FakeBrain()):
            r = self.tool("say", "hello")
            self.assertEqual((r.returncode, r.stdout), (0, "1\n"))
            r = self.tool("ask", "how", "are", "you")
            self.assertEqual((r.returncode, r.stdout), (0, "echo: how are you\n"))
            st = json.loads(self.tool("ctl", "state").stdout)
            self.assertEqual((st["stage"], st["queue"], st["turns"], st["autosave"], st["dirty"]),
                             ("idle", 0, 2, None, True))
            r = subprocess.run([self.p("ask")], input="from stdin", capture_output=True, text=True, env=ENV)
            self.assertEqual(r.stdout, "echo: from stdin\n")
            lines = [json.loads(x) for x in self.tool("ctl", "dump").stdout.splitlines()]
            self.assertEqual([(x["turn"], x["msg"]["role"]) for x in lines],
                             [(1, "user"), (1, "assistant"), (2, "user"), (2, "assistant"),
                              (3, "user"), (3, "assistant")])
            self.assertEqual(self.tool("ctl").returncode, 2)                     # no command
            r = self.tool("ctl", "dance")
            self.assertEqual(r.returncode, 1)
            self.assertIn("save [DIR], load [DIR], dump, state, cancel, stop, autosave", r.stderr)
            for bad in (["autosave"], ["autosave", "-1"], ["autosave", "0.5"], ["autosave", "soon"], ["dump", "now"]):
                self.assertEqual(self.tool("ctl", *bad).returncode, 1, bad)
            self.assertEqual(self.tool("ctl", "autosave", "30").stdout,
                             "autosave every 30 s (only when there is something new)\n")
            self.assertEqual(self.tool("ctl", "autosave", "off").stdout, "autosave off\n")
            self.assertEqual(self.tool("ctl", "cancel").stdout, "no turn in progress; nothing cancelled\n")
            self.assertEqual(self.tool("state.out", "x").returncode, 2)
            r = self.tool("ctl", "stop")
            self.assertEqual((r.returncode, r.stdout), (0, "stopped\n"))
        self.assertFalse(os.path.exists(self.p("sock")))
        self.assertFalse(os.path.exists(self.p("save/saved.jsonl")))        # stop without autosave: no save

    def test_tool_arguments_and_input(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(self.tool("say", "what", "does", "-h", "mean").stdout, "1\n")
            self.assertEqual(self.tool("say", "grep", "-v", "foo").stdout, "2\n")
            self.assertEqual(self.tool("ask", "--", "-v").stdout, "echo: -v\n")
            r = self.tool("ask", "-v", "--", "-h")
            self.assertEqual(r.stdout, "echo: -h\n")
            self.assertIn('"event": "started"', r.stderr)
            self.assertEqual(self.tool("ask", "--help me please").returncode, 2)     # unknown option
            self.assertIn("usage: ask", self.tool("ask", "-h", "ignored").stdout)
            self.assertEqual(self.tool("ctl", "--", "state").returncode, 0)
            self.assertEqual(self.tool("ctl", "-v", "save").returncode, 2)          # -v is for say/ask
            wait_for(lambda: state(self.d)["turns"] == 4, what="4 turns")
            self.assertEqual(users(self.d), ["what does -h mean", "grep -v foo", "-v", "-h"])
            r = subprocess.run([self.p("say"), b"caf\xe9"], capture_output=True, env=ENV)
            self.assertEqual((r.returncode, r.stderr), (2, b"say: error: an argument is not valid UTF-8 text\n"))
            r = subprocess.run([self.p("say")], input=b"caf\xe9", capture_output=True, env=ENV)
            self.assertEqual((r.returncode, r.stderr), (2, b"say: error: stdin is not valid UTF-8 text\n"))
            r = subprocess.run([self.p("say")], input=b"x" * 3000000, capture_output=True, env=ENV, timeout=20)
            self.assertEqual(r.returncode, 1)                                       # the agent's own BadRequest
            self.assertIn(b"say: error: BadRequest: request line longer than 1048576 bytes", r.stderr)
            self.assertEqual(len(users(self.d)), 4)

    def test_tools_from_odd_places(self):
        with InProc(self.d, agentd.FakeBrain()):
            r = subprocess.run([self.p("ask"), "x"], cwd="/", capture_output=True, text=True, env=ENV)
            self.assertEqual(r.stdout, "echo: x\n")
            rel = os.path.relpath(self.p("state.out"), self.tmp)
            r = subprocess.run(["./" + rel], cwd=self.tmp, capture_output=True, text=True, env=ENV)
            self.assertEqual(r.returncode, 0)
            link = os.path.join(self.tmp, "bob-ask")
            os.symlink(self.p("ask"), link)
            r = subprocess.run([link, "via link"], cwd="/", capture_output=True, text=True, env=ENV)
            self.assertEqual(r.stdout, "echo: via link\n")
            unread = os.path.join(self.tmp, "unreadable")
            os.mkdir(unread, 0o111)
            r = subprocess.run([self.p("state.out")], cwd=unread, capture_output=True, text=True, env=ENV)
            self.assertEqual((r.returncode, r.stderr), (0, ""))
            gone = os.path.join(self.tmp, "gone")
            os.mkdir(gone)
            r = subprocess.run("cd %s && rmdir %s && %s" % (gone, gone, self.p("state.out")), shell=True,
                               capture_output=True, text=True, env=ENV)
            self.assertEqual(r.returncode, 0, r.stderr)
            # a json.py dropped next to the tools is never imported (python3 -I, and sys.path[0] removed)
            os.chmod(self.d, 0o700)
            with open(self.p("json.py"), "w") as f:
                f.write("raise SystemExit('planted json.py was imported')\n")
            for argv in ([self.p("ask"), "isolated"], [sys.executable, self.p("ask"), "isolated"]):
                r = subprocess.run(argv, capture_output=True, text=True, env=ENV)
                self.assertEqual((r.returncode, r.stdout), (0, "echo: isolated\n"), r.stderr)
            os.unlink(self.p("json.py"))
            os.chmod(self.d, 0o500)
        r = self.tool("state.out")
        self.assertEqual(r.returncode, 3)
        self.assertIn("not running", r.stderr)
        self.assertEqual(self.tool("say").returncode, 2)

    def test_out_tools_and_closed_stdout(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.tool("ask", "one")
            self.tool("ask", "two")
            out = os.path.join(self.tmp, "history.jsonl")
            for _ in range(2):                                # bob/history.out >> history.jsonl, from /
                subprocess.run("%s >> %s" % (self.p("history.out"), out), shell=True, cwd="/", check=True, env=ENV)
            lines = [json.loads(x) for x in slurp(out).splitlines()]
            self.assertEqual(len(lines), 8)
            self.assertEqual(lines[:4], lines[4:])
            self.assertEqual([x["msg"]["content"] for x in lines[:4]], ["one", "echo: one", "two", "echo: two"])
            self.assertEqual(lines[:4], dump(self.d))
            r = subprocess.run([self.p("state.out")], cwd="/", capture_output=True, text=True, env=ENV)
            self.assertEqual(json.loads(r.stdout)["turns"], 2)
            for i in range(4):                                # a long history: ~4.8 MB of dump
                request(self.d, {"op": "say", "text": ("%d" % i) * 600000})
            wait_for(lambda: state(self.d)["turns"] == 6, what="long turns")
            for reader in ("head -c 10", "true", "head -n 1"):
                r = subprocess.run("%s | %s >/dev/null; echo rc=${PIPESTATUS[0]}" % (self.p("history.out"), reader),
                                   shell=True, executable="/bin/bash", capture_output=True, text=True, env=ENV)
                self.assertEqual((r.stdout, r.stderr), ("rc=0\n", ""), reader)

    def test_reply_on_same_connection(self):
        with InProc(self.d, agentd.FakeBrain()):
            out = request(self.d, {"op": "ask", "text": "hi"})
            self.assertEqual(out[0], {"event": "queued", "id": 1, "position": 0})
            self.assertEqual(out[1]["event"], "started")
            self.assertEqual(out[-1], {"ok": True, "status": "done", "id": 1, "answer": "echo: hi"})
            out = request(self.d, {"op": "say", "text": "yo"})
            self.assertEqual(out, [{"ok": True, "status": "queued", "id": 2, "position": 0}])

    def test_three_concurrent_asks_in_order(self):
        brain = agentd.FakeBrain(delay=2.0)          # the first turn is still thinking when the state is asked
        with InProc(self.d, brain):
            socks = []
            for i in range(3):
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.settimeout(20)
                s.connect(self.p("sock"))
                s.sendall((json.dumps({"op": "ask", "text": "q%d" % i}) + "\n").encode())
                f = s.makefile("rb")
                self.assertEqual(json.loads(f.readline())["event"], "queued")   # queued before the next is sent
                socks.append((s, f))
            st = state(self.d)
            self.assertEqual((st["stage"], st["queue"], st["waiting"]), ("thinking", 2, 3))
            finals = []
            for s, f in socks:
                finals.append([json.loads(x) for x in f][-1])
                f.close()
                s.close()
            self.assertEqual([f["answer"] for f in finals], ["echo: q0", "echo: q1", "echo: q2"])
            self.assertEqual([f["id"] for f in finals], [1, 2, 3])
            self.assertEqual([m["content"] for m in brain.calls[2] if m["role"] == "user"], ["q0", "q1", "q2"])

    def test_state_answers_during_slow_model_call(self):
        with InProc(self.d, agentd.FakeBrain(delay=4)):
            request(self.d, {"op": "say", "text": "slow"})
            wait_for(lambda: state(self.d)["stage"] == "thinking", what="thinking")
            t0 = time.monotonic()
            st = state(self.d)
            self.assertLess(time.monotonic() - t0, 1.5)              # not held up by the 4 s model call
            self.assertEqual((st["stage"], st["current"]), ("thinking", 1))
            self.assertEqual(dump(self.d), [])            # the turn in progress is not in the dump

    def test_malformed_requests_and_idle_connections(self):
        with InProc(self.d, agentd.FakeBrain(), conn_idle=0.5):
            for raw in [b"garbage\n", b"[1,2]\n", b'{"op": "dance"}\n', b'{"op": "say"}\n',
                        b'{"op": "ask", "text": "  "}\n', b"\n", b'{"op": "say", "text": 5}\n',
                        b"\xff\xfe\n", b'{"op": "state"}\n', b'{"op": "ctl"}\n', b'{"op": "ctl", "cmd": 3}\n',
                        b'{"op": "ctl", "cmd": "autosave 0"}\n', b"[" * 200000 + b"\n"]:
                out = request(self.d, None, raw=raw)
                self.assertEqual(len(out), 1, raw[:40])
                self.assertEqual((out[0]["ok"], out[0]["error"]), (False, "BadRequest"), raw[:40])
            out = request(self.d, None, raw=b"x" * (agentd.MAX_LINE + 10))
            self.assertEqual(out[0]["error"], "BadRequest")
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)     # connect and hang up without a line
            s.connect(self.p("sock"))
            s.close()
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)     # connect and say nothing: closed
            s.settimeout(5)
            s.connect(self.p("sock"))
            t0 = time.monotonic()
            out = [json.loads(x) for x in s.makefile("rb")]
            self.assertLess(time.monotonic() - t0, 2)
            self.assertIn("no request line within 0.5 s", out[0]["msg"])
            s.close()
            self.assertEqual(request(self.d, {"op": "ask", "text": "still ok"})[-1]["answer"], "echo: still ok")


class TestNoWrites(Base):
    def test_zero_file_ops_across_turns(self):
        ws = os.path.join(self.tmp, "ws")
        os.mkdir(ws)
        turn = [{"content": None, "tool_calls": [call("shell", {"command": "echo hi"}, "s"),
                                                 call("write", {"path": "a.txt", "content": "x"}, "w")]},
                {"content": "done"}]
        brain = agentd.FakeBrain(turn * 3)
        with InProc(self.d, brain, cwd=ws):
            time.sleep(0.2)
            before = snapshot(self.d)
            with Watch(self.d, os.path.join(self.tmp, "watch.tsv")) as w:
                for i in range(3):                    # 3 turns, each 2 model calls + 2 tool calls
                    self.assertEqual(self.tool("ask", "turn %d" % i).stdout, "done\n")
                for i in range(3):
                    request(self.d, {"op": "ask", "text": "plain %d" % i})
                self.tool("say", "queued")
                wait_for(lambda: state(self.d)["turns"] == 7, what="7 turns")
                for t in (("ctl", "state"), ("ctl", "dump"), ("history.out",), ("state.out",),
                          ("ctl", "autosave", "off"), ("ctl", "cancel")):
                    self.tool(*t)
            self.assertEqual(w.events(), [])
            self.assertEqual(snapshot(self.d), before)
            self.assertEqual(len(brain.calls), 10)
        self.assertEqual(sorted(os.listdir(ws)), ["a.txt"])


class TestSave(Base):
    def test_save_kill_restart_restores(self):
        p = self.start_proc()
        wait_up(self.d, proc=p)
        self.tool("ask", "first")
        self.tool("ask", "RUNTOOL second")
        with Watch(self.d, os.path.join(self.tmp, "save.tsv")) as w:
            r = self.tool("ctl", "save")
        size = os.path.getsize(self.p("save/saved.jsonl"))
        self.assertEqual((r.returncode, r.stdout), (0, "saved 2 turns to save/saved.jsonl (%d bytes)\n" % size))
        events = w.events()
        self.assertIn("MOVED_TO " + self.p("save/saved.jsonl"), events)
        self.assertEqual({e.split()[1] for e in events},
                         {self.p("save/.saved.jsonl.tmp"), self.p("save/saved.jsonl")})
        saved = dump(self.d)
        st = state(self.d)
        self.assertEqual((st["dirty"], st["saves"]), (False, 1))
        self.tool("ask", "third, never saved")
        self.assertTrue(state(self.d)["dirty"])
        p.kill()
        p.wait()
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)
        self.assertTrue(os.path.exists(self.p("say.in")))      # SIGKILL leaves sock and pipes behind
        p = self.start_proc()                                   # ...in a read-only directory; restart copes
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["turns"], st["messages"], st["dirty"], st["next_id"]), (2, 6, False, 3))
        self.assertEqual(dump(self.d), saved)
        self.assertEqual(self.tool("ask", "fourth").stdout, "fake: fourth\n")
        last = self.llm.requests[-1]["body"]["messages"]
        self.assertEqual([m["role"] for m in last], ["system", "user", "assistant", "user", "assistant", "tool",
                                                     "assistant", "user"])
        self.assertEqual(request(self.d, {"op": "say", "text": "x"})[-1]["id"], 4)
        self.tool("ctl", "stop")
        p.wait(10)

    def test_no_save_restart_starts_empty(self):
        p = self.start_proc()
        wait_up(self.d, proc=p)
        self.tool("ask", "one")
        p.kill()
        p.wait()
        p = self.start_proc()
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 0)
        self.tool("ask", "two")
        self.assertEqual(self.tool("ctl", "stop").stdout, "stopped\n")      # clean stop, autosave off: no save
        p.wait(10)
        self.assertFalse(os.path.exists(self.p("save/saved.jsonl")))
        p = self.start_proc()
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 0)
        self.tool("ctl", "stop")
        p.wait(10)

    def test_half_written_broken_and_old_save_files(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.tool("ask", "one")
            ctl(self.d, "save")
        good = slurp(self.p("save/saved.jsonl"))
        with open(self.p("save/.saved.jsonl.tmp"), "w") as f:  # a save interrupted by a crash
            f.write('{"aos_agent_save": 1, "next_id": 9')
        os.chmod(self.d, 0o700)
        with open(self.p(".ask.new"), "w") as f:                # a tool install interrupted by a crash
            f.write("half")
        os.chmod(self.d, 0o500)
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(state(self.d)["turns"], 1)
            self.assertFalse(os.path.exists(self.p("save/.saved.jsonl.tmp")))
            self.assertFalse(os.path.exists(self.p(".ask.new")))
        os.chmod(self.p("save/saved.jsonl"), 0o600)
        with open(self.p("save/saved.jsonl"), "a") as f:
            f.write("not json\n")
        with self.assertRaises(agentd.SetupError) as cm:
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertIn("line 4", str(cm.exception))
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)       # restored after the refusal
        with open(self.p("save/saved.jsonl"), "wb") as f:
            f.write(good.encode() + b'{"turn": 2, "at": "x", "msg": {"role": "user", "content": "caf\xe9"}}\n')
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo"],
                           capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 1)
        self.assertIn("line 4 (not UTF-8)", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        # a round-2 save file directly in the directory is no longer read: mentioned once on stderr, left alone
        os.unlink(self.p("save/saved.jsonl"))
        os.chmod(self.d, 0o700)
        with open(self.p("saved.jsonl"), "w") as f:
            f.write(good)
        os.chmod(self.d, 0o500)
        p = self.start_proc("--brain", "echo")
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 0)
        self.tool("ctl", "stop")
        p.wait(10)
        self.assertEqual(self.err().count("ignoring %s/saved.jsonl" % self.d), 1)
        self.assertEqual(slurp(self.p("saved.jsonl")), good)

    def test_autosave_only_when_dirty(self):
        sf = self.p("save/saved.jsonl")
        with InProc(self.d, agentd.FakeBrain(), autosave=1) as ip:
            a = ip.agent
            time.sleep(1.5)
            self.assertFalse(os.path.exists(sf))                       # nothing new: nothing written
            self.assertIsNone(a.autosave_handle)                        # and no timer armed
            self.tool("ask", "one")
            wait_for(lambda: os.path.exists(sf), 5, "first autosave")
            self.assertIsNone(a.autosave_handle)
            with Watch(self.d, os.path.join(self.tmp, "idle.tsv")) as w:
                time.sleep(2.5)                                         # more than two periods, clean
            self.assertEqual(w.events(), [])
            st = state(self.d)
            self.assertEqual((st["saves"], st["autosaves"], st["dirty"]), (1, 1, False))
            ctl(self.d, "autosave 5")                                   # three instant turns inside one period
            for i in range(3):
                request(self.d, {"op": "say", "text": "burst %d" % i})
            wait_for(lambda: state(self.d)["autosaves"] == 2, 10, "second autosave")
            time.sleep(1)
            self.assertEqual(state(self.d)["autosaves"], 2)             # one write for the burst
            self.assertEqual(len(slurp(sf).splitlines()), 1 + 8)
            self.assertEqual(self.tool("ctl", "autosave", "off").returncode, 0)
            self.tool("ask", "unsaved")
            time.sleep(1.5)
            st = state(self.d)
            self.assertEqual((st["autosaves"], st["dirty"], st["autosave"]), (2, True, None))
            self.assertIsNone(a.autosave_handle)
            ctl(self.d, "autosave 30")
            self.assertIsNotNone(a.autosave_handle)                     # dirty: one timer
            ctl(self.d, "save")
            self.assertIsNone(a.autosave_handle)                        # saved by hand: timer gone
            self.tool("ask", "last")
            out = ctl(self.d, "stop")[-1]                               # autosave on + dirty: saved on stop
            self.assertEqual((out["status"], out["saved"]), ("stopped", True))
        with InProc(self.d, agentd.FakeBrain()):                        # the setting comes back too
            st = state(self.d)
            self.assertEqual((st["turns"], st["autosave"]), (6, 30))

    def test_autosave_option_and_saved_on_every_clean_stop(self):
        p = self.start_proc("--autosave", "1")
        self.assertEqual(wait_up(self.d, proc=p)["autosave"], 1)
        self.tool("ask", "x")
        wait_for(lambda: os.path.exists(self.p("save/saved.jsonl")), 5, "autosave")
        p.kill()
        p.wait()
        p = self.start_proc("--autosave", "off")                      # the option wins over the saved setting
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["turns"], st["autosave"]), (1, None))
        self.tool("ctl", "stop")
        p.wait(10)
        for bad in ("-3", "0.5", "nan"):                              # under 1 s is refused
            r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--autosave", bad],
                               capture_output=True, text=True, env=ENV)
            self.assertEqual(r.returncode, 2, bad)
            self.assertIn("seconds >= 1", r.stderr)
        # autosave on + something new: SIGINT, SIGTERM, SIGHUP and ctl stop all save first
        for n, how in enumerate(("SIGINT", "SIGTERM", "SIGHUP", "ctl")):
            p = self.start_proc("--autosave", "3600")
            wait_up(self.d, proc=p)
            self.tool("ask", "before %s" % how)
            if how == "ctl":
                self.assertEqual(self.tool("ctl", "stop").stdout, "stopped (saved first)\n")
            else:
                p.send_signal(getattr(signal, how))
            self.assertEqual(p.wait(10), 0, how)
            self.assertEqual(users_in_file(self.p("save/saved.jsonl"))[-1], "before %s" % how)
            self.assertEqual(sorted(os.listdir(self.d)), [".aos", "ask", "ctl", "history.out", "save", "say",
                                                          "state.out"], how)


def users_in_file(path):
    return [json.loads(x)["msg"]["content"] for x in slurp(path).splitlines()[1:]
            if json.loads(x)["msg"]["role"] == "user"]


class TestPipes(Base):
    def test_say_in_delivery(self):
        with InProc(self.d, agentd.FakeBrain()):
            put(self.p("say.in"), b"a\nb\n\nc\n")                     # several lines in one write; blank skipped
            wait_for(lambda: state(self.d)["turns"] == 3, what="3 turns")
            self.assertEqual(users(self.d), ["a", "b", "c"])
            subprocess.run("echo 'from echo' > %s" % self.p("say.in"), shell=True, check=True, timeout=5)
            subprocess.run("echo 'appended' >> %s" % self.p("say.in"), shell=True, check=True, timeout=5)
            wait_for(lambda: state(self.d)["turns"] == 5, what="5 turns")
            os.close(os.open(self.p("say.in"), os.O_WRONLY))           # a writer that closes at once
            put(self.p("say.in"), "naïve\n".encode())
            wait_for(lambda: state(self.d)["turns"] == 6, what="6 turns")
            t0 = time.monotonic()
            put(self.p("say.in"), b"no newline")                       # taken after FIFO_FLUSH_S of quiet
            wait_for(lambda: state(self.d)["turns"] == 7, 4, "flush")
            self.assertGreaterEqual(time.monotonic() - t0, agentd.FIFO_FLUSH_S * 0.9)
            put(self.p("say.in"), b"x" * (agentd.MAX_LINE + 100) + b"\nafter long\n")
            wait_for(lambda: state(self.d)["turns"] == 8, what="8 turns")
            self.assertEqual(users(self.d)[3:], ["from echo", "appended", "naïve", "no newline", "after long"])
            st = state(self.d)
            self.assertEqual((st["pipes"]["say.in"], st["pipes"]["bad"]), (8, 1))
            self.assertIn("longer than", st["pipes"]["last_problem"])

    def test_over_long_line_without_newline_does_not_eat_the_next(self):
        with InProc(self.d, agentd.FakeBrain()):
            for n, extra in enumerate((1, 5000, 65536 * 3)):           # review probe p4 A / A2, and more
                put(self.p("say.in"), b"x" * (agentd.MAX_LINE + extra))
                time.sleep(agentd.FIFO_FLUSH_S + 0.5)
                put(self.p("say.in"), b"hello %d\n" % n)
                wait_for(lambda: users(self.d)[-1:] == ["hello %d" % n], 3, "line after over-long %d" % n)
            self.assertEqual(users(self.d), ["hello 0", "hello 1", "hello 2"])
            self.assertEqual(state(self.d)["pipes"]["bad"], 3)

    def test_ctl_in_delivery_and_refusals(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.tool("ask", "one")
            put(self.p("ctl.in"), b"autosave 60\ndump\nstate\nbogus\ncancel\nsave\n")
            wait_for(lambda: os.path.exists(self.p("save/saved.jsonl")), what="save via ctl.in")
            st = state(self.d)
            self.assertEqual((st["autosave"], st["saves"], st["dirty"]), (60, 1, False))
            self.assertEqual((st["pipes"]["ctl.in"], st["pipes"]["refused"], st["pipes"]["bad"]), (6, 2, 1))
            self.assertIn("bogus", st["pipes"]["last_problem"])
            put(self.p("ctl.in"), b"autosave off\n")
            wait_for(lambda: state(self.d)["autosave"] is None, what="autosave off")
            put(self.p("ctl.in"), b"stop\n")
            wait_for(lambda: not os.path.exists(self.p("sock")), what="stop via ctl.in")
        for n in agentd.FIFO_NAMES:
            self.assertFalse(os.path.exists(self.p(n)))

    def test_idle_cpu_and_threads_with_pipes_open(self):
        p = self.start_proc()
        wait_up(self.d, proc=p)
        os.close(os.open(self.p("say.in"), os.O_WRONLY))               # writer opens and closes: no EOF spin
        os.close(os.open(self.p("ctl.in"), os.O_WRONLY))
        self.assertEqual(self.tool("ask", "RUNTOOL").returncode, 0)     # 2 HTTP model calls + 1 shell
        time.sleep(0.3)
        n0 = cpu_ns(p.pid)
        time.sleep(2)
        self.assertEqual(cpu_ns(p.pid) - n0, 0)
        self.assertEqual(threads(p.pid), 1)                            # no thread pool, ever
        self.tool("ctl", "stop")
        p.wait(10)

    def test_leftover_pipe_on_start(self):
        mark(self.d)
        os.mkfifo(self.p("say.in"), 0o200)                             # left by a crashed agent
        got = []
        writer = threading.Thread(target=lambda: got.append(put(self.p("say.in"), b"while down\n")), daemon=True)
        os.chmod(self.p("say.in"), 0o600)
        os.chmod(self.d, 0o500)
        writer.start()                                                  # blocks in open(): nobody reads yet
        time.sleep(0.3)
        self.assertTrue(writer.is_alive())
        with InProc(self.d, agentd.FakeBrain()):
            writer.join(5)
            self.assertFalse(writer.is_alive())
            wait_for(lambda: state(self.d)["turns"] == 1, what="the blocked writer's message")
            self.assertEqual(dump(self.d)[0]["msg"]["content"], "while down")
            self.assertEqual(stat.S_IMODE(os.lstat(self.p("say.in")).st_mode), 0o200)
        os.chmod(self.d, 0o700)
        with open(self.p("ctl.in"), "w") as f:                          # a plain file where a pipe goes
            f.write("save\n")
        os.chmod(self.d, 0o500)
        with self.assertRaises(agentd.SetupError) as cm:
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertIn("not a named pipe", str(cm.exception))
        self.assertEqual(slurp(self.p("ctl.in")), "save\n")             # left alone
        self.assertEqual(sorted(os.listdir(self.d)), [".aos", "ask", "ctl", "ctl.in", "history.out", "save", "say",
                                                      "state.out"])     # nothing half-made left behind


class TestToolLoop(Base):
    def test_shell_read_write_edit(self):
        ws = os.path.join(self.tmp, "ws")
        os.mkdir(ws)
        with open(os.path.join(ws, "latin1.txt"), "wb") as f:
            f.write(b"caf\xe9 one\n")
        script = [
            {"content": None, "tool_calls": [call("write", {"path": "a.txt", "content": "one two\n"}, "w"),
                                             call("edit", {"path": "a.txt", "old_string": "two",
                                                           "new_string": "three"}, "e")]},
            {"content": None, "tool_calls": [call("read", {"path": "a.txt"}, "r"),
                                             call("shell", {"command": "cat a.txt; echo err >&2; exit 3"}, "s")]},
            {"content": None, "tool_calls": [call("edit", {"path": "a.txt", "old_string": "zzz", "new_string": ""}),
                                             call("nope", {}), call("read", {"path": "missing"}),
                                             {"id": "b", "function": {"name": "shell", "arguments": "{bad"}}]},
            {"content": None, "tool_calls": [   # M1: these used to fail the whole turn
                call("edit", {"path": "latin1.txt", "old_string": "one", "new_string": "two"}, "l"),
                {"id": "u", "function": {"name": "write", "arguments":
                                         '{"path": "s.txt", "content": "bad \\ud800 surrogate"}'}},
                call("write", {"path": "x.txt"}, "k"),
                call("shell", {"command": "echo hi", "timeout_s": float("nan")}, "n"),
                call("shell", {"command": "echo hi", "timeout_s": -1}, "m")]},
            {"content": "all done"},
        ]
        brain = agentd.FakeBrain(script)
        with InProc(self.d, brain, cwd=ws):
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"})[-1]["answer"], "all done")
            hist = dump(self.d)
            ctl(self.d, "save")                                          # surrogates are gone: save works
        self.assertEqual(slurp(os.path.join(ws, "a.txt")), "one three\n")
        tools = [h["msg"] for h in hist if h["msg"]["role"] == "tool"]
        self.assertEqual(tools[0]["content"], "wrote 8 bytes to a.txt")
        self.assertEqual(tools[1]["content"], "edited a.txt")
        self.assertEqual(tools[2]["content"], "one three\n")
        self.assertEqual(json.loads(tools[3]["content"]),
                         {"exit_code": 3, "stdout": "one three\n", "stderr": "err\n"})
        self.assertIn("found 0 times", tools[4]["content"])
        self.assertIn("no such tool", tools[5]["content"])
        self.assertTrue(tools[6]["content"].startswith("error: "))
        self.assertEqual(tools[7]["content"], "error: arguments are not JSON")
        self.assertIn("not UTF-8 text", tools[8]["content"])
        self.assertTrue(tools[9]["content"].startswith("wrote "), tools[9])
        self.assertEqual(tools[10]["content"], "error: write needs the argument 'content'")
        for t in tools[11:13]:                                        # bad timeouts: default used, not "nan s"
            self.assertEqual(json.loads(t["content"]), {"exit_code": 0, "stdout": "hi\n", "stderr": ""})
        self.assertEqual([t["tool_call_id"] for t in tools[:4]], ["w", "e", "r", "s"])
        self.assertEqual(len(brain.calls), 5)
        self.assertEqual(brain.calls[4][-1]["role"], "tool")      # results were sent back to the model

    def test_shell_timeout_cap_fifo_and_background(self):
        os.mkfifo(os.path.join(self.tmp, "fifo"))
        tag = "3%05d" % (os.getpid() % 100000)
        self.addCleanup(kill_marked, "sleep %s" % tag)                  # even if an assertion below fails
        script = [{"content": None, "tool_calls": [
            call("shell", {"command": "sleep 30 & sleep 30", "timeout_s": 0.5}, "t"),
            call("shell", {"command": "head -c 200000 /dev/zero"}, "c"),
            call("write", {"path": "fifo", "content": "x"}, "f"),
            call("read", {"path": "fifo"}, "g"),
            call("shell", {"command": "sleep %s1 & echo started" % tag}, "b"),           # M5
            call("shell", {"command": "setsid sleep %s2 >/dev/null 2>&1 & echo setsid" % tag}, "z"),
            call("shell", {"command": "setsid sleep %s3 & echo holds-pipe" % tag}, "h")]},
            {"content": "ok"}]
        with InProc(self.d, agentd.FakeBrain(script), output_cap=1000, shell_timeout=20) as ip:
            fd0 = len(os.listdir("/proc/self/fd"))
            t0 = time.monotonic()
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"}, timeout=30)[-1]["answer"], "ok")
            self.assertLess(time.monotonic() - t0, 5)
            tools = [h["msg"]["content"] for h in dump(self.d) if h["msg"]["role"] == "tool"]
            self.assertLessEqual(len(os.listdir("/proc/self/fd")), fd0)       # no pipe kept open
            self.assertEqual(ip.agent.spawned, 5)
        t = json.loads(tools[0])
        self.assertEqual(t["exit_code"], None)
        self.assertIn("killed after 0.5 s", t["timed_out"])
        c = json.loads(tools[1])
        self.assertEqual((len(c["stdout"]), c["exit_code"]), (1000, 0))
        self.assertIn("truncated", c)
        self.assertTrue(tools[2].startswith("error: "), tools[2])
        self.assertTrue(tools[3].startswith("error: "), tools[3])
        b = json.loads(tools[4])
        self.assertEqual((b["exit_code"], b["stdout"]), (0, "started\n"))
        self.assertIn("killed", b["background"])
        for t, out in ((tools[5], "setsid\n"), (tools[6], "holds-pipe\n")):  # a new session does not escape
            t = json.loads(t)
            self.assertEqual((t["stdout"], t["background"]),
                             (out, "1 process(es) the command left running were killed when its shell exited"))
        left = subprocess.run(["pgrep", "-f", "sleep %s" % tag], capture_output=True, text=True).stdout.split()
        self.assertEqual(left, [])

    def test_failed_turns_keep_their_work(self):
        brain = agentd.FakeBrain([{"content": None, "tool_calls": [call("shell", {"command": "echo did-it"})]}] * 3
                                 + [agentd.BrainError("HTTP 500 from x: boom")])
        with InProc(self.d, brain):
            r = self.tool("ask", "loop")                                 # brain error after 3 tool rounds
            self.assertEqual(r.returncode, 1)
            self.assertIn("brain_error: HTTP 500 from x: boom", r.stderr)
            self.assertEqual(len(brain.calls), 4)
            st = state(self.d)
            self.assertEqual((st["turns"], st["failed_turns"], st["dirty"]), (1, 1, True))
            roles = [r["msg"]["role"] for r in dump(self.d)]
            self.assertEqual(roles, ["user"] + ["assistant", "tool"] * 3 + ["assistant"])
            note = dump(self.d)[-1]["msg"]["content"]
            self.assertIn("Turn 1 ended without an answer: brain_error", note)     # kept with a note
            self.assertEqual(self.tool("ask", "y").stdout, "echo: y\n")  # and the agent goes on
            self.assertEqual([m["role"] for m in brain.calls[-1]][-3:], ["tool", "assistant", "user"])


class TestHttpBrain(Base):
    def test_reply_shapes(self):
        for chunked in (False, True):
            self.llm.chunked = chunked
            with InProc(self.d, self.http_brain(api_key="sk-test")):
                ask = lambda t: request(self.d, {"op": "ask", "text": t})[-1]     # noqa: E731
                self.assertEqual(ask("hello")["answer"], "fake: hello")
                self.assertEqual(ask("NOLEN body")["answer"], "fake: NOLEN body")
                self.assertEqual(ask("RUNTOOL")["answer"],
                                 'after tool: {"exit_code": 0, "stdout": "tool-ran\\n", "stderr": ""}')
                self.assertEqual(ask("ARGSDICT")["answer"],
                                 'after tool: {"exit_code": 0, "stdout": "dict-args\\n", "stderr": ""}')
                self.assertEqual(ask("LISTCONTENT")["answer"], "hello from a list")
                self.assertEqual(ask("SURR")["answer"], "half ��� emoji")
                for text, want in (("FAIL500", "HTTP 500 from http://127.0.0.1:%d/v1/chat/completions: fake failure"
                                    % self.llm.server_address[1]),
                                   ("GARBAGE", "is not a JSON object: this is not json"),
                                   ("NOCHOICES", "has no choices[0].message"),
                                   ("ERROR200", "has no choices[0].message: upstream failed"),
                                   ("CLOSE", "connection closed before a reply"),
                                   ("NOCONTENT", "neither text nor tool calls"),
                                   ("BADCALLS", "tool_calls[0] has no function name")):
                    out = ask(text)
                    self.assertEqual((out["ok"], out["status"]), (False, "brain_error"), text)
                    self.assertIn(want, out["msg"], text)
                ctl(self.d, "save")                                       # nothing unencodable got in
                st = state(self.d)
                self.assertEqual((st["brain"]["calls"], st["brain"]["errors"], st["brain"]["model"]),
                                 (15, 5, "fake-model"))     # endpoint errors only
                ctl(self.d, "stop")
            reqs = self.llm.requests
            self.assertEqual({(r["path"], r["auth"], r["content_type"]) for r in reqs},
                             {("/v1/chat/completions", "Bearer sk-test", "application/json")})
            self.assertEqual([t["function"]["name"] for t in reqs[0]["body"]["tools"]],
                             ["shell", "read", "write", "edit"])
            tool_turn = reqs[5]["body"]["messages"]                    # ARGSDICT: the id was made up, args a string
            self.assertEqual(tool_turn[-1]["role"], "tool")
            self.assertTrue(tool_turn[-2]["tool_calls"][0]["id"].startswith("call_"))
            self.assertIsInstance(tool_turn[-2]["tool_calls"][0]["function"]["arguments"], str)
            wipe(self.d)
            self.llm.requests.clear()

    @unittest.skipUnless(shutil.which("openssl"), "needs openssl to make a test certificate")
    def test_https(self):
        key, crt = os.path.join(self.tmp, "k.pem"), os.path.join(self.tmp, "c.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", crt,
                        "-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"],
                       check=True, capture_output=True)
        srv = fakellm.FakeLLM()
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(crt, key)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        srv.start()
        try:
            url = "https://localhost:%d/v1" % srv.server_address[1]
            brain = agentd.HttpBrain(url, "m", timeout=5)
            with InProc(self.d, brain):
                out = request(self.d, {"op": "ask", "text": "over tls"})[-1]   # the default context refuses it
                self.assertEqual(out["status"], "brain_error")
                self.assertIn("TLS error", out["msg"])
                brain.ssl = ssl.create_default_context(cafile=crt)            # trust the test certificate
                self.assertEqual(request(self.d, {"op": "ask", "text": "over tls"})[-1]["answer"], "fake: over tls")
                self.assertEqual(request(self.d, {"op": "ask", "text": "CHUNKED tls"})[-1]["answer"],
                                 "fake: CHUNKED tls")
        finally:
            srv.stop()

    def test_unreachable_and_timeout(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()                                                       # nobody listens there
        with InProc(self.d, self.http_brain(url="http://localhost:%d/v1" % port)):
            out = request(self.d, {"op": "ask", "text": "x"})[-1]
            self.assertEqual(out["status"], "brain_error")
            self.assertIn("connection refused by localhost:%d" % port, out["msg"])
        wipe(self.d)
        with InProc(self.d, self.http_brain(timeout=0.5)):
            t0 = time.monotonic()
            out = request(self.d, {"op": "ask", "text": "HANG"})[-1]
            self.assertLess(time.monotonic() - t0, 2)
            self.assertIn("no reply from http://127.0.0.1:%d/v1/chat/completions within 0.5 s"
                          % self.llm.server_address[1], out["msg"])
            self.assertEqual(request(self.d, {"op": "ask", "text": "ok now"})[-1]["answer"], "fake: ok now")

    def test_cancel_keeps_queue_and_work(self):
        with InProc(self.d, self.http_brain()):
            self.assertEqual(request(self.d, {"op": "ask", "text": "RUNTOOL first"})[-1]["ok"], True)
            a = self.ask_bg("HANG please")
            wait_for(lambda: state(self.d)["stage"] == "thinking", what="thinking")
            request(self.d, {"op": "say", "text": "queued after"})
            t0 = time.monotonic()
            r = self.tool("ctl", "cancel")
            self.assertLess(time.monotonic() - t0, 1.5)
            self.assertEqual((r.returncode, r.stdout), (0, "cancelled turn 2\n"))
            _, err = a.communicate(timeout=5)
            self.assertEqual(a.returncode, 1)
            self.assertIn("cancelled: the turn was cancelled", err)
            wait_for(lambda: state(self.d)["turns"] == 3, what="the queued message to run")
            msgs = [r["msg"] for r in dump(self.d)]
            self.assertEqual([m["content"] for m in msgs if m["role"] == "user"],
                             ["RUNTOOL first", "HANG please", "queued after"])
            note = [m for m in msgs if m["role"] == "assistant" and "[agentd]" in (m["content"] or "")]
            self.assertEqual(len(note), 1)
            self.assertIn("Turn 2 ended without an answer: cancelled", note[0]["content"])
            a = self.ask_bg("SH:sleep 30")                                 # cancel while a tool runs
            wait_for(lambda: state(self.d)["stage"] == "tool", what="tool")
            self.assertEqual(self.tool("ctl", "cancel").stdout, "cancelled turn 4\n")
            a.communicate(timeout=5)
            last = [r["msg"] for r in dump(self.d) if r["turn"] == 4]
            self.assertEqual([m["role"] for m in last], ["user", "assistant", "tool", "assistant"])
            self.assertIn("the turn ended before this call finished", last[2]["content"])
            self.assertEqual(last[2]["tool_call_id"], last[1]["tool_calls"][0]["id"])
            self.assertEqual(request(self.d, {"op": "ask", "text": "next"})[-1]["answer"], "fake: next")
            self.assertEqual(self.llm.requests[-1]["body"]["messages"][-5:-1], last)

    def test_surrogate_in_request_text(self):
        with InProc(self.d, agentd.FakeBrain(), autosave=3600):          # review probe p1
            out = request(self.d, None, raw=b'{"op": "ask", "text": "hi \\ud800 there"}\n')[-1]
            self.assertEqual(out["answer"], "echo: hi ��� there")
            self.assertEqual(len(dump(self.d)), 2)
            self.assertEqual(ctl(self.d, "save")[-1]["status"], "saved")
            self.assertEqual(self.tool("history.out").returncode, 0)
            self.assertEqual(ctl(self.d, "stop")[-1]["status"], "stopped")

    def test_jline_cannot_raise(self):
        self.assertEqual(json.loads(agentd.jline({"a": "\ud800"})), {"a": "\ud800"})
        self.assertTrue(agentd.jline({"x": object()}).endswith(b"\n"))
        loop = []
        loop.append(loop)
        self.assertIn(b"EncodeError", agentd.jline(loop))


class TestLifecycle(Base):
    def test_stale_socket(self):
        mark(self.d)
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.bind(self.p("sock"))
        s.close()                                         # socket file left, nobody listening
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(self.tool("ask", "hi").stdout, "echo: hi\n")

    def test_not_a_socket_is_left_alone(self):
        mark(self.d)
        with open(self.p("sock"), "w") as f:
            f.write("mine")
        with self.assertRaises(agentd.SetupError):
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertEqual(slurp(self.p("sock")), "mine")

    def test_second_instance_refused(self):
        p = self.start_proc()
        st = wait_up(self.d, proc=p)
        p2 = self.start_proc(stderr=subprocess.PIPE)
        _, err = p2.communicate(timeout=10)
        self.assertEqual(p2.returncode, 1)
        self.assertIn("owned by a running agent (pid %d)" % st["pid"], err.decode())
        self.assertEqual(self.tool("ask", "still mine").stdout, "fake: still mine\n")
        self.assertEqual(self.tool("ctl", "stop").returncode, 0)
        self.assertEqual(p.wait(10), 0)

    def test_sigkill_leaves_no_child(self):
        p = self.start_proc()
        wait_up(self.d, proc=p)
        ask = self.ask_bg("SH:sleep 300 & echo $! > pids; sleep 301 & echo $! >> pids; sleep 302")
        pidfile = os.path.join(self.tmp, "pids")
        wait_for(lambda: os.path.exists(pidfile) and slurp(pidfile).count("\n") == 2, what="shell children")
        kids = [int(x) for x in slurp(pidfile).split()]
        self.assertTrue(all(alive(k) for k in kids))
        self.assertEqual(state(self.d)["stage"], "tool")
        p.kill()
        p.wait()
        _, err = ask.communicate(timeout=10)
        self.assertEqual(ask.returncode, 4)
        self.assertIn("connection closed before the agent answered", err)
        wait_for(lambda: not any(alive(k) for k in kids), 3, "shell children to die with the agent")
        wait_for(lambda: leftovers(self.tmp) == [], 3, "no process mentioning the test dir")
        # the command's own shell has already exited; its background child still holds stdout (the agent waits
        # SHELL_GRACE_S for it): a SIGKILL right then must still take the child along
        p = self.start_proc()
        wait_up(self.d, proc=p)
        pidfile2 = os.path.join(self.tmp, "pids2")
        ask = self.ask_bg("SH:sleep 303 & echo $! > pids2")
        wait_for(lambda: os.path.exists(pidfile2) and slurp(pidfile2).endswith("\n"), what="background child")
        kid = int(slurp(pidfile2))
        p.kill()
        p.wait()
        ask.communicate(timeout=10)
        wait_for(lambda: not alive(kid), 3, "background child of an exited command to die with the agent")
        p = self.start_proc()                                # stale sock and pipes after SIGKILL: restart works
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 0)
        self.tool("ctl", "stop")
        p.wait(10)

    def test_stop_aborts_turn_and_drops_queue(self):
        p = self.start_proc()
        wait_up(self.d, proc=p)
        ask = self.ask_bg("HANG")
        wait_for(lambda: state(self.d)["stage"] == "thinking", what="thinking")
        self.assertEqual(self.tool("say", "queued one").stdout, "2\n")
        t0 = time.monotonic()
        out = ctl(self.d, "stop")
        self.assertLess(time.monotonic() - t0, 2)
        self.assertEqual(out[-1], {"ok": True, "status": "stopped", "dropped": [2], "saved": False})
        _, err = ask.communicate(timeout=10)
        self.assertEqual(ask.returncode, 1)
        self.assertIn("stopped", err)
        self.assertEqual(p.wait(10), 0)
        for n in ("sock",) + agentd.FIFO_NAMES:
            self.assertFalse(os.path.exists(self.p(n)), n)

    def test_signals_during_model_call_and_tool_always_exit(self):
        # review probe p10: Ctrl-C = SIGINT to the whole foreground process group, during a model call
        for i in range(8):
            p = self.start_proc(session=True)
            wait_up(self.d, proc=p)
            request(self.d, {"op": "say", "text": "HANG" if i % 2 == 0 else "SH:sleep 30"})
            wait_for(lambda: state(self.d)["stage"] in ("thinking", "tool") and state(self.d)["current"], 3)
            time.sleep(0.05)
            os.killpg(p.pid, signal.SIGINT)
            if i == 3:
                time.sleep(0.01)
                os.killpg(p.pid, signal.SIGINT)               # a second Ctrl-C during shutdown
            self.assertEqual(p.wait(4), 0, "run %d" % i)
            self.assertEqual([n for n in ("sock", "say.in", "ctl.in") if os.path.lexists(self.p(n))], [])
        for sig in (signal.SIGTERM, signal.SIGHUP):
            p = self.start_proc()
            wait_up(self.d, proc=p)
            request(self.d, {"op": "say", "text": "HANG"})
            wait_for(lambda: state(self.d)["stage"] == "thinking", 3)
            p.send_signal(sig)
            time.sleep(0.01)
            p.send_signal(sig)
            self.assertEqual(p.wait(4), 0, sig)
        self.assertEqual(leftovers(self.tmp), [])

    def test_shutdown_completes_when_dir_is_unreachable(self):
        p = self.start_proc()                                 # review probe p7 d
        wait_up(self.d, proc=p)
        os.chmod(self.d, 0)
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(4), 0)
        os.chmod(self.d, 0o500)
        self.assertEqual([n for n in ("sock", "say.in", "ctl.in") if os.path.lexists(self.p(n))], [])

    def test_broken_stderr(self):
        r, w = os.pipe()                                      # review probe p2: the stderr reader goes away
        p = self.start_proc(stderr=w)
        os.close(w)
        wait_up(self.d, proc=p)
        os.close(r)
        t0 = time.monotonic()
        out = request(self.d, {"op": "ask", "text": "FAIL500"})[-1]   # logs a line: EPIPE
        self.assertEqual(out["status"], "brain_error")
        self.assertEqual(request(self.d, {"op": "ask", "text": "after"})[-1]["answer"], "fake: after")
        self.assertLess(time.monotonic() - t0, 3)
        r = self.tool("ctl", "stop")
        self.assertEqual((r.returncode, r.stdout), (0, "stopped\n"))
        self.assertEqual(p.wait(5), 0)
        self.assertFalse(os.path.exists(self.p("sock")))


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


class RawSrv:
    """A TCP server that answers each request with whatever behave(conn, request_bytes) does (for HTTP edge cases)."""

    def __init__(self, behave, host="127.0.0.1", family=socket.AF_INET):
        self.behave, self.requests = behave, []
        self.s = socket.socket(family, socket.SOCK_STREAM)
        self.s.bind((host, 0))
        self.s.listen(16)
        self.port = self.s.getsockname()[1]
        self.url = "http://%s:%d" % ("[%s]" % host if ":" in host else host, self.port)
        self.stop = threading.Event()
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        self.s.settimeout(0.1)
        while not self.stop.is_set():
            try:
                c, _ = self.s.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            threading.Thread(target=self._one, args=(c,), daemon=True).start()

    def _one(self, c):
        try:
            c.settimeout(30)
            buf = b""
            while b"\r\n\r\n" not in buf:
                d = c.recv(65536)
                if not d:
                    return
                buf += d
            head, _, body = buf.partition(b"\r\n\r\n")
            n = int([x for x in head.split(b"\r\n") if x.lower().startswith(b"content-length:")][0].split(b":")[1])
            while len(body) < n:
                body += c.recv(65536)
            self.requests.append(head.split(b"\r\n")[0].decode("latin-1"))
            self.behave(c, self)
        except OSError:
            pass
        finally:
            c.close()

    def close(self):
        self.stop.set()
        self.s.close()


OK_BODY = json.dumps({"choices": [{"message": {"role": "assistant", "content": "hi"}, "finish_reason": "stop"}]}
                     ).encode()


def http_reply(body=OK_BODY, status="200 OK", headers=(), length=True):
    head = ["HTTP/1.1 " + status, "Content-Type: application/json"] + list(headers)
    if length:
        head.append("Content-Length: %d" % len(body))
    return ("\r\n".join(head) + "\r\n\r\n").encode() + body


def brain_call(url, timeout=5.0, key=None):
    """One HttpBrain call -> ('ok', content) or ('error', message), with the seconds it took."""
    b = agentd.HttpBrain(url, "m", key, timeout)
    t0 = time.monotonic()
    try:
        r = asyncio.run(b([{"role": "user", "content": "x"}], None))
        return ("ok", r.get("content")), time.monotonic() - t0
    except agentd.BrainError as e:
        return ("error", str(e)), time.monotonic() - t0


class TestRound4(Base):
    """The second review's findings (round 4): M1-M3 and the small ones."""

    def wrapper(self, body):
        """A script that patches agentd before running its main(), for faults that need a hook."""
        path = os.path.join(self.tmp, "wrap.py")
        with open(path, "w") as f:
            f.write("import os, signal, stat, sys, time\nsys.path.insert(0, %r)\nimport agentd\n%s\n"
                    "sys.argv[0] = 'agentd.py'\nsys.exit(agentd.main())\n" % (HERE, body))
        return [sys.executable, path, "--dir", self.d, "--brain", "echo"]

    # ---- M1
    def test_existing_directory_needs_the_marker(self):
        os.makedirs(os.path.join(self.d, ".aos/decl/aos"))
        os.mkdir(os.path.join(self.d, "src"))
        for rel, text in (("say", "my own file called say\n"), (".aos/decl/aos/description", "my own words\n"),
                          ("notes.txt", "mine\n")):
            with open(self.p(rel), "w") as f:
                f.write(text)
        os.chmod(self.d, 0o755)
        before = snapshot(self.d)
        p = self.start_proc("--brain", "echo")
        self.assertEqual(p.wait(10), 1)
        self.assertIn("is not empty and was not set up by agentd (no .aos/agentd in it); not touching it",
                      self.err())
        self.assertEqual(snapshot(self.d), before)                      # nothing changed, not even the mode
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o755)
        with self.assertRaises(agentd.SetupError):
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertEqual(snapshot(self.d), before)
        # a symlink as --dir: refused, the directory it points to is not touched
        target = os.path.join(self.tmp, "target")
        os.mkdir(target, 0o755)
        link = os.path.join(self.tmp, "link")
        os.symlink(target, link)
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", link, "--brain", "echo"],
                           capture_output=True, text=True, env=ENV, timeout=10)
        self.assertEqual(r.returncode, 1)
        self.assertIn("is a symbolic link", r.stderr)
        self.assertEqual((os.listdir(target), stat.S_IMODE(os.stat(target).st_mode)), ([], 0o755))
        os.unlink(link)
        os.symlink(os.path.join(self.tmp, "nowhere"), link)            # dangling: refused, nothing made
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", link, "--brain", "echo"],
                           capture_output=True, text=True, env=ENV, timeout=10)
        self.assertIn("is a symbolic link", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "nowhere")))
        # an existing empty directory is fine: it gets the marker, and later starts are accepted
        os.chmod(target, 0o755)
        with InProc(target, agentd.FakeBrain()):
            self.assertTrue(os.path.isfile(os.path.join(target, agentd.MARKER)))
        with InProc(target, agentd.FakeBrain()):
            self.assertEqual(state(target)["ok"], True)

    # ---- M2
    def test_shell_kills_every_descendant(self):
        tag = "5%05d" % (os.getpid() % 100000)
        self.addCleanup(kill_marked, "sleep %s" % tag)
        cmds = [("timeout 4000 sleep %s1" % tag, 1),                    # GNU timeout: its own process group
                ("bash -c 'set -m; sleep %s2 & echo started'" % tag, None),
                ("python3 -c \"import subprocess; subprocess.Popen(['sleep', '%s3'], start_new_session=True)\""
                 % tag, None),
                ("python3 -c \"import os, subprocess; subprocess.Popen(['sleep', '%s4'], "
                 "preexec_fn=lambda: os.setpgid(0, 0))\"" % tag, None),
                ("setsid -f sleep %s5 >/dev/null 2>&1" % tag, None),
                ("sh -c '(sleep %s6 &) &'" % tag, None),                 # double fork: re-parented to the guard
                ("grep SigIgn /proc/self/status", None),                 # no signal ignored (Low 1)
                ("kill -TERM $PPID; sleep %s7" % tag, None),             # the command signals the guard
                ("kill -KILL $PPID; echo guard gone", None)]             # ...or kills it: no promise then
        script = [{"content": None, "tool_calls": [
            call("shell", dict({"command": c}, **({"timeout_s": t} if t else {})), "s%d" % i)
            for i, (c, t) in enumerate(cmds)]}, {"content": "ok"}]
        with InProc(self.d, agentd.FakeBrain(script), cwd=self.tmp):
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"}, timeout=60)[-1]["answer"], "ok")
            res = [json.loads(h["msg"]["content"]) for h in dump(self.d) if h["msg"]["role"] == "tool"]
        self.assertEqual(res[0]["timed_out"], "killed after 1 s")
        for r in res[1:6]:
            self.assertEqual(r["exit_code"], 0, r)
            self.assertIn("were killed when its shell exited", r["background"])
        self.assertEqual(res[6]["stdout"], "SigIgn:\t0000000000000000\n")
        self.assertIn("got a signal (from the command itself?) and killed", res[7]["killed"])
        self.assertIn("may still be running", res[8]["warning"])                  # never "killed" then
        self.assertNotIn("background", res[8])
        time.sleep(0.3)
        self.assertEqual(subprocess.run(["pgrep", "-f", "sleep %s" % tag], capture_output=True).stdout, b"")

    def test_foreground_timeout_dies_on_cancel_stop_sigkill_sighup(self):
        tag = "6%05d" % (os.getpid() % 100000)
        self.addCleanup(kill_marked, "sleep %s" % tag)

        def running(n):
            return subprocess.run(["pgrep", "-f", "sleep %s%d" % (tag, n)], capture_output=True).stdout != b""
        for n, how in enumerate(("cancel", "stop", "SIGKILL", "SIGHUP")):
            p = self.start_proc()
            wait_up(self.d, proc=p)
            a = self.ask_bg("SH:timeout 4000 sleep %s%d" % (tag, n))
            wait_for(lambda: running(n), 5, "the command")
            if how == "cancel":
                self.assertEqual(self.tool("ctl", "cancel").stdout, "cancelled turn 1\n")
                a.communicate(timeout=10)
                wait_for(lambda: not running(n), 3, "the command to die on cancel")
                self.tool("ctl", "stop")
            elif how == "stop":
                self.assertEqual(self.tool("ctl", "stop").returncode, 0)
            elif how == "SIGKILL":
                p.kill()
            else:
                p.send_signal(signal.SIGHUP)
            self.assertEqual(p.wait(10), -9 if how == "SIGKILL" else 0, how)
            a.communicate(timeout=10)
            wait_for(lambda: not running(n), 3, "the command to die (%s)" % how)

    # ---- M3
    def test_api_key_never_leaks(self):
        key = "sk-ROUND4-SECRET-0123456789"
        p = self.start_proc("--autosave", "3600", env={"OPENAI_API_KEY": key})
        st = wait_up(self.d, proc=p)
        r = self.tool("ask", "ECHOAUTH please")                         # the endpoint echoes the key back
        self.assertEqual(r.returncode, 1)
        self.assertIn("HTTP 401", r.stderr)
        self.assertIn("received Bearer ***", r.stderr)
        self.assertEqual(self.llm.requests[-1]["auth"], "Bearer " + key)  # it was sent
        self.tool("ask", "SH:env | grep -c OPENAI_API_KEY; echo key=$OPENAI_API_KEY; "
                         "tr '\\0' '\\n' < /proc/%d/environ | grep OPENAI_API_KEY" % st["pid"])
        dumped = self.tool("ctl", "dump").stdout
        out = json.loads([json.loads(x) for x in dumped.splitlines()][-2]["msg"]["content"])["stdout"]
        self.assertEqual(out, "0\nkey=\nOPENAI_API_KEY=%s\n" % ("*" * len(key)))   # agent's block overwritten
        places = {"state": self.tool("ctl", "state").stdout, "dump": dumped}
        self.tool("ctl", "save")
        places["save"] = slurp(self.p("save/saved.jsonl"))
        self.tool("ask", "later")
        places["later request"] = json.dumps(self.llm.requests[-1]["body"])
        with open("/proc/%d/environ" % p.pid, "rb") as f:
            places["/proc/PID/environ"] = f.read().decode("latin-1")
        self.tool("ctl", "stop")
        p.wait(10)
        places["stderr"] = self.err()
        for where, text in places.items():
            self.assertNotIn(key, text, where)
        self.assertIn("***", places["state"])                           # last_error, redacted

    # ---- small ones
    def test_timeout_strings_and_duplicate_ids_on_cancel(self):
        flag = os.path.join(self.tmp, "second-started")
        script = [{"content": None, "tool_calls": [
            call("shell", {"command": "sleep 30", "timeout_s": "1"}, "a"),       # numeric string: used
            call("shell", {"command": "echo x", "timeout_s": "soon"}, "b"),     # not a number: error
            call("shell", {"command": "echo x", "timeout_s": [1]}, "c")]},
            {"content": "t"},
            {"content": None, "tool_calls": [call("shell", {"command": "echo one"}, "dup"),     # same id twice
                                             call("shell", {"command": "touch %s; sleep 30" % flag}, "dup"),
                                             call("shell", {"command": "echo three"}, "z")]}]
        brain = agentd.FakeBrain(script)
        with InProc(self.d, brain, cwd=self.tmp):
            self.assertEqual(request(self.d, {"op": "ask", "text": "t"}, timeout=30)[-1]["answer"], "t")
            tools = [h["msg"]["content"] for h in dump(self.d) if h["msg"]["role"] == "tool"]
            self.assertEqual(json.loads(tools[0])["timed_out"], "killed after 1 s")
            self.assertEqual(tools[1], "error: bad arguments for shell: timeout_s must be a number of seconds, "
                                       "got 'soon'")
            self.assertEqual(tools[2], "error: bad arguments for shell: timeout_s must be a number of seconds, "
                                       "got list")
            a = self.ask_bg("cancel me during the 2nd of 3 calls")
            wait_for(lambda: os.path.exists(flag), 10, "the second call")
            self.assertEqual(self.tool("ctl", "cancel").stdout, "cancelled turn 2\n")
            a.communicate(timeout=10)
            turn = [r["msg"] for r in dump(self.d) if r["turn"] == 2]
            self.assertEqual([m["role"] for m in turn], ["user", "assistant", "tool", "tool", "tool", "assistant"])
            self.assertEqual([m["tool_call_id"] for m in turn[2:5]], ["dup", "dup", "z"])
            self.assertEqual(json.loads(turn[2]["content"])["stdout"], "one\n")
            for m in turn[3:5]:
                self.assertIn("the turn ended before this call finished", m["content"])
            self.assertEqual(self.tool("ask", "next").stdout, "echo: next\n")
            self.assertEqual(message_problems(brain.calls[-1]), [])

    def test_stop_during_tool_with_autosave_then_restart(self):
        p = self.start_proc("--autosave", "3600")
        wait_up(self.d, proc=p)
        a = self.ask_bg("SH:sleep 30")
        wait_for(lambda: state(self.d)["stage"] == "tool", 5, "tool")
        self.assertEqual(self.tool("ctl", "stop").stdout, "stopped (saved first)\n")
        self.assertEqual(p.wait(10), 0)
        a.communicate(timeout=10)
        p = self.start_proc()
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 1)
        msgs = [r["msg"] for r in dump(self.d)]
        self.assertEqual([m["role"] for m in msgs], ["user", "assistant", "tool", "assistant"])
        self.assertIn("Turn 1 ended without an answer: stopped", msgs[-1]["content"])
        self.assertEqual(self.tool("ask", "next").stdout, "fake: next\n")
        self.assertEqual(message_problems(self.llm.requests[-1]["body"]["messages"]), [])
        self.tool("ctl", "stop")
        p.wait(10)

    def test_odd_bytes_in_dir_and_name(self):
        d = os.path.join(self.tmp.encode(), b"b\xffo")
        p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", d, "--name", b"n\xfe",
                              "--brain", "echo"], env=ENV, stderr=subprocess.PIPE, cwd=self.tmp)
        self.procs.append(p)
        dd = d.decode("utf-8", "surrogateescape")
        wait_up(dd, proc=p)
        with open(os.path.join(d, b".aos/decl/aos/name"), "rb") as f:
            self.assertEqual(f.read(), "n�\n".encode())
        self.assertIn("�", state(dd)["name"])
        ctl(dd, "stop")
        _, err = p.communicate(timeout=10)
        self.assertEqual(p.returncode, 0)
        self.assertNotIn(b"Traceback", err)

    def test_final_chmod_fails_or_is_ignored(self):
        fail = self.wrapper(
            "real = os.fchmod\n"
            "def fake(fd, mode):\n"
            "    if mode == agentd.DIR_MODE and stat.S_ISDIR(os.fstat(fd).st_mode) and not os.environ.get('DONE'):\n"
            "        os.environ['DONE'] = '1'\n"
            "        raise PermissionError(1, 'Operation not permitted')\n"
            "    return real(fd, mode)\n"
            "os.fchmod = fake\n")
        r = subprocess.run(fail, capture_output=True, text=True, env=ENV, timeout=20)
        self.assertEqual(r.returncode, 1)
        self.assertIn("Operation not permitted", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual([n for n in ("sock", "say.in", "ctl.in") if os.path.lexists(self.p(n))], [])
        wipe(self.d)
        noop = self.wrapper(
            "real = os.fchmod\n"
            "def fake(fd, mode):\n"
            "    if mode == agentd.DIR_MODE and stat.S_ISDIR(os.fstat(fd).st_mode):\n"
            "        return None\n"
            "    return real(fd, mode)\n"
            "os.fchmod = fake\n")
        with open(os.path.join(self.tmp, "agentd.err"), "w") as err:
            p = subprocess.Popen(noop, env=ENV, stderr=err)
        self.procs.append(p)
        st = wait_up(self.d, proc=p)
        self.assertIs(st["dir_read_only"], False)
        self.assertIn("is still writable after chmod 500", self.err())
        self.tool("ctl", "stop")
        self.assertEqual(p.wait(10), 0)
        with InProc(self.d, agentd.FakeBrain()):
            self.assertIs(state(self.d)["dir_read_only"], True)

    def test_signals_while_starting(self):
        slow = self.wrapper("orig = agentd.Agent._install_tools\n"
                            "def slow(self):\n"
                            "    open(os.path.join(os.path.dirname(self.dir), 'in-setup'), 'w').close()\n"
                            "    time.sleep(3)\n"
                            "    return orig(self)\n"
                            "agentd.Agent._install_tools = slow\n")
        p = subprocess.Popen(slow, env=ENV, stderr=subprocess.PIPE, text=True)
        self.procs.append(p)
        wait_for(lambda: os.path.exists(os.path.join(self.tmp, "in-setup")), 10, "setup")
        p.send_signal(signal.SIGTERM)
        _, err = p.communicate(timeout=10)
        self.assertEqual(p.returncode, 1)
        self.assertIn("stopped by SIGTERM while starting; nothing left running", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(sorted(os.listdir(self.d)), [".aos", "save"])   # no sock, no pipes
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)
        late = self.wrapper("orig = agentd.Agent.serve\n"                # between setup and serving
                            "async def slow(self):\n"
                            "    open(os.path.join(os.path.dirname(self.dir), 'set-up'), 'w').close()\n"
                            "    time.sleep(2)\n"
                            "    return await orig(self)\n"
                            "agentd.Agent.serve = slow\n")
        p = subprocess.Popen(late, env=ENV, stderr=subprocess.PIPE, text=True)
        self.procs.append(p)
        wait_for(lambda: os.path.exists(os.path.join(self.tmp, "set-up")), 10, "set up")
        p.send_signal(signal.SIGINT)
        _, err = p.communicate(timeout=10)
        self.assertEqual(p.returncode, 0)
        self.assertIn("shutting down (SIGINT)", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual([n for n in ("sock", "say.in", "ctl.in") if os.path.lexists(self.p(n))], [])

    def test_stop_after_shutdown_gets_a_final_line(self):
        agent = agentd.Agent(self.d, agentd.FakeBrain(), cwd=self.tmp)
        agent.setup()

        class W:
            def __init__(self):
                self.data = b""

            def write(self, b):
                self.data += b

            async def drain(self):
                pass

        async def go():
            serving = asyncio.ensure_future(agent.serve())
            await asyncio.sleep(0.1)
            await agent.begin_stop("test")
            w = W()
            await agent._ctl("stop", None, w)
            await serving
            return w.data
        self.assertEqual(json.loads(asyncio.run(go()))["status"], "stopped")

    def test_autosave_backs_off_after_failures(self):
        with InProc(self.d, agentd.FakeBrain(), autosave=1):
            os.chmod(self.p("save"), 0o500)                       # saving fails from now on
            self.addCleanup(lambda: os.path.exists(self.p("save")) and os.chmod(self.p("save"), 0o700))
            self.tool("ask", "x")
            time.sleep(5)                                         # tries at about 1 s and 3 s, the next at 7 s
            self.assertEqual(state(self.d)["save_errors"], 2)
            os.chmod(self.p("save"), 0o700)
            wait_for(lambda: state(self.d)["autosaves"] == 1, 10, "the save once it works again")
        self.assertRaises(ValueError, agentd.parse_ctl, "autosave 0.5")


class Endless:
    """A brain that asks for one more tool call every time (a model that never stops)."""

    def __init__(self):
        self.calls, self.spawned = 0, 0

    def describe(self):
        return {"fake": True, "calls": self.calls}

    async def __call__(self, messages, tools):
        self.calls += 1
        await asyncio.sleep(0.002)
        return {"role": "assistant", "content": None,
                "tool_calls": [call("read", {"path": "no-such-file"}, "e%d" % self.calls)]}


class TestRound5(Base):
    """Round 5: no --ws (tools work in the cwd), no limit per turn, save and load take a directory."""

    def save_users(self, d):
        return users_in_file(os.path.join(d, "saved.jsonl"))

    # ---- 1. the cwd is where the tools work
    def test_tools_run_in_cwd(self):
        work = os.path.join(self.tmp, "work")
        os.mkdir(work)
        p = self.start_proc(cwd=work)
        st = wait_up(self.d, proc=p)
        self.assertEqual(st["cwd"], work)
        self.assertEqual(self.tool("ask", "SH:pwd", cwd="/").stdout.strip(),
                         "after tool: " + json.dumps({"exit_code": 0, "stdout": work + "\n", "stderr": ""}))
        r = self.tool("ask", 'TOOL:write {"path": "w.txt", "content": "x"}', cwd="/")
        self.assertIn("wrote 1 bytes to w.txt", r.stdout)
        self.assertEqual(slurp(os.path.join(work, "w.txt")), "x")
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "w.txt")))
        self.tool("ctl", "stop")
        self.assertEqual(p.wait(10), 0)
        for gone in (["--ws", self.tmp], ["--max-rounds", "3"]):               # both options are gone
            r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo"]
                               + gone, capture_output=True, text=True, env=ENV, timeout=10)
            self.assertEqual(r.returncode, 2, gone)
            self.assertIn("unrecognized arguments", r.stderr)
        self.assertNotIn("round_cap", slurp(os.path.join(HERE, "agentd.py")))

    # ---- 2. no limit on model calls per turn
    def test_no_cap_and_cancel_stops_an_endless_turn(self):
        script = [{"content": None, "tool_calls": [call("read", {"path": "nothing"}, "r%d" % i)]}
                  for i in range(60)] + [{"content": "done after 60"}]
        brain = agentd.FakeBrain(script)
        with InProc(self.d, brain):
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"}, timeout=60)[-1]["answer"], "done after 60")
            self.assertEqual(len(brain.calls), 61)
            self.assertEqual([r["msg"]["role"] for r in dump(self.d)], ["user"] + ["assistant", "tool"] * 60
                             + ["assistant"])
            self.assertIsNone(state(self.d)["rounds"])                          # idle: no turn, no count
        endless = Endless()
        d2 = os.path.join(self.tmp, "bob2")
        with InProc(d2, endless):
            res = {}
            th = threading.Thread(target=lambda: res.update(out=request(d2, {"op": "ask", "text": "x"},
                                                                            timeout=60)[-1]))
            th.start()
            wait_for(lambda: (state(d2)["rounds"] or 0) >= 100, 20, "100 rounds")   # past any old cap
            st = state(d2)
            self.assertEqual(st["current"], 1)
            c = ctl(d2, "cancel")[-1]
            th.join(10)
            self.assertEqual((c["status"], res["out"]["status"]), ("cancelled", "cancelled"))
            n = endless.calls
            time.sleep(0.3)
            self.assertEqual(endless.calls, n)                                  # it really stopped
            self.assertIsNone(state(d2)["rounds"])
            self.assertIn("Turn 1 ended without an answer: cancelled", dump(d2)[-1]["msg"]["content"])

    # ---- 3. save to DIR, load from DIR
    def test_save_to_dir_and_load_round_trip(self):
        other = os.path.join(self.tmp, "other")
        with InProc(self.d, agentd.FakeBrain()) as ip:
            self.tool("ask", "one")
            self.tool("ask", "two")
            saved = dump(self.d)
            out = ctl(self.d, "save " + other)[-1]
            self.assertEqual((out["ok"], out["file"], out["dirty"]), (True, os.path.join(other, "saved.jsonl"), True))
            self.assertIn("a copy: the default save directory is unchanged", out["text"])
            self.assertEqual(oct(stat.S_IMODE(os.stat(other).st_mode)), "0o700")         # made owner-only
            self.assertEqual(oct(stat.S_IMODE(os.stat(os.path.join(other, "saved.jsonl")).st_mode)), "0o400")
            self.assertEqual(os.listdir(other), ["saved.jsonl"])
            self.assertEqual(os.listdir(self.p("save")), [])                    # the default one untouched
            st = state(self.d)
            self.assertEqual((st["dirty"], st["saved_at"], st["saves"], st["last_save"]["file"], st["save_dir"]),
                             (True, None, 1, os.path.join(other, "saved.jsonl"), self.p("save")))
            self.tool("ask", "three, unsaved")
            r = self.tool("ctl", "load", other)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, "loaded 2 turns from %s/saved.jsonl; replaced the 3 turns that were in memory "
                                       "(unsaved ones discarded); autosave off; not in the default save directory "
                                       "yet (dirty)\n" % other)
            self.assertEqual(dump(self.d), saved)
            st = state(self.d)
            self.assertEqual((st["turns"], st["dirty"]), (2, True))
            self.assertEqual(request(self.d, {"op": "say", "text": "four"})[-1]["id"], 4)   # ids are not reused
            wait_for(lambda: state(self.d)["turns"] == 3, what="turn four")
            self.assertEqual(ctl(self.d, "save")[-1]["file"], "save/saved.jsonl")          # default: clean
            self.assertFalse(state(self.d)["dirty"])
            self.assertEqual(self.save_users(other), ["one", "two"])           # the copy is not changed by it
            self.tool("ask", "five")
            out = ctl(self.d, "load")[-1]                                       # default directory: clean after
            self.assertEqual((out["status"], out["turns"], out["dirty"], out["discarded_unsaved"]),
                             ("loaded", 3, False, True))
            self.assertEqual(users(self.d), ["one", "two", "four"])
            # saving into the default directory by another name counts as the default one
            self.tool("ask", "six")
            out = ctl(self.d, "save " + os.path.join(self.d, "save", "."))[-1]
            self.assertEqual((out["file"], out["dirty"]), ("save/saved.jsonl", False))
            self.assertIsNone(ip.agent.autosave_handle)

    def test_load_refused_when_busy_and_bad_saves_change_nothing(self):
        other = os.path.join(self.tmp, "other")
        with InProc(self.d, agentd.FakeBrain(delay=2)):
            self.tool("ask", "kept")
            ctl(self.d, "save " + other)
            request(self.d, {"op": "say", "text": "slow"})
            request(self.d, {"op": "say", "text": "queued"})
            wait_for(lambda: state(self.d)["stage"] == "thinking", what="thinking")
            out = ctl(self.d, "load " + other)[-1]
            self.assertEqual((out["ok"], out["status"]), (False, "busy"))
            r = self.tool("ctl", "load", other)
            self.assertEqual(r.returncode, 1)
            self.assertIn("busy: a turn is running or messages are queued", r.stderr)
            put(self.p("ctl.in"), ("load %s\n" % other).encode())
            wait_for(lambda: "load: a turn is running" in (state(self.d)["pipes"]["last_problem"] or ""),
                     what="ctl.in load refused")
            wait_for(lambda: state(self.d)["turns"] == 3, 15, "3 turns")
            before = dump(self.d)
            bad = os.path.join(self.tmp, "bad")
            os.mkdir(bad, 0o700)
            with open(os.path.join(bad, "saved.jsonl"), "w") as f:
                f.write('{"aos_agent_save": 1, "next_id": 2}\nnot json\n')
            empty = os.path.join(self.tmp, "empty")
            os.mkdir(empty, 0o700)
            link = os.path.join(self.tmp, "link")
            os.symlink(other, link)
            open_dir = os.path.join(self.tmp, "open")
            os.mkdir(open_dir)
            os.chmod(open_dir, 0o777)
            for where, why in ((bad, "saved.jsonl line 2"), (empty, "there is no save in %s" % empty),
                               (os.path.join(self.tmp, "nowhere"), "nowhere does not exist"),
                               (link, "is a symbolic link"), (open_dir, "writable by group or others")):
                out = ctl(self.d, "load " + where)[-1]
                self.assertEqual((out["ok"], out["status"]), (False, "load_failed"), where)
                self.assertIn(why, out["msg"])
                self.assertIn("nothing changed", out["msg"])
                self.assertEqual(dump(self.d), before)
            for where, why in ((link, "is a symbolic link"), (open_dir, "writable by group or others"),
                               (os.path.join(self.tmp, "no", "parent"), "its parent directory does not exist")):
                out = ctl(self.d, "save " + where)[-1]
                self.assertEqual((out["ok"], out["status"]), (False, "save_failed"), where)
                self.assertIn(why, out["msg"])
            self.assertEqual(os.listdir(other), ["saved.jsonl"])                # not written through the link
            self.assertEqual(self.save_users(other), ["kept"])
            self.assertEqual(os.listdir(open_dir), [])
            st = state(self.d)
            self.assertEqual((st["turns"], st["save_errors"], st["dirty"]), (3, 3, True))

    def test_relative_dirs_tool_vs_socket_and_ctl_in(self):
        agent_cwd, caller = os.path.join(self.tmp, "agent-cwd"), os.path.join(self.tmp, "caller")
        os.mkdir(agent_cwd)
        os.mkdir(caller)
        with InProc(self.d, agentd.FakeBrain(), cwd=agent_cwd):
            self.tool("ask", "one")
            r = self.tool("ctl", "save", "rel", cwd=caller)                     # tool: from the caller's cwd
            self.assertEqual(r.stdout, "saved 1 turns to %s/rel/saved.jsonl (%d bytes); a copy: the default save "
                                       "directory is unchanged\n"
                             % (caller, os.path.getsize(os.path.join(caller, "rel", "saved.jsonl"))))
            self.assertFalse(os.path.exists(os.path.join(agent_cwd, "rel")))
            r = self.tool("ctl", "save", "sp  ace dir", cwd=caller)            # one argument with spaces
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(os.path.isfile(os.path.join(caller, "sp  ace dir", "saved.jsonl")))
            out = ctl(self.d, "save rel2")[-1]                                  # socket: from the agent's cwd
            self.assertEqual(out["file"], os.path.join(agent_cwd, "rel2", "saved.jsonl"))
            self.assertFalse(os.path.exists(os.path.join(caller, "rel2")))
            put(self.p("ctl.in"), b"save my dir\n")                             # ctl.in: rest of the line
            wait_for(lambda: os.path.exists(os.path.join(agent_cwd, "my dir", "saved.jsonl")), what="ctl.in save")
            self.tool("ask", "two")
            r = self.tool("ctl", "load", "rel", cwd=caller)
            self.assertEqual((r.returncode, users(self.d)), (0, ["one"]), r.stderr)
            self.tool("ask", "three")
            put(self.p("ctl.in"), b"load rel2\n")
            wait_for(lambda: users(self.d) == ["one"], what="ctl.in load")
            self.assertEqual(self.tool("ctl", "load", "", cwd=caller).returncode, 2)

    # ---- startup: --save-dir, --load, --no-load
    def test_save_dir_load_and_no_load_options(self):
        saves = os.path.join(self.tmp, "saves")
        p = self.start_proc("--save-dir", "saves")                              # relative: from the cwd (self.tmp)
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["save_dir"], st["last_save"]), (saves, None))
        self.assertNotIn("save", os.listdir(self.d))                            # no DIR/save then
        self.assertEqual(oct(stat.S_IMODE(os.stat(saves).st_mode)), "0o700")
        self.tool("ask", "one")
        self.assertEqual(self.tool("ctl", "save").stdout.split(" (")[0],
                         "saved 1 turns to %s/saved.jsonl" % saves)
        self.tool("ctl", "stop")
        p.wait(10)
        p = self.start_proc("--save-dir", saves)
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["turns"], st["dirty"]), (1, False))
        self.tool("ctl", "stop")
        p.wait(10)
        p = self.start_proc("--save-dir", saves, "--no-load")                   # a save exists, but start empty
        self.assertEqual(wait_up(self.d, proc=p)["turns"], 0)
        self.tool("ctl", "stop")
        p.wait(10)
        p = self.start_proc("--load", "saves", "--autosave", "1")              # default dir is DIR/save (empty)
        st = wait_up(self.d, proc=p)
        self.assertEqual((st["turns"], st["dirty"], st["save_dir"]), (1, True, self.p("save")))
        self.assertEqual(users(self.d), ["one"])
        wait_for(lambda: os.path.exists(self.p("save/saved.jsonl")), 5, "autosave into the default dir")
        self.tool("ctl", "stop")
        p.wait(10)
        self.assertEqual(users_in_file(self.p("save/saved.jsonl")), ["one"])
        for args, code, why in ((["--load", "nowhere"], 1, "nowhere does not exist"),
                                (["--load", self.tmp], 1, "there is no save in %s" % self.tmp),
                                (["--load", saves, "--no-load"], 2, "not allowed with"),
                                (["--save-dir", self.d], 1, "cannot be the agent's directory itself")):
            r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo"]
                               + args, capture_output=True, text=True, env=ENV, timeout=10, cwd=self.tmp)
            self.assertEqual(r.returncode, code, args)
            self.assertIn(why, r.stderr)
            self.assertNotIn("Traceback", r.stderr)
        link = os.path.join(self.tmp, "link")
        os.symlink(saves, link)
        for opt in ("--save-dir", "--load"):
            r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--brain", "echo",
                                opt, link], capture_output=True, text=True, env=ENV, timeout=10)
            self.assertEqual(r.returncode, 1, opt)
            self.assertIn("is a symbolic link", r.stderr)
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)          # put back after each refusal

    def test_autosave_still_goes_to_the_default_dir(self):
        other = os.path.join(self.tmp, "other")
        with InProc(self.d, agentd.FakeBrain(), autosave=1):
            self.tool("ask", "one")
            out = ctl(self.d, "save " + other)[-1]
            self.assertTrue(out["ok"])
            self.assertTrue(state(self.d)["dirty"])
            wait_for(lambda: os.path.exists(self.p("save/saved.jsonl")), 5, "autosave")
            st = state(self.d)
            self.assertEqual((st["saves"], st["autosaves"], st["dirty"], st["last_save"]["file"]),
                             (2, 1, False, "save/saved.jsonl"))
            self.tool("ask", "two")
            wait_for(lambda: state(self.d)["autosaves"] == 2, 5, "second autosave")
        self.assertEqual(self.save_users(other), ["one"])
        self.assertEqual(users_in_file(self.p("save/saved.jsonl")), ["one", "two"])


class TestHttpEdges(Base):
    def edge(self, behave, path="/v1", timeout=5.0, host="127.0.0.1", family=socket.AF_INET):
        srv = RawSrv(behave, host, family)
        self.addCleanup(srv.close)
        return srv, brain_call(srv.url + path if host == "127.0.0.1" else
                               "http://localhost:%d%s" % (srv.port, path), timeout)

    def test_redirect_continue_and_target(self):
        _, ((kind, msg), _) = self.edge(lambda c, s: c.sendall(http_reply(
            b"", "301 Moved", ["Location: https://elsewhere.example/v1/chat/completions"])))
        self.assertEqual(kind, "error")
        self.assertIn("HTTP 301", msg)
        self.assertIn("redirected to https://elsewhere.example/v1/chat/completions", msg)
        _, (res, _) = self.edge(lambda c, s: c.sendall(b"HTTP/1.1 100 Continue\r\n\r\n" + http_reply()))
        self.assertEqual(res, ("ok", "hi"))
        srv, (res, _) = self.edge(lambda c, s: c.sendall(http_reply()), path="/v1/chat/completions/")
        self.assertEqual((res, srv.requests[-1]), (("ok", "hi"), "POST /v1/chat/completions HTTP/1.1"))
        srv, (res, _) = self.edge(lambda c, s: c.sendall(http_reply()), path="/my v1/ü?q=a b")
        self.assertEqual(srv.requests[-1], "POST /my%20v1/%C3%BC/chat/completions?q=a%20b HTTP/1.1")

    def test_body_ends(self):
        def keep_open(c, s):                    # no length, complete JSON, never closes
            c.sendall(http_reply(length=False))
            time.sleep(10)
        _, (res, secs) = self.edge(keep_open)
        self.assertEqual(res, ("ok", "hi"))
        self.assertLess(secs, 2)

        def until_close_too_big(c, s):
            c.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
            for _ in range(65):
                c.sendall(b"A" * (1 << 20))
        _, ((kind, msg), _) = self.edge(until_close_too_big, timeout=30)
        self.assertIn("reply larger than 67108864 bytes", msg)

        def reset_mid_body(c, s):
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\npartial")
            time.sleep(0.1)
            c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        _, ((kind, msg), _) = self.edge(reset_mid_body)
        self.assertEqual(kind, "error")
        self.assertTrue("reset" in msg or "closed the connection in the middle" in msg, msg)

        def drip(c, s):                         # one byte every 50 ms: the total timeout still holds
            for b in http_reply():
                c.sendall(bytes([b]))
                time.sleep(0.05)
        _, ((kind, msg), secs) = self.edge(drip, timeout=1.0)
        self.assertIn("no reply from", msg)
        self.assertLess(secs, 1.5)

    def test_localhost_falls_back_to_ipv6(self):
        try:
            srv = RawSrv(lambda c, s: c.sendall(http_reply()), "::1", socket.AF_INET6)
        except OSError:
            self.skipTest("no IPv6 loopback")
        self.addCleanup(srv.close)
        self.assertEqual(brain_call("http://localhost:%d/v1" % srv.port)[0], ("ok", "hi"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
