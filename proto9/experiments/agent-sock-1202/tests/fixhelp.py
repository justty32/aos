"""Shared by tests/test_fix_*.py (fixes for the third review): agentd.py as its own process in a fresh folder.

    with fixhelp.Proc() as p:                        # p.tmp: the folder; p.ws: the work area; p.xdg: XDG_RUNTIME_DIR
        p.start("--brain", "echo")                   # -> Popen; stderr goes to p.err (read with p.stderr())
        p.up()                                       # waits for .aos/agent/use/sock -> ctl state
        p.ctl("stop")
"""
import os
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402

AGENTD = os.path.join(helper.HERE, "agentd.py")


class Proc:
    def __init__(self):
        os.makedirs(helper.SCRATCH, exist_ok=True)
        self.tmp = tempfile.mkdtemp(prefix="f-", dir=helper.SCRATCH)
        self.ws = os.path.join(self.tmp, "ws")
        self.xdg = os.path.join(self.tmp, "x")
        os.mkdir(self.ws)
        os.mkdir(self.xdg, 0o700)
        self.err = os.path.join(self.tmp, "agentd.err")
        self.procs = []

    def env(self, **extra):
        e = {k: v for k, v in helper.ENV.items() if k not in ("OPENAI_BASE_URL", "OPENAI_API_KEY", "AOS_AGENT_MODEL")}
        e.update(XDG_RUNTIME_DIR=self.xdg, TMPDIR=self.tmp)
        e.update(extra)
        return e

    def start(self, *args, cwd=None, **extra):
        with open(self.err, "ab") as err:
            p = subprocess.Popen([sys.executable, AGENTD, *args], cwd=cwd or self.ws, env=self.env(**extra),
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err)
        self.procs.append(p)
        return p

    def run(self, *args, cwd=None, **extra):
        """agentd.py that is expected to exit by itself (e.g. refused) -> CompletedProcess (text)."""
        return subprocess.run([sys.executable, AGENTD, *args], cwd=cwd or self.ws, env=self.env(**extra),
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)

    def sock(self, agent_dir=".aos/agent", ws=None):
        return os.path.join(ws or self.ws, agent_dir, "use", "sock")

    def request(self, obj, **kw):
        sock = kw.pop("sock", None) or self.sock()
        return helper.request(sock, obj, **kw)

    def ctl(self, cmd, **kw):
        return self.request({"op": "ctl", "cmd": cmd}, **kw)[-1]

    def ask(self, text, **kw):
        return self.request({"op": "ask", "text": text}, **kw)[-1]

    def up(self, proc=None, secs=10, **kw):
        proc = proc or self.procs[-1]
        end = time.monotonic() + secs
        while time.monotonic() < end:
            if proc.poll() is not None:
                raise AssertionError("agentd exited with %s: %s" % (proc.returncode, self.stderr()))
            try:
                return self.ctl("state", **kw)
            except (OSError, ValueError, IndexError):
                time.sleep(0.02)
        raise AssertionError("agentd did not come up")

    def stop(self, proc=None, **kw):
        proc = proc or self.procs[-1]
        self.ctl("stop", **kw)
        proc.wait(10)

    def stderr(self):
        try:
            with open(self.err, errors="replace") as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
                p.wait()
        helper.wipe(self.tmp)
