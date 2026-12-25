# agentobj.py: an unmodified agent as an object of the host, for measuring only: proc(root, S) runs lib/agent/agent.py's run(S, root) in a thread.
# run() is made for one agent per process: it asks the process for its cwd and its signals and takes AOS_KERNEL out of the
# environment. The three are answered here per thread, by putting stand-ins into agent.py's names; nothing on disk changes.
# Not the same as in a process of its own: --env and --cwd of its kernel exec do not reach it, its log lines go to the host's log without its name.
import os, signal, sys, threading, time, types

import proclib

sys.path.insert(0, os.path.join(os.environ['AOS_HOME'], 'lib', 'agent'))
import agent as A  # noqa: E402

KERNEL = os.environ.get('AOS_KERNEL')
UP_WAIT = 8
_here = threading.local()
_one = threading.Lock()      # AOS_KERNEL is in the environment for one starting agent at a time


class _Os:
    def __getattr__(self, name):
        return getattr(os, name)

    def getcwd(self):
        return _here.obj.root


def _signal(sig, handler):
    if sig == signal.SIGTERM:
        _here.obj.killed = handler


A.os = _Os()
A.signal = types.SimpleNamespace(SIGTERM=signal.SIGTERM, SIGINT=signal.SIGINT, signal=_signal)


class AgentObj(proclib.Proc):
    DOMAIN = 'agent'
    SERVES = True
    STOP_WAIT = 4

    def __init__(self, root, src):
        super().__init__(root)
        self.state_text = 'running'      # X/state is run()'s to write
        self.source, self.killed, self.why = src, None, None
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        _here.obj = self
        try:
            A.run(self.source, self.root)
        except BaseException as e:
            self.why = e
        finally:
            self.end.set()

    def up(self):
        sock = os.path.join(self.dir, '.sock')
        for p in (sock, os.path.join(self.root, '.sock')):
            if os.path.lexists(p):
                os.unlink(p)
        with _one:
            if KERNEL:
                os.environ['AOS_KERNEL'] = KERNEL
            self.thread.start()
            end = time.monotonic() + UP_WAIT
            while not os.path.lexists(sock):
                if not self.thread.is_alive() or time.monotonic() > end:
                    raise RuntimeError(f'the agent did not start: {self.why or "no answer"}')
                time.sleep(0.005)

    def stop(self, kill=False):
        while self.killed is None and self.thread.is_alive():
            time.sleep(0.01)
        if self.killed:
            self.killed(signal.SIGTERM)

    def busy(self):
        return int(self.thread.is_alive())


def proc(root, src):
    return AgentObj(root, src)
