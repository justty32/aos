#!/usr/bin/env python3
"""tools (parts/tools.py, parts/_tools_run.py): what happens when the model calls an added tool. The program runs
in the agent's cwd without shell parsing, gets the arguments as JSON on stdin, its stdout is the result; errors,
the output cap, timeouts, cancel and stop (with everything it started killed); the events."""
import json
import os
import sys
import threading
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from test_tools import script, tool_msg  # noqa: E402

ECHO = ("import sys, json, os\na = json.loads(sys.stdin.readline())\n"
        "print(json.dumps({'args': a, 'argv': sys.argv[1:], 'cwd': os.getcwd()}))\n")
FAIL = "import sys\nprint('partial')\nsys.stderr.write('boom\\n')\nsys.exit(3)\n"
BIG = "print('x' * 200)\n"
QUIET = "pass\n"
# writes its pid and a background child's pid, then sleeps
SLEEPY = ("import os, sys, time, subprocess\n"
          "kid = subprocess.Popen(['sleep', '60'], start_new_session=True)\n"
          "open('pids.tmp', 'w').write('%d %d' % (os.getpid(), kid.pid))\nos.rename('pids.tmp', 'pids')\n"
          "time.sleep(60)\n")


def alive(pid):
    try:
        with open("/proc/%d/stat" % pid) as f:
            return f.read().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
    except OSError:
        return False


def last_tool_result(brain):
    return [m for m in brain.calls[-1] if m.get("role") == "tool"][-1]["content"]


def ask_with(r, brain, name, args):
    brain.script[:0] = [tool_msg(name, args), {"content": "ok"}]
    res = r.call("ask", "go")
    assert res[-1]["exit"] == 0, res
    return last_tool_result(brain)


def pids(r):
    path = os.path.join(r.tmp, "pids")
    r.wait(lambda: os.path.exists(path), 10, "the program's pids")
    with open(path) as f:
        return [int(x) for x in f.read().split()]


class TestToolsRun(unittest.TestCase):
    def test_main_path_and_events(self):
        seen = []

        def rec(agent):
            agent.bus.on("tool_before", lambda d: seen.append(("before", d["name"], d["args"])))
            agent.bus.on("tool_after", lambda d: seen.append(("after", d["name"], d["result"][:8])))

            def block(d):
                if d["args"].get("city") == "Nowhere":
                    return {"block": "blocked by the test"}
            agent.bus.on("tool_before", block)
        brain = FakeBrain()
        with helper.Running(brain, parts=[helper.part("rec", rec)]) as r:
            script(r.tmp, "echo.py", ECHO)
            weird = "$(touch pwned) `id` ' \" \nAOS_TOOL_ARGS_END\n; rm -rf x"
            res = r.tool("tools", "add", "-n", "echo", "./echo.py", "fixed arg", "'q'", "$HOME")
            self.assertEqual(res.returncode, 0, res.stderr)
            got = json.loads(ask_with(r, brain, "echo", {"city": "Taipei", "w": weird}))
            self.assertEqual(got, {"args": {"city": "Taipei", "w": weird}, "argv": ["fixed arg", "'q'", "$HOME"],
                                   "cwd": os.path.realpath(r.tmp)})
            self.assertFalse(os.path.exists(os.path.join(r.tmp, "pwned")))
            self.assertEqual(seen, [("before", "echo", {"city": "Taipei", "w": weird}), ("after", "echo", '{"args":')])
            self.assertEqual(ask_with(r, brain, "echo", {"city": "Nowhere"}), "blocked by the test")
            lst = json.loads(r.tool("tools", "ls", "--json").stdout)["tools"][-1]
            self.assertEqual((lst["calls"], lst["failed"]), (1, 0))
            self.assertIn("calls: 1, failed: 0", r.tool("tools", "-l").stdout)

    def test_errors_and_cap(self):
        brain = FakeBrain()
        with helper.Running(brain, output_cap=50) as r:
            for n, body in (("fail", FAIL), ("big", BIG), ("quiet", QUIET), ("gone", QUIET)):
                script(r.tmp, n + ".py", body)
                self.assertEqual(r.tool("tools", "add", "./%s.py" % n).returncode, 0)
            self.assertEqual(ask_with(r, brain, "fail", {}), "error: fail exited with code 3\nstderr:\nboom")
            res = ask_with(r, brain, "big", {})
            self.assertEqual(res, "x" * 50 + "\n[output cut at 50 bytes per stream]")
            self.assertEqual(ask_with(r, brain, "quiet", {}), "(no output)")
            os.unlink(os.path.join(r.tmp, "gone.py"))
            res = ask_with(r, brain, "gone", {})
            self.assertTrue(res.startswith("error: gone: its program could not be started"), res)
            self.assertIn("calls: 1, failed: 1", r.tool("tools", "-l").stdout)
            self.assertTrue(ask_with(r, brain, "big", {"a": "y" * 130000}).startswith("error: the arguments for big"))

    def test_timeout_kills_everything(self):
        brain = FakeBrain()
        with helper.Running(brain) as r:
            script(r.tmp, "sleepy.py", SLEEPY)
            r.tool("tools", "add", "--timeout-s", "1", "./sleepy.py")
            t = time.monotonic()
            res = ask_with(r, brain, "sleepy", {})
            self.assertLess(time.monotonic() - t, 8)
            self.assertTrue(res.startswith("error: sleepy did not finish: killed after 1 s"), res)
            for pid in pids(r):
                self.assertFalse(alive(pid), pid)

    def run_and_end(self, end):
        brain = FakeBrain([tool_msg("sleepy", {}), {"content": "never"}])
        with helper.Running(brain) as r:
            script(r.tmp, "sleepy.py", SLEEPY)
            r.tool("tools", "add", "./sleepy.py")
            out = []
            th = threading.Thread(target=lambda: out.append(r.call("ask", "go")))
            th.start()
            started = pids(r)
            self.assertTrue(all(alive(p) for p in started))
            t = time.monotonic()
            end(r)
            th.join(15)
            self.assertLess(time.monotonic() - t, 8)
            r.wait(lambda: not any(alive(p) for p in started), 5, "the program and its child to die")
            return out[0][-1]

    def test_cancel(self):
        last = self.run_and_end(lambda r: r.call("ctl", "cancel"))
        self.assertEqual(last["status"], "cancelled")

    def test_stop(self):
        last = self.run_and_end(lambda r: r.call("ctl", "stop"))
        self.assertEqual(last["status"], "stopped")


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
