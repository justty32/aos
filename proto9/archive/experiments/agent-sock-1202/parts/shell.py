"""The model's tool shell: run a command with /bin/sh -c in the work area under shellguard.py (a child subreaper in
its own session), so every process the command starts is killed when the call ends."""
import asyncio
import ctypes
import json
import math
import os
import signal
import subprocess
import sys

from core.text import log, short

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
GUARD = os.path.join(HERE, "shellguard.py")      # runs each shell tool command; see that file
SHELL_GRACE_S = 0.3                       # after the command's shell exits, wait this long for remaining output
GUARD_WAIT_S = 3.0                        # how long the agent waits for the shell guard's clean-up report
PR_SET_PDEATHSIG = 1
DEFINITION = {"type": "function", "function": {
    "name": "shell", "description": "Run a shell command (/bin/sh -c) in the agent's working directory. Returns exit code, "
                                    "stdout, stderr. Every process the command starts is killed when the "
                                    "command's shell exits (also ones in the background, in a new session or "
                                    "process group): nothing keeps running after the call. timeout_s: seconds.",
    "parameters": {"type": "object", "properties": {
        "command": {"type": "string"}, "timeout_s": {"type": "number"}}, "required": ["command"]}}}

_libc = ctypes.CDLL(None, use_errno=True)


class Shell:
    def __init__(self, agent):
        self.agent = agent
        self.timeout = agent.opts["shell_timeout"]
        self.cap = agent.opts["output_cap"]
        self.spawned = 0             # shell guards started so far

    async def run(self, agent, args):
        return await shell(self, args)


def attach(agent):
    st = Shell(agent)
    agent.reg.model_tool(DEFINITION, st.run, before="read")
    agent.reg.state("spawned", lambda: st.spawned + getattr(agent.brain, "spawned", 0))
    return st


def die_with_parent(sig, fd3=None):
    """preexec_fn: the child gets `sig` when the agent dies, even by SIGKILL (Linux PR_SET_PDEATHSIG).
    fd3: also make this fd the child's fd 3 (pass_fds=(3,) keeps it open through exec)."""
    parent = os.getpid()

    def hook():
        _libc.prctl(PR_SET_PDEATHSIG, int(sig), 0, 0, 0)
        if os.getppid() != parent:           # the agent died between fork and prctl
            os._exit(1)
        if fd3 is not None:
            os.dup2(fd3, 3)
    return hook


def shell_timeout(st, t):
    """timeout_s from the model: a number or a numeric string; NaN, <= 0 or absent -> the default; at most
    --shell-timeout. Anything else raises TypeError (the model gets an error result)."""
    if t is None:
        return st.timeout
    if isinstance(t, str):
        try:
            t = float(t.strip())
        except ValueError:
            raise TypeError("timeout_s must be a number of seconds, got %r" % short(t, 40))
    elif isinstance(t, bool) or not isinstance(t, (int, float)):
        raise TypeError("timeout_s must be a number of seconds, got %s" % type(t).__name__)
    if not (math.isfinite(t) and t > 0):
        return st.timeout
    return min(float(t), st.timeout)


