#!/usr/bin/env python3
"""Review 3 fixes in shellguard.py: M1 (a process born while the guard scans /proc is not missed: the guard is done
only when it has no child left), L5 (the signals are blocked and taken with sigtimedwait, so one that comes just
before a wait is never left pending). Driven the way parts/shell.py starts the guard."""
import os
import platform
import signal
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from parts.shell import GUARD, die_with_parent  # noqa: E402

RT_SIGTIMEDWAIT = "128"                               # x86-64 syscall number (the old guard sat in wait4, 61)


def start(cmd):
    r, w = os.pipe()
    p = subprocess.Popen([sys.executable, "-I", "-S", GUARD, cmd], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True, pass_fds=(3,),
                         preexec_fn=die_with_parent(signal.SIGTERM, fd3=w))
    os.close(w)
    return p, r


def read_until(fd, word, secs=5):
    out, end = b"", time.monotonic() + secs
    while word not in out and time.monotonic() < end:
        chunk = os.read(fd, 4096)
        if not chunk:
            break
        out += chunk
    return out


def alive(tag):
    found = []
    for name in os.listdir("/proc"):
        if name.isdigit():
            try:
                with open("/proc/%s/cmdline" % name, "rb") as f:
                    if f.read() == b"sleep\0%s\0" % tag.encode():
                        found.append(int(name))
            except OSError:
                pass
    return found


class TestGuard(unittest.TestCase):
    def test_late_fork_is_not_missed(self):
        """The command ends by starting something that forks once more a few ms later and exits; the agent
        signals the guard right after "exit" (output redirected: no grace wait). Nothing may outlive the guard."""
        tag = "9%05d" % (os.getpid() % 100000)
        escaped, runs = 0, 0
        try:
            for rep in range(12):
                for d in (0.001, 0.002, 0.003, 0.004, 0.006, 0.008):
                    p, r = start("(sleep %g; sleep %s &) >/dev/null 2>&1 &" % (d, tag))
                    status = read_until(r, b"exit ")
                    os.kill(p.pid, signal.SIGTERM)
                    status += read_until(r, b"done ")
                    os.close(r)
                    p.wait(5)
                    self.assertIn(b"done ", status)
                    time.sleep(0.03)
                    runs += 1
                    left = alive(tag)
                    if left:
                        escaped += 1
                        for pid in left:
                            os.kill(pid, signal.SIGKILL)
        finally:
            for pid in alive(tag):
                os.kill(pid, signal.SIGKILL)
        self.assertEqual((escaped, runs), (0, 72))

    @unittest.skipUnless(platform.machine() == "x86_64", "syscall numbers of x86-64")
    def test_waits_in_sigtimedwait(self):
        """The guard waits for its signals in rt_sigtimedwait (they are blocked; while it waits the kernel shows
        them as not blocked), not in a blocking wait4, where a signal that came just before is left pending (L5)."""
        p, r = start("sleep 30")
        try:
            seen, end = set(), time.monotonic() + 5
            while time.monotonic() < end and RT_SIGTIMEDWAIT not in seen:
                with open("/proc/%d/syscall" % p.pid) as f:
                    seen.add(f.read().split()[0])
                time.sleep(0.01)
            self.assertIn(RT_SIGTIMEDWAIT, seen)
            os.kill(p.pid, signal.SIGTERM)
            self.assertRegex(read_until(r, b"done "), rb"done [12] 0 1")
            self.assertEqual(p.wait(5), 0)
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
            os.close(r)

    def test_exit_code_and_background_still_reported(self):
        p, r = start("sleep 0.05; (sleep 30 &); exit 3")
        status = read_until(r, b"exit ")
        os.kill(p.pid, signal.SIGTERM)
        status += read_until(r, b"done ")
        os.close(r)
        p.wait(5)
        self.assertIn(b"exit 3\n", status)
        self.assertIn(b"done 1 0 1\n", status)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
