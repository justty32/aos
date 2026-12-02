#!/usr/bin/env python3
"""test_agentd.py - unit tests for agentd.py: in-process fake brain, plus subprocess runs with a fake aos-llm script."""
import asyncio
import json
import os
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import agentd  # noqa: E402

agentd.log = lambda msg: None                         # keep the in-process agent quiet

SCRATCH = os.environ.get("AGENT_SOCK_SCRATCH", os.path.expanduser("~/.aos/scratch/agent-sock-1202"))

# A stand-in for aos-llm: reads the body, answers "fake: <last user text>"; "SLOW" in the text = sleep 30 s first;
# "FAIL" = exit 1 like an aos-llm error; "SHELL" = ask for the shell tool to start two background sleeps and write
# their pids to ./pids, then wait (answers "after tool" once the tool result comes back). Bodies go to $FAKE_LLM_LOG.
FAKE_AOS_LLM = r'''#!/usr/bin/env python3
import json, os, sys, time
assert sys.argv[1:] == ["ask"], sys.argv
body = json.load(sys.stdin)
with open(os.environ["FAKE_LLM_LOG"], "a") as f:
    f.write(json.dumps({"body": body, "kernel": os.environ.get("AOS_LLM_KERNEL"), "pid": os.getpid()}) + "\n")
msgs = body["request"]["messages"]
text = [m for m in msgs if m["role"] == "user"][-1]["content"]
if msgs[-1]["role"] == "tool":
    print(json.dumps({"role": "assistant", "content": "after tool"})); sys.exit(0)
if "SHELL" in text:
    cmd = "sleep 300 & echo $! > pids; sleep 301 & echo $! >> pids; wait"
    print(json.dumps({"role": "assistant", "content": None, "tool_calls": [{"id": "s", "type": "function",
          "function": {"name": "shell", "arguments": json.dumps({"command": cmd})}}]})); sys.exit(0)
if "SLOW" in text:
    time.sleep(30)
if "FAIL" in text:
    sys.stderr.write("aos-llm: error: EndpointFailed fake failure\n"); sys.exit(1)
print(json.dumps({"role": "assistant", "content": "fake: " + text}))
'''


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


def leftovers(tmp):
    """PIDs of processes whose command line mentions tmp."""
    pids = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open("/proc/%s/cmdline" % pid, "rb") as f:
                if tmp.encode() in f.read():
                    pids.append(int(pid))
        except OSError:
            pass
    return pids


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


def wait_up(d, secs=10):
    end = time.monotonic() + secs
    while time.monotonic() < end:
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
                                   "--seconds", "120", "--stop", self.stop, "--out", self.log, self.d])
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


class InProc:
    """Run an Agent with an in-process brain on a thread."""

    def __init__(self, d, brain, **kw):
        self.agent = agentd.Agent(d, brain, ws=kw.pop("ws", os.path.dirname(d)), **kw)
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

    def tearDown(self):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
            p.communicate()
        for pid in leftovers(self.tmp):                  # should be none; see test_sigkill_leaves_no_child
            os.kill(pid, signal.SIGKILL)
        for root, dirs, files in os.walk(self.tmp):
            os.chmod(root, 0o755)
        shutil.rmtree(self.tmp)

    def start_proc(self, *extra):
        """Run agentd.py as its own process with the fake aos-llm script."""
        fake = os.path.join(self.tmp, "fake-aos-llm")
        if not os.path.exists(fake):
            with open(fake, "w") as f:
                f.write(FAKE_AOS_LLM)
            os.chmod(fake, 0o755)
        env = dict(os.environ, FAKE_LLM_LOG=os.path.join(self.tmp, "llm.log"))
        p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--ws", self.tmp,
                              "--aos-llm", fake, "--kernel", self.tmp, *extra],
                             env=env, stderr=subprocess.PIPE, text=True)
        self.procs.append(p)
        return p

    def tool(self, name, *args, cwd=None, timeout=20):
        return subprocess.run([os.path.join(self.d, name), *args], cwd=cwd or self.tmp, capture_output=True,
                              text=True, timeout=timeout, stdin=subprocess.DEVNULL)

    def p(self, name):
        return os.path.join(self.d, name)


