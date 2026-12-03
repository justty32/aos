#!/usr/bin/env python3
"""Starting in odd conditions: a foreign directory, odd bytes, chmod failing, signals while starting.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import asyncio
import json
import os
import signal
import stat
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Round4  # noqa: E402
from helper_sock import agentd, HERE, ENV, ctl, state, wipe, wait_for, wait_up, snapshot, InProc  # noqa: E402
from core import call as _call  # noqa: E402


class TestRound4(Round4):
    """The second review's findings (round 4): M1-M3 and the small ones."""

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

    def test_odd_bytes_in_dir_and_name(self):
        d = os.path.join(self.tmp.encode(), b"b\xffo")
        p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", d, "--name", b"n\xfe",
                              "--brain", "echo"], env=ENV, stderr=subprocess.PIPE, cwd=self.tmp)
        self.procs.append(p)
        dd = d.decode("utf-8", "surrogateescape")
        wait_up(dd, proc=p)
        with open(os.path.join(d, b".aos/decl/aos/name"), "rb") as f:
            self.assertEqual(f.read(), "n�\n".encode())
        self.assertIn("�", state(dd)["aos_name"])
        ctl(dd, "stop")
        _, err = p.communicate(timeout=10)
        self.assertEqual(p.returncode, 0)
        self.assertNotIn(b"Traceback", err)

    def test_final_chmod_fails_or_is_ignored(self):
        fail = self.wrapper(
            "real = os.fchmod\n"
            "def fake(fd, mode):\n"
            "    if mode == core.place_proc.DIR_MODE and stat.S_ISDIR(os.fstat(fd).st_mode) and not os.environ.get('DONE'):\n"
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
            "    if mode == core.place_proc.DIR_MODE and stat.S_ISDIR(os.fstat(fd).st_mode):\n"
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
        slow = self.wrapper("orig = core.install.install_tools\n"
                            "def slow(self):\n"
                            "    open(os.path.join(os.path.dirname(self.dir), 'in-setup'), 'w').close()\n"
                            "    time.sleep(3)\n"
                            "    return orig(self)\n"
                            "core.install.install_tools = slow\n")
        p = subprocess.Popen(slow, env=ENV, stderr=subprocess.PIPE, text=True)
        self.procs.append(p)
        wait_for(lambda: os.path.exists(os.path.join(self.tmp, "in-setup")), 10, "setup")
        p.send_signal(signal.SIGTERM)
        _, err = p.communicate(timeout=10)
        self.assertEqual(p.returncode, 1)
        self.assertIn("stopped by SIGTERM while starting; nothing left running", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(sorted(os.listdir(self.d)), [".aos"])           # no sock, no pipes
        self.assertEqual(os.listdir(self.ad), [])                       # no marker, no links
        self.assertEqual(stat.S_IMODE(os.stat(self.d).st_mode), 0o500)
        late = self.wrapper("orig = core.agent.Agent.serve\n"            # between setup and serving
                            "async def slow(self):\n"
                            "    open(os.path.join(os.path.dirname(self.dir), 'set-up'), 'w').close()\n"
                            "    time.sleep(2)\n"
                            "    return await orig(self)\n"
                            "core.agent.Agent.serve = slow\n")
        p = subprocess.Popen(late, env=ENV, stderr=subprocess.PIPE, text=True)
        self.procs.append(p)
        wait_for(lambda: os.path.exists(os.path.join(self.tmp, "set-up")), 10, "set up")
        p.send_signal(signal.SIGINT)
        _, err = p.communicate(timeout=10)
        self.assertEqual(p.returncode, 0)
        self.assertIn("shutting down (SIGINT)", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual([n for n in ("sock", "say.in", "ctl.in") if os.path.lexists(self.p(n))], [])
        self.assertEqual(os.listdir(self.ad), [])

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
            await agent.server.request(_call.Call("ctl", ["stop"], writer=w, legacy=True))
            await serving
            return w.data
        self.assertEqual(json.loads(asyncio.run(go()))["status"], "stopped")


if __name__ == "__main__":
    unittest.main(verbosity=2)
