#!/usr/bin/env python3
"""Shared by the tests moved from test_agentd.py: Base (a work area per test, the agent as its own process
against fakellm.py) and the helpers the round 4, 5 and 6 tests had in their classes (Round4, Round5, Round6)."""
import json
import os
import subprocess
import sys
import signal
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_sock import (ENV, HERE, SCRATCH, agentd, ctl, fakellm, leftovers, request, slurp,  # noqa: E402
                         users_in_file, wipe)


class Base(unittest.TestCase):
    """Most tests run the agent with --dir TMP/bob (the fixed-location mode) and TMP as its work area, so its
    agent directory is TMP/.aos/agent and the default save file TMP/.aos/agent/saved.jsonl (self.sf)."""

    def setUp(self):
        os.makedirs(SCRATCH, exist_ok=True)
        self.tmp = tempfile.mkdtemp(prefix="t-", dir=SCRATCH)
        self.d = os.path.join(self.tmp, "bob")
        self.ad = os.path.join(self.tmp, ".aos", "agent")
        self.sf = os.path.join(self.ad, "saved.jsonl")
        self.procs = []
        self._llm = None
        os.chdir(self.tmp)                            # an Agent made without cwd works here, never in the repo

    def reset(self):
        """Forget an earlier run: its --dir directory and its saves."""
        for d in (self.d, os.path.join(self.tmp, ".aos")):
            if os.path.lexists(d):
                wipe(d)

    def tearDown(self):
        os.chdir(HERE)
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


class Round4(Base):
    """The second review's findings (round 4): M1-M3 and the small ones."""

    def wrapper(self, body):
        """A script that patches agentd before running its main(), for faults that need a hook."""
        path = os.path.join(self.tmp, "wrap.py")
        with open(path, "w") as f:
            f.write("import os, signal, stat, sys, time\nsys.dont_write_bytecode = True\nsys.path.insert(0, %r)\n"
                    "import core.agent, core.install, core.main, core.place_proc\n%s\n"
                    "sys.argv[0] = 'agentd.py'\nsys.exit(core.main.main())\n" % (HERE, body))
        return [sys.executable, path, "--dir", self.d, "--brain", "echo"]


class Round5(Base):
    """Round 5: no --ws (tools work in the cwd), no limit per turn, save and load take a directory."""

    def save_users(self, d):
        return users_in_file(os.path.join(d, "saved.jsonl"))


class Round6(Base):
    """Round 6: the agent's cwd is its work area; .aos/agent there (running, proc, use, the save); the per-process
    directory under $XDG_RUNTIME_DIR/aos/proc/PID; the start-up rules; --def; a second agent in the same folder."""

    def setUp(self):
        super().setUp()
        self.work = os.path.join(self.tmp, "work")
        os.mkdir(self.work)
        self.wad = os.path.join(self.work, ".aos", "agent")
        self.use = os.path.join(self.wad, "use")
        self.wsf = os.path.join(self.wad, "saved.jsonl")

    def agent(self, *args, cwd=None, env=None, drop=(), stderr=None):
        """agentd.py without --dir, in the work area (cwd self.work by default)."""
        e = dict(ENV, **(env or {}))
        for k in drop:
            e.pop(k, None)
        err = stderr if stderr is not None else open(os.path.join(self.tmp, "agentd.err"), "a")
        try:
            p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), *args], env=e, stderr=err,
                                 stdin=subprocess.DEVNULL, cwd=cwd or self.work)
        finally:
            if stderr is None:
                err.close()
        self.procs.append(p)
        return p

    def refused(self, *args, env=None, drop=(), cwd=None):
        e = dict(ENV, **(env or {}))
        for k in drop:
            e.pop(k, None)
        r = subprocess.run([sys.executable, os.path.join(HERE, "agentd.py"), *args], env=e, capture_output=True,
                           text=True, timeout=15, stdin=subprocess.DEVNULL, cwd=cwd or self.work)
        self.assertEqual(r.returncode, 1, (args, r.stderr))
        self.assertNotIn("Traceback", r.stderr)
        return r.stderr

    def stop(self, p, use=None):
        self.assertEqual(ctl(use or self.use, "stop")[-1]["status"], "stopped")
        self.assertEqual(p.wait(10), 0)

    def ask(self, text, use=None):
        return request(use or self.use, {"op": "ask", "text": text})[-1]

    def sent(self):
        """(system prompt, model) of the last request the fake endpoint got."""
        body = self.llm.requests[-1]["body"]
        return body["messages"][0]["content"], body["model"]

    def head(self, path=None):
        with open(path or self.wsf) as f:
            return json.loads(f.readline())