class TestBasics(Base):
    def test_layout_and_permissions(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(sorted(os.listdir(self.d)),
                             [".aos", "ask", "ctl", "ctl.in", "history.out", "say", "say.in", "sock", "state.out"])
            kind = lambda n: stat.S_IFMT(os.lstat(self.p(n)).st_mode)          # noqa: E731
            mode = lambda n: stat.S_IMODE(os.lstat(self.p(n)).st_mode)         # noqa: E731
            for t in agentd.TOOL_NAMES:                       # tools: read+execute, no write
                self.assertEqual((kind(t), mode(t)), (stat.S_IFREG, 0o555), t)
                self.assertTrue(os.access(self.p(t), os.X_OK) and not os.access(self.p(t), os.W_OK), t)
            self.assertEqual((kind("sock"), mode("sock")), (stat.S_IFSOCK, 0o600))
            for f in agentd.FIFO_NAMES:                       # write-only named pipes
                self.assertEqual((kind(f), mode(f)), (stat.S_IFIFO, 0o200), f)
                self.assertEqual([os.access(self.p(f), m) for m in (os.R_OK, os.W_OK, os.X_OK)],
                                 [False, True, False], f)
            for n in (".aos", ".aos/decl", ".aos/decl/aos"):
                self.assertEqual((kind(n), mode(n)), (stat.S_IFDIR, 0o755), n)
            for n in ("name", "description"):
                self.assertEqual((kind(".aos/decl/aos/" + n), mode(".aos/decl/aos/" + n)), (stat.S_IFREG, 0o444))
            with open(self.p(".aos/decl/aos/name")) as f:
                self.assertEqual(f.read(), "bob\n")
            with open(self.p(".aos/decl/aos/description")) as f:
                desc = f.read()
            for word in ("say TEXT", "ask TEXT", "ctl CMD", "autosave SECONDS", "history.out", "state.out",
                         "say.in", "ctl.in", "sock", '"op": "ctl"', "Nothing is written to disk unless you ask",
                         "the whole conversation is gone", "saved.jsonl"):
                self.assertIn(word, desc)
            self.assertNotIn(self.tmp, desc)                  # no absolute paths
            ctl(self.d, "save")
            self.assertEqual((kind("saved.jsonl"), mode("saved.jsonl")), (stat.S_IFREG, 0o444))
        self.assertEqual(sorted(os.listdir(self.d)),          # sock and pipes removed on a clean stop
                         [".aos", "ask", "ctl", "history.out", "saved.jsonl", "say", "state.out"])

    def test_say_ask_ctl_tools(self):
        with InProc(self.d, agentd.FakeBrain()):
            r = self.tool("say", "hello")
            self.assertEqual((r.returncode, r.stdout), (0, "1\n"))
            r = self.tool("ask", "how", "are", "you")
            self.assertEqual((r.returncode, r.stdout), (0, "echo: how are you\n"))
            st = json.loads(self.tool("ctl", "state").stdout)
            self.assertEqual((st["stage"], st["queue"], st["turns"], st["autosave"], st["dirty"]),
                             ("idle", 0, 2, None, True))
            r = subprocess.run([self.p("ask")], input="from stdin", capture_output=True, text=True)
            self.assertEqual(r.stdout, "echo: from stdin\n")
            r = self.tool("ctl", "dump")
            lines = [json.loads(x) for x in r.stdout.splitlines()]
            self.assertEqual([(x["turn"], x["msg"]["role"]) for x in lines],
                             [(1, "user"), (1, "assistant"), (2, "user"), (2, "assistant"),
                              (3, "user"), (3, "assistant")])
            self.assertEqual(self.tool("ctl").returncode, 2)                     # no command
            r = self.tool("ctl", "dance")
            self.assertEqual(r.returncode, 1)
            self.assertIn("save, dump, state, stop, autosave", r.stderr)
            for bad in (["autosave"], ["autosave", "-1"], ["autosave", "soon"], ["save", "now"]):
                self.assertEqual(self.tool("ctl", *bad).returncode, 1, bad)
            self.assertEqual(self.tool("ctl", "autosave", "30").stdout,
                             "autosave every 30 s (only when there is something new)\n")
            self.assertEqual(self.tool("ctl", "autosave", "off").stdout, "autosave off\n")
            self.assertEqual(self.tool("state.out", "x").returncode, 2)
            r = self.tool("ctl", "stop")
            self.assertEqual((r.returncode, r.stdout), (0, "stopped\n"))
        self.assertFalse(os.path.exists(self.p("sock")))
        self.assertFalse(os.path.exists(self.p("saved.jsonl")))             # stop without autosave: no save

    def test_tools_from_other_cwd_and_absolute_path(self):
        with InProc(self.d, agentd.FakeBrain()):
            r = subprocess.run([self.p("ask"), "x"], cwd="/", capture_output=True, text=True)
            self.assertEqual(r.stdout, "echo: x\n")
            rel = os.path.relpath(self.p("state.out"), self.tmp)
            r = subprocess.run(["./" + rel], cwd=self.tmp, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0)
            link = os.path.join(self.tmp, "bob-ask")
            os.symlink(self.p("ask"), link)
            r = subprocess.run([link, "via link"], cwd="/", capture_output=True, text=True)
            self.assertEqual(r.stdout, "echo: via link\n")
        r = self.tool("state.out")
        self.assertEqual(r.returncode, 3)
        self.assertIn("not running", r.stderr)
        self.assertEqual(self.tool("say").returncode, 2)

    def test_out_tools_from_other_cwd(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.tool("ask", "one")
            self.tool("ask", "two")
            out = os.path.join(self.tmp, "history.jsonl")
            for _ in range(2):                                # bob/history.out >> history.jsonl, from /
                subprocess.run("%s >> %s" % (self.p("history.out"), out), shell=True, cwd="/", check=True)
            with open(out) as f:
                lines = [json.loads(x) for x in f]
            self.assertEqual(len(lines), 8)
            self.assertEqual(lines[:4], lines[4:])
            self.assertEqual([x["msg"]["content"] for x in lines[:4]], ["one", "echo: one", "two", "echo: two"])
            self.assertEqual(lines[:4], dump(self.d))
            r = subprocess.run([self.p("state.out")], cwd="/", capture_output=True, text=True)
            self.assertEqual(json.loads(r.stdout)["turns"], 2)
            r = subprocess.run("%s | head -c 10" % self.p("history.out"), shell=True, capture_output=True, text=True)
            self.assertEqual(r.stderr, "")
        self.assertFalse(os.path.exists(self.p("saved.jsonl")))

    def test_reply_on_same_connection(self):
        with InProc(self.d, agentd.FakeBrain()):
            out = request(self.d, {"op": "ask", "text": "hi"})
            self.assertEqual(out[0], {"event": "queued", "id": 1, "position": 0})
            self.assertEqual(out[1]["event"], "started")
            self.assertEqual(out[-1], {"ok": True, "status": "done", "id": 1, "answer": "echo: hi"})
            out = request(self.d, {"op": "say", "text": "yo"})
            self.assertEqual(out, [{"ok": True, "status": "queued", "id": 2, "position": 0}])

    def test_three_concurrent_asks_in_order(self):
        brain = agentd.FakeBrain(delay=0.2)
        with InProc(self.d, brain):
            socks = []
            for i in range(3):
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.settimeout(10)
                s.connect(self.p("sock"))
                s.sendall((json.dumps({"op": "ask", "text": "q%d" % i}) + "\n").encode())
                socks.append(s)
                time.sleep(0.05)           # arrival order = send order
            st = state(self.d)
            self.assertEqual((st["stage"], st["queue"], st["waiting"]), ("thinking", 2, 3))
            finals = []
            for s in socks:
                lines = [json.loads(x) for x in s.makefile("rb")]
                finals.append(lines[-1])
                s.close()
            self.assertEqual([f["answer"] for f in finals], ["echo: q0", "echo: q1", "echo: q2"])
            self.assertEqual([f["id"] for f in finals], [1, 2, 3])
            self.assertEqual([m["content"] for m in brain.calls[2] if m["role"] == "user"], ["q0", "q1", "q2"])

    def test_state_answers_during_slow_model_call(self):
        with InProc(self.d, agentd.FakeBrain(delay=1.5)):
            request(self.d, {"op": "say", "text": "slow"})
            time.sleep(0.1)
            t0 = time.monotonic()
            st = state(self.d)
            self.assertLess(time.monotonic() - t0, 0.2)
            self.assertEqual((st["stage"], st["current"]), ("thinking", 1))
            self.assertEqual(dump(self.d), [])            # the turn in progress is not in the dump

    def test_malformed_requests(self):
        with InProc(self.d, agentd.FakeBrain()):
            for raw in [b"garbage\n", b"[1,2]\n", b'{"op": "dance"}\n', b'{"op": "say"}\n',
                        b'{"op": "ask", "text": "  "}\n', b"\n", b'{"op": "say", "text": 5}\n',
                        b"\xff\xfe\n", b'{"op": "state"}\n', b'{"op": "ctl"}\n', b'{"op": "ctl", "cmd": 3}\n',
                        b'{"op": "ctl", "cmd": "autosave 0"}\n']:
                out = request(self.d, None, raw=raw)
                self.assertEqual(len(out), 1, raw)
                self.assertEqual((out[0]["ok"], out[0]["error"]), (False, "BadRequest"), raw)
            out = request(self.d, None, raw=b"x" * (agentd.MAX_LINE + 10))
            self.assertEqual(out[0]["error"], "BadRequest")
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)     # connect and hang up without a line
            s.connect(self.p("sock"))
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
        with InProc(self.d, brain, ws=ws):
            time.sleep(0.2)
            before = snapshot(self.d)
            with Watch(self.d, os.path.join(self.tmp, "watch.tsv")) as w:
                for i in range(3):                    # 3 turns, each 2 model calls + 2 tool calls
                    self.assertEqual(self.tool("ask", "turn %d" % i).stdout, "done\n")
                for i in range(3):
                    request(self.d, {"op": "ask", "text": "plain %d" % i})
                self.tool("say", "queued")
                wait_for(lambda: state(self.d)["turns"] == 7, what="7 turns")
                self.tool("ctl", "state")
                self.tool("ctl", "dump")
                self.tool("history.out")
                self.tool("state.out")
                self.tool("ctl", "autosave", "off")
            self.assertEqual(w.events(), [])
            self.assertEqual(snapshot(self.d), before)
            self.assertEqual(len(brain.calls), 10)
        self.assertEqual(sorted(os.listdir(ws)), ["a.txt"])


class TestSave(Base):
    def test_save_kill_restart_restores(self):
        p = self.start_proc()
        wait_up(self.d)
        self.tool("ask", "first")
        self.tool("ask", "second")
        with Watch(self.d, os.path.join(self.tmp, "save.tsv")) as w:
            r = self.tool("ctl", "save")
        self.assertEqual((r.returncode, r.stdout), (0, "saved 2 turns to saved.jsonl (%d bytes)\n"
                                                    % os.path.getsize(self.p("saved.jsonl"))))
        events = w.events()
        self.assertIn("MOVED_TO " + self.p("saved.jsonl"), events)
        self.assertEqual({e.split()[1] for e in events}, {self.p(".saved.jsonl.tmp"), self.p("saved.jsonl")})
        saved = dump(self.d)
        st = state(self.d)
        self.assertEqual((st["dirty"], st["saves"]), (False, 1))
        self.tool("ask", "third, never saved")
        self.assertTrue(state(self.d)["dirty"])
        p.kill()
        p.wait()
        self.assertTrue(os.path.exists(self.p("say.in")))      # SIGKILL leaves sock and pipes behind
        p = self.start_proc()
        st = wait_up(self.d)
        self.assertEqual((st["turns"], st["messages"], st["dirty"], st["next_id"]), (2, 4, False, 3))
        self.assertEqual(dump(self.d), saved)
        self.assertEqual(self.tool("ask", "fourth").stdout, "fake: fourth\n")
        with open(os.path.join(self.tmp, "llm.log")) as f:
            last = json.loads(f.readlines()[-1])["body"]["request"]["messages"]
        self.assertEqual([m["content"] for m in last[1:]], ["first", "fake: first", "second", "fake: second", "fourth"])
        self.assertEqual(request(self.d, {"op": "say", "text": "x"})[-1]["id"], 4)
        self.tool("ctl", "stop")
        p.wait(10)

    def test_no_save_restart_starts_empty(self):
        p = self.start_proc()
        wait_up(self.d)
        self.tool("ask", "one")
        p.kill()
        p.wait()
        p = self.start_proc()
        self.assertEqual(wait_up(self.d)["turns"], 0)
        self.tool("ask", "two")
        self.assertEqual(self.tool("ctl", "stop").stdout, "stopped\n")      # clean stop, autosave off: no save
        p.wait(10)
        self.assertFalse(os.path.exists(self.p("saved.jsonl")))
        p = self.start_proc()
        self.assertEqual(wait_up(self.d)["turns"], 0)
        self.tool("ctl", "stop")
        p.wait(10)

    def test_half_written_and_broken_save_file(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.tool("ask", "one")
            ctl(self.d, "save")
        with open(self.p(".saved.jsonl.tmp"), "w") as f:     # a save interrupted by a crash
            f.write('{"aos_agent_save": 1, "next_id": 9')
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(state(self.d)["turns"], 1)
            self.assertFalse(os.path.exists(self.p(".saved.jsonl.tmp")))
        os.chmod(self.p("saved.jsonl"), 0o644)
        with open(self.p("saved.jsonl"), "a") as f:
            f.write("not json\n")
        with self.assertRaises(agentd.SetupError) as cm:
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertIn("line 4", str(cm.exception))

    def test_autosave_only_when_dirty(self):
        with InProc(self.d, agentd.FakeBrain(), autosave=0.3) as ip:
            a = ip.agent
            time.sleep(0.8)
            self.assertFalse(os.path.exists(self.p("saved.jsonl")))     # nothing new: nothing written
            self.assertIsNone(a.autosave_handle)                        # and no timer armed
            self.tool("ask", "one")
            wait_for(lambda: os.path.exists(self.p("saved.jsonl")), 3, "first autosave")
            self.assertIsNone(a.autosave_handle)
            with Watch(self.d, os.path.join(self.tmp, "idle.tsv")) as w:
                time.sleep(1.5)                                         # five periods, clean
            self.assertEqual(w.events(), [])
            st = state(self.d)
            self.assertEqual((st["saves"], st["autosaves"], st["dirty"]), (1, 1, False))
            for i in range(3):                                          # three turns inside one period
                request(self.d, {"op": "say", "text": "burst %d" % i})
            wait_for(lambda: state(self.d)["autosaves"] == 2, 3, "second autosave")
            time.sleep(0.8)
            self.assertEqual(state(self.d)["autosaves"], 2)             # one write for the burst
            with open(self.p("saved.jsonl")) as f:
                self.assertEqual(len(f.readlines()), 1 + 8)
            self.assertEqual(self.tool("ctl", "autosave", "off").returncode, 0)
            self.tool("ask", "unsaved")
            time.sleep(0.8)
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
        with InProc(self.d, agentd.FakeBrain()) as ip:                  # the setting comes back too
            st = state(self.d)
            self.assertEqual((st["turns"], st["autosave"]), (6, 30))

    def test_autosave_option_on_start(self):
        p = self.start_proc("--autosave", "0.2")
        self.assertEqual(wait_up(self.d)["autosave"], 0.2)
        self.tool("ask", "x")
        wait_for(lambda: os.path.exists(self.p("saved.jsonl")), 3, "autosave")
        p.kill()
        p.wait()
        p = self.start_proc("--autosave", "off")                      # the option wins over the saved setting
        st = wait_up(self.d)
        self.assertEqual((st["turns"], st["autosave"]), (1, None))
        self.tool("ctl", "stop")
        p.wait(10)
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", self.d, "--autosave", "-3"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


class TestPipes(Base):
    def test_say_in_delivery(self):
        with InProc(self.d, agentd.FakeBrain()):
            put(self.p("say.in"), b"a\nb\n\nc\n")                     # several lines in one write; blank skipped
            wait_for(lambda: state(self.d)["turns"] == 3, what="3 turns")
            self.assertEqual([r["msg"]["content"] for r in dump(self.d) if r["msg"]["role"] == "user"],
                             ["a", "b", "c"])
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
            users = [r["msg"]["content"] for r in dump(self.d) if r["msg"]["role"] == "user"]
            self.assertEqual(users[3:], ["from echo", "appended", "naïve", "no newline", "after long"])
            st = state(self.d)
            self.assertEqual((st["pipes"]["say.in"], st["pipes"]["bad"]), (8, 1))
            self.assertIn("longer than", st["pipes"]["last_problem"])

    def test_ctl_in_delivery_and_refusals(self):
        with InProc(self.d, agentd.FakeBrain()):
            self.tool("ask", "one")
            put(self.p("ctl.in"), b"autosave 60\ndump\nstate\nbogus\nsave\n")
            wait_for(lambda: os.path.exists(self.p("saved.jsonl")), what="save via ctl.in")
            st = state(self.d)
            self.assertEqual((st["autosave"], st["saves"], st["dirty"]), (60, 1, False))
            self.assertEqual((st["pipes"]["ctl.in"], st["pipes"]["refused"], st["pipes"]["bad"]), (5, 2, 1))
            self.assertIn("bogus", st["pipes"]["last_problem"])
            put(self.p("ctl.in"), b"autosave off\n")
            wait_for(lambda: state(self.d)["autosave"] is None, what="autosave off")
            put(self.p("ctl.in"), b"stop\n")
            wait_for(lambda: not os.path.exists(self.p("sock")), what="stop via ctl.in")
        for n in agentd.FIFO_NAMES:
            self.assertFalse(os.path.exists(self.p(n)))

    def test_idle_cpu_with_pipes_open(self):
        p = self.start_proc()
        wait_up(self.d)
        os.close(os.open(self.p("say.in"), os.O_WRONLY))               # writer opens and closes: no EOF spin
        os.close(os.open(self.p("ctl.in"), os.O_WRONLY))
        self.tool("ask", "hi")
        time.sleep(0.3)
        n0 = cpu_ns(p.pid)
        time.sleep(2)
        self.assertEqual(cpu_ns(p.pid) - n0, 0)
        self.tool("ctl", "stop")
        p.wait(10)

    def test_leftover_pipe_on_start(self):
        os.makedirs(self.d)
        os.mkfifo(self.p("say.in"), 0o200)                             # left by a crashed agent
        got = []
        writer = threading.Thread(target=lambda: got.append(put(self.p("say.in"), b"while down\n")), daemon=True)
        os.chmod(self.p("say.in"), 0o600)
        writer.start()                                                  # blocks in open(): nobody reads yet
        time.sleep(0.3)
        self.assertTrue(writer.is_alive())
        with InProc(self.d, agentd.FakeBrain()):
            writer.join(5)
            self.assertFalse(writer.is_alive())
            wait_for(lambda: state(self.d)["turns"] == 1, what="the blocked writer's message")
            self.assertEqual(dump(self.d)[0]["msg"]["content"], "while down")
            self.assertEqual(stat.S_IMODE(os.lstat(self.p("say.in")).st_mode), 0o200)
        with open(self.p("ctl.in"), "w") as f:                          # echo save > ctl.in while stopped
            f.write("save\n")
        with self.assertRaises(agentd.SetupError) as cm:
            agentd.Agent(self.d, agentd.FakeBrain()).setup()
        self.assertIn("not a named pipe", str(cm.exception))
        with open(self.p("ctl.in")) as f:
            self.assertEqual(f.read(), "save\n")                        # left alone


class TestToolLoop(Base):
    def test_shell_read_write_edit(self):
        ws = os.path.join(self.tmp, "ws")
        os.mkdir(ws)
        script = [
            {"content": None, "tool_calls": [call("write", {"path": "a.txt", "content": "one two\n"}, "w"),
                                             call("edit", {"path": "a.txt", "old_string": "two",
                                                           "new_string": "three"}, "e")]},
            {"content": None, "tool_calls": [call("read", {"path": "a.txt"}, "r"),
                                             call("shell", {"command": "cat a.txt; echo err >&2; exit 3"}, "s")]},
            {"content": None, "tool_calls": [call("edit", {"path": "a.txt", "old_string": "zzz", "new_string": ""}),
                                             call("nope", {}), call("read", {"path": "missing"}),
                                             {"id": "b", "function": {"name": "shell", "arguments": "{bad"}}]},
            {"content": "all done"},
        ]
        brain = agentd.FakeBrain(script)
        with InProc(self.d, brain, ws=ws):
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"})[-1]["answer"], "all done")
            hist = dump(self.d)
        with open(os.path.join(ws, "a.txt")) as f:
            self.assertEqual(f.read(), "one three\n")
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
        self.assertEqual([t["tool_call_id"] for t in tools[:4]], ["w", "e", "r", "s"])
        self.assertEqual(len(brain.calls), 4)
        self.assertEqual(brain.calls[3][-1]["role"], "tool")      # results were sent back to the model

    def test_shell_timeout_cap_and_fifo(self):
        os.mkfifo(os.path.join(self.tmp, "fifo"))
        script = [{"content": None, "tool_calls": [
            call("shell", {"command": "sleep 30 & sleep 30", "timeout_s": 0.5}, "t"),
            call("shell", {"command": "head -c 200000 /dev/zero"}, "c"),
            call("write", {"path": "fifo", "content": "x"}, "f"),
            call("read", {"path": "fifo"}, "g")]}, {"content": "ok"}]
        with InProc(self.d, agentd.FakeBrain(script), output_cap=1000):
            t0 = time.monotonic()
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"})[-1]["answer"], "ok")
            self.assertLess(time.monotonic() - t0, 5)
            tools = [h["msg"]["content"] for h in dump(self.d) if h["msg"]["role"] == "tool"]
        t = json.loads(tools[0])
        self.assertEqual(t["exit_code"], None)
        self.assertIn("killed after 0.5 s", t["timed_out"])
        c = json.loads(tools[1])
        self.assertEqual((len(c["stdout"]), c["exit_code"]), (1000, 0))
        self.assertIn("truncated", c)
        self.assertTrue(tools[2].startswith("error: "), tools[2])
        self.assertTrue(tools[3].startswith("error: "), tools[3])

    def test_round_cap(self):
        brain = agentd.FakeBrain([{"content": None, "tool_calls": [call("shell", {"command": "true"})]}] * 3)
        with InProc(self.d, brain, max_rounds=3):
            out = request(self.d, {"op": "ask", "text": "loop"})[-1]
            self.assertEqual((out["ok"], out["status"]), (False, "round_cap"))
            self.assertEqual(len(brain.calls), 3)
            st = state(self.d)
            self.assertEqual((st["turns"], st["dirty"]), (0, False))   # a failed turn is not kept
            r = self.tool("ask", "again")
            self.assertEqual(r.returncode, 0)
            self.assertEqual([m["role"] for m in brain.calls[-1]], ["system", "user"])
            self.assertEqual([r["turn"] for r in dump(self.d)], [2, 2])

    def test_brain_error_fails_turn_only(self):
        brain = agentd.FakeBrain([agentd.BrainError("aos-llm: error: EndpointFailed boom")])
        with InProc(self.d, brain):
            r = self.tool("ask", "x")
            self.assertEqual(r.returncode, 1)
            self.assertIn("brain_error", r.stderr)
            self.assertIn("EndpointFailed boom", r.stderr)
            self.assertEqual(self.tool("ask", "y").stdout, "echo: y\n")

    def test_broken_model_reply_fails_turn_only(self):
        brain = agentd.FakeBrain([{"content": None, "tool_calls": ["not a call"]}])
        with InProc(self.d, brain):
            out = request(self.d, {"op": "ask", "text": "x"})[-1]
            self.assertEqual((out["ok"], out["status"]), (False, "internal_error"))
            self.assertEqual(self.tool("ask", "y").stdout, "echo: y\n")


class TestLifecycle(Base):
    def test_stale_socket(self):
        os.makedirs(self.d)
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.bind(self.p("sock"))
        s.close()                                         # socket file left, nobody listening
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(self.tool("ask", "hi").stdout, "echo: hi\n")

    def test_not_a_socket_is_left_alone(self):
        os.makedirs(self.d)
        with open(self.p("sock"), "w") as f:
            f.write("mine")
        with self.assertRaises(agentd.SetupError):
            agentd.Agent(self.d, agentd.FakeBrain()).setup()

    def test_second_instance_refused(self):
        p = self.start_proc()
        st = wait_up(self.d)
        p2 = self.start_proc()
        _, err = p2.communicate(timeout=10)
        self.assertEqual(p2.returncode, 1)
        self.assertIn("owned by a running agent (pid %d)" % st["pid"], err)
        self.assertEqual(self.tool("ask", "still mine").stdout, "fake: still mine\n")
        self.assertEqual(self.tool("ctl", "stop").returncode, 0)
        self.assertEqual(p.wait(10), 0)

    def test_aos_llm_backend_and_dies_mid_turn(self):
        p = self.start_proc("--endpoint", "turn")
        wait_up(self.d)
        self.assertEqual(self.tool("ask", "hello").stdout, "fake: hello\n")
        with open(os.path.join(self.tmp, "llm.log")) as f:
            sent = json.loads(f.readline())
        self.assertEqual(sent["kernel"], self.tmp)
        self.assertEqual(sent["body"]["endpoint"], "turn")
        self.assertEqual([t["function"]["name"] for t in sent["body"]["request"]["tools"]],
                         ["shell", "read", "write", "edit"])
        ask = subprocess.Popen([self.p("ask"), "SLOW"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.procs.append(ask)
        time.sleep(0.5)
        t0 = time.monotonic()
        st = state(self.d)                                 # the model call is a child process; state still answers
        self.assertLess(time.monotonic() - t0, 0.2)
        self.assertEqual((st["stage"], st["spawned"]), ("thinking", 2))
        p.kill()
        p.wait()
        out, err = ask.communicate(timeout=10)
        self.assertEqual(ask.returncode, 4)
        self.assertIn("connection closed before the agent answered", err)
        p = self.start_proc()                                # stale sock and pipes after SIGKILL: restart works
        self.assertEqual(wait_up(self.d)["turns"], 0)        # nothing was saved
        self.tool("ctl", "stop")
        p.wait(10)

    def test_sigkill_leaves_no_child(self):
        p = self.start_proc()
        wait_up(self.d)
        ask = subprocess.Popen([self.p("ask"), "SLOW"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.procs.append(ask)
        wait_for(lambda: os.path.exists(os.path.join(self.tmp, "llm.log")), what="aos-llm child")
        with open(os.path.join(self.tmp, "llm.log")) as f:
            llm_pid = json.loads(f.readline())["pid"]
        self.assertTrue(alive(llm_pid))
        p.kill()
        p.wait()
        ask.communicate(timeout=10)
        wait_for(lambda: not alive(llm_pid), 3, "aos-llm child to die with the agent")
        # the shell tool: its command's background children die too
        p = self.start_proc()
        wait_up(self.d)
        ask = subprocess.Popen([self.p("ask"), "SHELL"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.procs.append(ask)
        pidfile = os.path.join(self.tmp, "pids")
        wait_for(lambda: os.path.exists(pidfile) and len(slurp(pidfile).split()) == 2, what="shell children")
        kids = [int(x) for x in slurp(pidfile).split()]
        self.assertTrue(all(alive(k) for k in kids))
        self.assertEqual(state(self.d)["stage"], "tool")
        p.kill()
        p.wait()
        ask.communicate(timeout=10)
        wait_for(lambda: not any(alive(k) for k in kids), 3, "shell children to die with the agent")
        wait_for(lambda: leftovers(self.tmp) == [], 3, "no process mentioning the test dir")

    def test_stop_aborts_turn_and_drops_queue(self):
        p = self.start_proc()
        wait_up(self.d)
        ask = subprocess.Popen([self.p("ask"), "SLOW"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.procs.append(ask)
        time.sleep(0.4)
        self.assertEqual(self.tool("say", "queued one").stdout, "2\n")
        t0 = time.monotonic()
        out = ctl(self.d, "stop")
        self.assertLess(time.monotonic() - t0, 6)
        self.assertEqual(out[-1], {"ok": True, "status": "stopped", "dropped": [2], "saved": False})
        _, err = ask.communicate(timeout=10)
        self.assertEqual(ask.returncode, 1)
        self.assertIn("stopped", err)
        self.assertEqual(p.wait(10), 0)
        for n in ("sock",) + agentd.FIFO_NAMES:
            self.assertFalse(os.path.exists(self.p(n)), n)
        self.assertEqual(leftovers(self.tmp), [])        # the aos-llm child was terminated, too

    def test_sigterm(self):
        p = self.start_proc()
        wait_up(self.d)
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(10), 0)
        for n in ("sock",) + agentd.FIFO_NAMES:
            self.assertFalse(os.path.exists(self.p(n)), n)


if __name__ == "__main__":
    unittest.main(verbosity=2)
