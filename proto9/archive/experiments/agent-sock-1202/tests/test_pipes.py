#!/usr/bin/env python3
"""say.in and ctl.in: delivery, over-long lines, refusals, idle CPU, a pipe left over.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import os
import stat
import subprocess
import sys
import threading
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base  # noqa: E402
from helper_sock import (agentd, old_tools, state, dump, users, mark, slurp, wait_for, wait_up, cpu_ns, threads,  # noqa: E402
                         InProc, put)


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
            wait_for(lambda: os.path.exists(self.sf), what="save via ctl.in")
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
        self.assertEqual(old_tools(os.listdir(self.d)), [".aos", "ask", "ctl", "ctl.in", "history.out", "say",
                                                      "state.json.out", "state.out"])     # nothing half-made left behind
        self.assertEqual(os.listdir(self.ad), [])                       # nor a marker


if __name__ == "__main__":
    unittest.main(verbosity=2)
