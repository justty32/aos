"""Run one hook program for parts/hook.py: under shellguard.py (like the shell tool), in the agent's work area,
with one JSON line on stdin, a time limit and an output cap. When the program exits, times out or the run is
cancelled (ctl cancel, ctl stop), the guard kills everything it started."""
import asyncio
import os
import shlex
import signal
import subprocess
import sys
import time

from parts.shell import GUARD, GUARD_WAIT_S, SHELL_GRACE_S, die_with_parent, shell_hard_end

HIDDEN_ENV = ("OPENAI_API_KEY",)          # core already takes it out at start; never hand it on anyway


def environment(extra):
    env = {k: v for k, v in os.environ.items() if k not in HIDDEN_ENV}
    env.update(extra)
    return env


async def run(argv, cwd, stdin, timeout, cap, env):
    """-> {"exit": code or None, "timed_out": bool, "stdout", "stderr" (text, cut at cap bytes each), "cut": bool,
    "ms": int, "killed": n or None, "problem": str or None}. Raises CancelledError after cleaning up."""
    loop = asyncio.get_running_loop()
    t0 = time.monotonic()
    data = stdin.encode("utf-8", "replace")
    status_r, status_w = os.pipe()
    in_r, in_w = os.pipe()
    try:
        p = subprocess.Popen([sys.executable, "-I", "-S", GUARD, "exec " + shlex.join(argv)], cwd=cwd,
                             stdin=in_r, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                             start_new_session=True, close_fds=True, pass_fds=(3,),
                             preexec_fn=die_with_parent(signal.SIGTERM, fd3=status_w))
    except BaseException:
        for fd in (status_r, in_w):
            os.close(fd)
        raise
    finally:
        os.close(status_w)
        os.close(in_r)
    fds = [p.stdout.fileno(), p.stderr.fileno()]
    bufs, cut, open_fds = [bytearray(), bytearray()], [False, False], set(fds)
    exited, eof, closed = loop.create_future(), loop.create_future(), loop.create_future()
    status, sent, writing = bytearray(), [0], [True]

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
            room = cap - len(bufs[i])
            bufs[i] += chunk[:max(room, 0)]
            cut[i] = cut[i] or len(chunk) > room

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
        if not chunk:
            loop.remove_reader(status_r)
            if not closed.done():
                closed.set_result(None)

    def stop_writing():
        if writing[0]:
            writing[0] = False
            loop.remove_writer(in_w)
            os.close(in_w)

    def feed():
        try:
            sent[0] += os.write(in_w, data[sent[0]:sent[0] + 65536])
        except (BlockingIOError, InterruptedError):
            return
        except OSError:                          # the program does not read its stdin: fine
            return stop_writing()
        if sent[0] >= len(data):
            stop_writing()

    for i, fd in enumerate(fds):
        os.set_blocking(fd, False)
        loop.add_reader(fd, take, i)
    os.set_blocking(status_r, False)
    loop.add_reader(status_r, on_status)
    os.set_blocking(in_w, False)
    loop.add_writer(in_w, feed)
    timed_out = False
    try:
        done, _ = await asyncio.wait({exited}, timeout=timeout)
        timed_out = not done
        if not timed_out and not eof.done():
            await asyncio.wait({eof}, timeout=SHELL_GRACE_S)
    finally:
        stop_writing()
        try:
            os.kill(p.pid, signal.SIGTERM)
        except OSError:
            pass
        try:
            if not closed.done():
                await asyncio.wait({closed}, timeout=GUARD_WAIT_S)
        except asyncio.CancelledError:
            shell_hard_end(p, fds, open_fds, status_r, take, loop)
            raise
        if closed.done() and b"done " not in status:   # the guard ended without its clean-up: its process group
            try:                                      # now, before the guard is reaped (its PID, the group's ID,
                os.killpg(p.pid, signal.SIGKILL)      # cannot have been reused yet: review 3, L10; as parts/shell.py)
            except OSError:
                pass
        shell_hard_end(p, fds, open_fds, status_r, take, loop)
    words = dict((ln.split() + [""])[:2] for ln in status.decode("ascii", "replace").splitlines() if ln.strip())
    done_words = status.decode("ascii", "replace").split("done ", 1)[1].split() if b"done " in status else []
    killed = int(done_words[0]) if done_words[:1] and done_words[0].isdigit() else None
    code = int(words["exit"]) if not timed_out and words.get("exit", "").isdigit() else None
    problem = None
    if timed_out:
        problem = "timed out after %g s" % timeout
    elif code is None:
        problem = "ended without an exit code (killed?)"
    elif code == 127:
        problem = "exit 127 (could not run the program?)"
    elif code:
        problem = "exit %d" % code
    return {"exit": code, "timed_out": timed_out, "stdout": bufs[0].decode("utf-8", "replace"),
            "stderr": bufs[1].decode("utf-8", "replace"), "cut": cut[0] or cut[1],
            "ms": int((time.monotonic() - t0) * 1000), "killed": killed, "problem": problem}
