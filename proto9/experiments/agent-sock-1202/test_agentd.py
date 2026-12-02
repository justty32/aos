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
# "FAIL" = exit 1 like an aos-llm error. Each body is appended to $FAKE_LLM_LOG.
FAKE_AOS_LLM = r'''#!/usr/bin/env python3
import json, os, sys, time
assert sys.argv[1:] == ["ask"], sys.argv
body = json.load(sys.stdin)
with open(os.environ["FAKE_LLM_LOG"], "a") as f:
    f.write(json.dumps({"body": body, "kernel": os.environ.get("AOS_LLM_KERNEL")}) + "\n")
text = [m for m in body["request"]["messages"] if m["role"] == "user"][-1]["content"]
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


def wait_up(d, secs=10):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        try:
            return request(d, {"op": "state"}, timeout=2)[-1]
        except (OSError, ValueError, IndexError):
            time.sleep(0.02)
    raise AssertionError("agent in %s did not come up" % d)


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
                request(self.d, {"op": "stop"})
            except OSError:
                pass
            self.thread.join(10)
        assert not self.thread.is_alive()


def call(name, fn_args, cid="c1"):
    return {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(fn_args)}}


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
        for pid in leftovers(self.tmp):                  # e.g. the fake aos-llm orphaned by a SIGKILLed agent
            os.kill(pid, signal.SIGKILL)
        for root, dirs, files in os.walk(self.tmp):
            os.chmod(root, 0o755)
        shutil.rmtree(self.tmp)

    def history(self):
        with open(os.path.join(self.d, "history.jsonl")) as f:
            return [json.loads(line) for line in f]

    def start_proc(self, *extra, aos_llm=True):
        """Run agentd.py as its own process with the fake aos-llm script."""
        fake = os.path.join(self.tmp, "fake-aos-llm")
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


class TestBasics(Base):
    def test_layout_and_permissions(self):
        with InProc(self.d, agentd.FakeBrain()):
            mode = lambda n: stat.S_IMODE(os.stat(os.path.join(self.d, n)).st_mode)  # noqa: E731
            for t in agentd.TOOL_NAMES:
                self.assertEqual(mode(t), 0o555, t)          # tools: no write bit
            self.assertEqual(mode("sock"), 0o600)
            self.assertTrue(stat.S_ISSOCK(os.stat(os.path.join(self.d, "sock")).st_mode))
            self.assertEqual(mode("history.jsonl"), 0o444)
            self.assertEqual(mode(".aos/decl/aos/name"), 0o444)
            with open(os.path.join(self.d, ".aos/decl/aos/name")) as f:
                self.assertEqual(f.read(), "bob\n")
            with open(os.path.join(self.d, ".aos/decl/aos/description")) as f:
                self.assertIn("ask TEXT", f.read())
            self.assertEqual(sorted(os.listdir(self.d)),
                             [".aos", "ask", "history.jsonl", "say", "sock", "state", "stop"])

    def test_say_ask_state_stop_tools(self):
        with InProc(self.d, agentd.FakeBrain()):
            r = self.tool("say", "hello")
            self.assertEqual((r.returncode, r.stdout), (0, "1\n"))
            r = self.tool("ask", "how", "are", "you")
            self.assertEqual((r.returncode, r.stdout), (0, "echo: how are you\n"))
            st = json.loads(self.tool("state").stdout)
            self.assertEqual((st["stage"], st["queue"], st["turns"]), ("idle", 0, 2))
            r = subprocess.run([os.path.join(self.d, "ask")], input="from stdin", capture_output=True, text=True)
            self.assertEqual(r.stdout, "echo: from stdin\n")
            r = self.tool("stop")
            self.assertEqual((r.returncode, r.stdout), (0, "stopped\n"))
        self.assertFalse(os.path.exists(os.path.join(self.d, "sock")))
        roles = [(h["turn"], h["msg"]["role"]) for h in self.history()]
        self.assertEqual(roles, [(1, "user"), (1, "assistant"), (2, "user"), (2, "assistant"),
                                 (3, "user"), (3, "assistant")])

    def test_tools_from_other_cwd_and_absolute_path(self):
        with InProc(self.d, agentd.FakeBrain()):
            r = subprocess.run([os.path.join(self.d, "ask"), "x"], cwd="/", capture_output=True, text=True)
            self.assertEqual(r.stdout, "echo: x\n")
            rel = os.path.relpath(os.path.join(self.d, "state"), self.tmp)
            r = subprocess.run(["./" + rel], cwd=self.tmp, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0)
            link = os.path.join(self.tmp, "bob-ask")
            os.symlink(os.path.join(self.d, "ask"), link)
            r = subprocess.run([link, "via link"], cwd="/", capture_output=True, text=True)
            self.assertEqual(r.stdout, "echo: via link\n")
        r = self.tool("state")
        self.assertEqual(r.returncode, 3)
        self.assertIn("not running", r.stderr)
        self.assertEqual(self.tool("say").returncode, 2)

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
                s.connect(os.path.join(self.d, "sock"))
                s.sendall((json.dumps({"op": "ask", "text": "q%d" % i}) + "\n").encode())
                socks.append(s)
                time.sleep(0.05)           # arrival order = send order
            st = request(self.d, {"op": "state"})[-1]
            self.assertEqual((st["stage"], st["queue"], st["waiting"]), ("thinking", 2, 3))
            finals = []
            for s in socks:
                lines = [json.loads(x) for x in s.makefile("rb")]
                finals.append(lines[-1])
                s.close()
            self.assertEqual([f["answer"] for f in finals], ["echo: q0", "echo: q1", "echo: q2"])
            self.assertEqual([f["id"] for f in finals], [1, 2, 3])
            # turns are serialized: the third call sees both earlier turns
            self.assertEqual([m["content"] for m in brain.calls[2] if m["role"] == "user"], ["q0", "q1", "q2"])

    def test_state_answers_during_slow_model_call(self):
        with InProc(self.d, agentd.FakeBrain(delay=1.5)):
            request(self.d, {"op": "say", "text": "slow"})
            time.sleep(0.1)
            t0 = time.monotonic()
            st = request(self.d, {"op": "state"})[-1]
            self.assertLess(time.monotonic() - t0, 0.2)
            self.assertEqual((st["stage"], st["current"]), ("thinking", 1))

    def test_malformed_requests(self):
        with InProc(self.d, agentd.FakeBrain()):
            for raw in [b"garbage\n", b"[1,2]\n", b'{"op": "dance"}\n', b'{"op": "say"}\n',
                        b'{"op": "ask", "text": "  "}\n', b"\n", b'{"op": "say", "text": 5}\n',
                        b"\xff\xfe\n"]:
                out = request(self.d, None, raw=raw)
                self.assertEqual(len(out), 1, raw)
                self.assertEqual((out[0]["ok"], out[0]["error"]), (False, "BadRequest"), raw)
            out = request(self.d, None, raw=b"x" * (agentd.MAX_LINE + 10))
            self.assertEqual(out[0]["error"], "BadRequest")
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)     # connect and hang up without a line
            s.connect(os.path.join(self.d, "sock"))
            s.close()
            self.assertEqual(request(self.d, {"op": "ask", "text": "still ok"})[-1]["answer"], "echo: still ok")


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
        with open(os.path.join(ws, "a.txt")) as f:
            self.assertEqual(f.read(), "one three\n")
        tools = [h["msg"] for h in self.history() if h["msg"]["role"] == "tool"]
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
        tools = [h["msg"]["content"] for h in self.history() if h["msg"]["role"] == "tool"]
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
            self.assertEqual(json.loads(self.tool("state").stdout)["turns"], 0)
            r = self.tool("ask", "again")                 # the failed turn is not in later context
            self.assertEqual(r.returncode, 0)
            self.assertEqual([m["role"] for m in brain.calls[-1]], ["system", "user"])
        self.assertEqual(self.history()[-3]["event"], "aborted")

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
    def test_restart_reloads_history(self):
        with InProc(self.d, agentd.FakeBrain()):
            request(self.d, {"op": "ask", "text": "first"})
            request(self.d, {"op": "ask", "text": "second"})
        # an interrupted turn (user + tool call, no answer) left behind by a crash
        os.chmod(os.path.join(self.d, "history.jsonl"), 0o644)
        with open(os.path.join(self.d, "history.jsonl"), "a") as f:
            f.write(json.dumps({"turn": 3, "msg": {"role": "user", "content": "lost"}}) + "\nnot json\n")
        brain = agentd.FakeBrain()
        with InProc(self.d, brain):
            st = request(self.d, {"op": "state"})[-1]
            self.assertEqual(st["turns"], 2)
            out = request(self.d, {"op": "ask", "text": "third"})[-1]
            self.assertEqual(out["id"], 4)
            self.assertEqual([m["content"] for m in brain.calls[0][1:]],
                             ["first", "echo: first", "second", "echo: second", "third"])

    def test_stale_socket(self):
        os.makedirs(self.d)
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.bind(os.path.join(self.d, "sock"))
        s.close()                                         # socket file left, nobody listening
        with InProc(self.d, agentd.FakeBrain()):
            self.assertEqual(self.tool("ask", "hi").stdout, "echo: hi\n")

    def test_not_a_socket_is_left_alone(self):
        os.makedirs(self.d)
        with open(os.path.join(self.d, "sock"), "w") as f:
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
        self.assertEqual(self.tool("stop").returncode, 0)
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
        ask = subprocess.Popen([os.path.join(self.d, "ask"), "SLOW"], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
        self.procs.append(ask)
        time.sleep(0.5)
        t0 = time.monotonic()
        st = request(self.d, {"op": "state"})[-1]          # the model call is a child process; state still answers
        self.assertLess(time.monotonic() - t0, 0.2)
        self.assertEqual((st["stage"], st["spawned"]), ("thinking", 2))
        p.kill()
        p.wait()
        out, err = ask.communicate(timeout=10)
        self.assertEqual(ask.returncode, 4)
        self.assertIn("connection closed before the agent answered", err)
        p = self.start_proc()                                # stale sock after SIGKILL: restart works
        self.assertEqual(wait_up(self.d)["turns"], 1)
        self.tool("stop")
        p.wait(10)

    def test_stop_aborts_turn_and_drops_queue(self):
        p = self.start_proc()
        wait_up(self.d)
        ask = subprocess.Popen([os.path.join(self.d, "ask"), "SLOW"], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
        self.procs.append(ask)
        time.sleep(0.4)
        self.assertEqual(self.tool("say", "queued one").stdout, "2\n")
        t0 = time.monotonic()
        out = request(self.d, {"op": "stop"})
        self.assertLess(time.monotonic() - t0, 6)
        self.assertEqual(out[-1], {"ok": True, "status": "stopped", "dropped": [2]})
        _, err = ask.communicate(timeout=10)
        self.assertEqual(ask.returncode, 1)
        self.assertIn("stopped", err)
        self.assertEqual(p.wait(10), 0)
        self.assertFalse(os.path.exists(os.path.join(self.d, "sock")))
        self.assertEqual(self.history()[-1]["event"], "aborted")
        self.assertEqual(leftovers(self.tmp), [])        # the aos-llm child was terminated, too

    def test_sigterm(self):
        p = self.start_proc()
        wait_up(self.d)
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(10), 0)
        self.assertFalse(os.path.exists(os.path.join(self.d, "sock")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
