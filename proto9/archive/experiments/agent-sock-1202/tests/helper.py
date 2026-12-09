"""Shared by tests/test_*.py: an agent in this process (fake brain) on its own thread, requests to it, waiting.

    with helper.Running(parts=[my_part]) as r:      # extra parts are attached after parts/*.py
        r.tool("say", "hi")                         # runs use/say (client.py) as its own process
        r.call("ctl", "state")                      # a generic request on sock -> the reply lines
        r.wait(lambda: r.state()["turns"] == 1)
        r.on_loop(lambda: r.agent.loop.pause())     # code that must run in the agent's thread
"""
import asyncio
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.dont_write_bytecode = True                        # no __pycache__ in the repo
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import core.text  # noqa: E402
from core.agent import Agent  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402

core.text.quiet = True
SCRATCH = os.environ.get("AGENTD_TEST_TMP") or os.path.join(tempfile.gettempdir(), "agentd-tests-%d" % os.getuid())
for k in ("OPENAI_BASE_URL", "OPENAI_API_KEY", "AOS_AGENT_MODEL"):
    os.environ.pop(k, None)
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def wipe(d):
    """rm -rf for a tree with read-only directories."""
    for root, dirs, files in os.walk(d):
        os.chmod(root, 0o700)
        for n in dirs:
            if not os.path.islink(os.path.join(root, n)):
                os.chmod(os.path.join(root, n), 0o700)
    shutil.rmtree(d)


def wait_for(pred, secs=5, what="condition"):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        v = pred()
        if v:
            return v
        time.sleep(0.02)
    raise AssertionError("timed out waiting for %s" % what)


def request(sock, obj, raw=None, timeout=10, answer=None):
    """One request on sock -> the reply objects. answer(obj) -> a line to send back (dict) or None."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        s.connect(sock)
        s.sendall(raw if raw is not None else (json.dumps(obj) + "\n").encode())
        out = []
        with s.makefile("rb") as f:
            for line in f:
                out.append(json.loads(line))
                back = answer(out[-1]) if answer else None
                if back is not None:
                    s.sendall((json.dumps(back) + "\n").encode())
        return out


class Running:
    """An Agent (default per-process directory under a test XDG_RUNTIME_DIR) serving on a thread; its work area
    is a fresh temporary directory (self.tmp). kw go to Agent (e.g. autosave=5, name="bob")."""

    def __init__(self, brain=None, parts=(), parts_dir=None, **kw):
        os.makedirs(SCRATCH, exist_ok=True)
        self.tmp = tempfile.mkdtemp(prefix="t7-", dir=SCRATCH)
        self.xdg = os.path.join(self.tmp, "xdg")
        os.mkdir(self.xdg, 0o700)
        os.environ["XDG_RUNTIME_DIR"] = self.xdg
        self.brain = brain if brain is not None else FakeBrain()
        self.kw, self.parts, self.parts_dir = kw, parts, parts_dir
        self.agent = None

    def make(self):
        return Agent(None, self.brain, cwd=self.tmp, extra_parts=self.parts, parts_dir=self.parts_dir, **self.kw)

    def make_only(self):
        """Build the Agent without setting it up (its parts are attached), then remove the work area."""
        try:
            return self.make()
        finally:
            wipe(self.tmp)

    def __enter__(self):
        try:
            self.agent = self.make()
            self.agent.setup()
        except BaseException:
            wipe(self.tmp)
            raise
        self.thread = threading.Thread(target=lambda: asyncio.run(self.agent.serve()), daemon=True)
        self.thread.start()
        wait_for(lambda: self.agent.life.loop is not None and self.agent.life.worker is not None, 5, "serving")
        self.sock = os.path.join(self.agent.dir, "sock")
        wait_for(lambda: self._up(), 5, "the socket")
        return self

    def _up(self):
        try:
            return self.state()
        except (OSError, ValueError, IndexError):
            return None

    def __exit__(self, *exc):
        if self.thread.is_alive():
            try:
                self.request({"op": "ctl", "cmd": "stop"})
            except OSError:
                pass
            self.thread.join(15)
        alive = self.thread.is_alive()
        wipe(self.tmp)
        assert not alive, "the agent did not stop"

    # ---- talking to it
    def request(self, obj, **kw):
        return request(self.sock, obj, **kw)

    def call(self, op, *args, stdin=None, cwd=None, answer=None, **extra):
        """A generic request {"op", "args", "stdin", "cwd"} -> the reply lines."""
        return self.request(dict({"op": op, "args": list(args), "stdin": stdin, "cwd": cwd or self.tmp}, **extra),
                            answer=answer)

    def state(self):
        return self.request({"op": "ctl", "cmd": "state"})[-1]

    def tool(self, name, *args, input=None, cwd=None, timeout=20):
        """use/NAME (client.py) as its own process -> CompletedProcess (text)."""
        return subprocess.run([os.path.join(self.agent.dir, name), *args], input=input, capture_output=True,
                              text=True, cwd=cwd or self.tmp, timeout=timeout, env=ENV,
                              stdin=None if input is not None else subprocess.DEVNULL)

    def wait(self, pred, secs=5, what="condition"):
        return wait_for(pred, secs, what)

    def on_loop(self, fn):
        """fn() (or an awaitable it returns) run in the agent's thread -> its value."""
        async def go():
            v = fn()
            return await v if asyncio.iscoroutine(v) or isinstance(v, asyncio.Future) else v
        return asyncio.run_coroutine_threadsafe(go(), self.agent.life.loop).result(20)


def part(name, attach):
    """A module-like object for extra_parts: name and attach(agent)."""
    import types
    m = types.ModuleType(name)
    m.attach = attach
    return m


def cleanup_scratch():
    try:
        os.rmdir(SCRATCH)
    except OSError:
        pass