async def shell(st, args):
    """Run the command under shellguard.py (a child subreaper in its own session). The guard reports the
    command's exit code on a status pipe; when the command's shell has exited (plus SHELL_GRACE_S for output
    still held by what it left behind), on timeout, on cancel or stop, the agent sends the guard SIGTERM and
    the guard kills every descendant and reports how many it killed and how many it could not."""
    cmd = args["command"]
    if not isinstance(cmd, str) or not cmd.strip():
        raise TypeError("command must be a non-empty string")
    if "\0" in cmd:
        raise TypeError("command contains a NUL character")
    timeout = shell_timeout(st, args.get("timeout_s"))
    loop = asyncio.get_running_loop()
    status_r, status_w = os.pipe()               # the guard's fd 3: "exit CODE", then "done KILLED ALIVE G"
    try:
        p = subprocess.Popen([sys.executable, "-I", "-S", GUARD, cmd], cwd=st.agent.cwd,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             start_new_session=True, close_fds=True, pass_fds=(3,),
                             env=dict(os.environ, AOS_SELF=st.agent.dir or ""),   # the agent's self (12-03, 5.4)
                             preexec_fn=die_with_parent(signal.SIGTERM, fd3=status_w))
    except BaseException:
        os.close(status_r)
        raise
    finally:
        os.close(status_w)
    st.spawned += 1
    fds = [p.stdout.fileno(), p.stderr.fileno()]
    bufs, cut, open_fds = [bytearray(), bytearray()], [False, False], set(fds)
    exited, eof, closed = loop.create_future(), loop.create_future(), loop.create_future()
    status = bytearray()

    def take(i):
        fd = fds[i]
        while True:
            try:
                chunk = os.read(fd, 65536)
            except (BlockingIOError, InterruptedError):
                return
            except OSError:
                chunk = b""
            if not chunk:
                loop.remove_reader(fd)
                open_fds.discard(fd)
                if not open_fds and not eof.done():
                    eof.set_result(None)
                return
            room = st.cap - len(bufs[i])
            bufs[i] += chunk[:max(room, 0)]
            cut[i] = cut[i] or len(chunk) > room
            if len(chunk) < 65536:
                return

    def on_status():
        try:
            chunk = os.read(status_r, 256)
        except (BlockingIOError, InterruptedError):
            return
        except OSError:
            chunk = b""
        status.extend(chunk[:4096 - len(status)])
        if (not chunk or b"exit " in status) and not exited.done():
            exited.set_result(None)
        if not chunk:                             # the guard is gone
            loop.remove_reader(status_r)
            if not closed.done():
                closed.set_result(None)

    for i, fd in enumerate(fds):
        os.set_blocking(fd, False)
        loop.add_reader(fd, take, i)
    os.set_blocking(status_r, False)
    loop.add_reader(status_r, on_status)
    timed_out = False
    try:
        done, _ = await asyncio.wait({exited}, timeout=timeout)
        timed_out = not done
        if not timed_out and not eof.done():      # what the command left behind may still hold the pipes
            await asyncio.wait({eof}, timeout=SHELL_GRACE_S)
    finally:
        # Always end with the guard's clean-up. It stays alive until here, so an agent killed by SIGKILL at
        # any moment still takes everything the command started with it (the guard gets SIGTERM then).
        try:
            os.kill(p.pid, signal.SIGTERM)
        except OSError:
            pass
        try:
            if not closed.done():
                await asyncio.wait({closed}, timeout=GUARD_WAIT_S)
        except asyncio.CancelledError:            # cancelled again while waiting: do not wait any more
            shell_hard_end(p, fds, open_fds, status_r, take, loop)
            raise
        if closed.done() and b"done " not in status:   # the guard ended without its clean-up: at least its
            try:                                      # process group, before the guard is reaped (so its PID,
                os.killpg(p.pid, signal.SIGKILL)      # the group's ID, cannot have been reused: review 3, L10)
            except OSError:
                pass
        shell_hard_end(p, fds, open_fds, status_r, take, loop)
    words = {}
    for line in status.decode("ascii", "replace").splitlines():
        parts = line.split()
        if parts:
            words[parts[0]] = parts[1:]
    code = None
    if "exit" in words and not timed_out:
        try:
            code = int(words["exit"][0])
        except (ValueError, IndexError):
            pass
    try:
        killed, alive, guarded = (int(x) for x in words["done"][:3])
    except (KeyError, ValueError):
        killed = alive = guarded = None
    out = {"exit_code": code,
           "stdout": bufs[0].decode("utf-8", "replace"), "stderr": bufs[1].decode("utf-8", "replace")}
    if killed is None:
        out["warning"] = ("the tool's process guard ended without cleaning up (did the command kill it?); "
                          "processes the command started may still be running")
        if timed_out:
            out["timed_out"] = "no result within %g s; the command may still be running" % timeout
    else:
        if timed_out:
            out["timed_out"] = ("killed after %g s" % timeout if not alive else
                                "stopped after %g s; see not_killed" % timeout)
        elif "exit" not in words:                 # the guard got a signal before the shell exited
            out["killed"] = ("the command did not finish: the tool's process guard got a signal (from the "
                             "command itself?) and killed %d process(es)" % killed)
        elif killed:
            out["background"] = ("%d process(es) the command left running were killed when its shell exited"
                                 % killed)
        if alive:
            out["not_killed"] = ("%d process(es) the command started could not be killed and may still be "
                                 "running" % alive)
        if not guarded:
            out["warning"] = ("the process guard could not become a subreaper; processes the command started "
                              "in the background may still be running")
    if cut[0] or cut[1]:
        out["truncated"] = "output cut at %d bytes per stream" % st.cap
    return json.dumps(out, ensure_ascii=False)


def shell_hard_end(p, fds, open_fds, status_r, take, loop):
    """Collect what is left in the pipes, close them, reap the guard. If the guard has not reported by now,
    kill it and its process group (best effort; its adopted processes may then escape)."""
    if p.poll() is None:
        try:
            p.wait(timeout=0.5)                   # after its report the guard exits at once
        except subprocess.TimeoutExpired:
            log("shell guard %d did not finish its clean-up; killing it" % p.pid)
            for kill in (lambda: os.killpg(p.pid, signal.SIGKILL), lambda: os.kill(p.pid, signal.SIGKILL)):
                try:
                    kill()
                except OSError:
                    pass
            try:
                p.wait(timeout=1)
            except subprocess.TimeoutExpired:
                pass
    for i, fd in enumerate(fds):
        if fd in open_fds:
            take(i)                               # what is already in the pipe
            try:
                loop.remove_reader(fd)
            except Exception:
                pass
    for f in (p.stdout, p.stderr):
        try:
            f.close()
        except OSError:
            pass
    try:
        loop.remove_reader(status_r)
    except Exception:
        pass
    try:
        os.close(status_r)
    except OSError:
        pass
