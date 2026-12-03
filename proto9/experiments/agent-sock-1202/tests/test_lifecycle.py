#!/usr/bin/env python3
"""Starting and stopping: stale socket, a second instance, SIGKILL, stop, signals, stderr.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import os
import signal
import socket
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base  # noqa: E402
from helper_sock import (agentd, request, ctl, state, leftovers, mark, slurp, alive, wait_for, wait_up,  # noqa: E402
                         InProc)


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
        p2 = self.start_proc(stderr=subprocess.PIPE)                  # same work area: its marker is locked
        _, err = p2.communicate(timeout=10)
        self.assertEqual(p2.returncode, 1)
        self.assertIn("an agent is already working in %s: bob (pid %d, since " % (self.tmp, st["aos_pid"]), err.decode())
        other = os.path.join(self.tmp, "other")
        os.mkdir(other)
        p2 = self.start_proc(stderr=subprocess.PIPE, cwd=other)       # same --dir from elsewhere: its lock
        _, err = p2.communicate(timeout=10)
        self.assertEqual(p2.returncode, 1)
        self.assertIn("owned by a running agent (pid %d)" % st["aos_pid"], err.decode())
        self.assertEqual(os.listdir(os.path.join(other, ".aos", "agent")), [])     # nothing left there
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
