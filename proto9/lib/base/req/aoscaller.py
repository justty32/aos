# aoscaller.py: one call from the caller's side -- run_capture runs a file or an exec metatable with all output collected
# (timeout, cancel, "could not be started"); req_capture and req_stream send a request to a .sock or .in/.out through aosreq.
# Ending what it ran: killpg (the process group), killtree (the group and everything below it, in whatever session).
import os, signal, subprocess, threading, time

import aospath
from aoswire import err_text
from aosmt import MtppError, cannot_run_why, exec_env, exec_target
import aosreq


def killpg(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except OSError:
        pass


def _stat(pid):
    """(parent pid, start time) of the live process pid, or None (gone, a zombie)."""
    try:
        with open(f'/proc/{pid}/stat') as fh:
            f = fh.read().rsplit(')', 1)[1].split()
        return None if f[0] == 'Z' else (int(f[1]), f[19])
    except (OSError, ValueError, IndexError):
        return None


def procs_below(pid):
    """-> [(pid, start time)]: every live process below pid (its children, theirs, ...), whatever process group or
    session they moved to. One that was handed over to init (its parent ended) is no longer below it."""
    kids = {}
    for n in os.listdir('/proc'):
        if n.isdigit():
            st = _stat(int(n))
            if st:
                kids.setdefault(st[0], []).append((int(n), st[1]))
    out, todo = [], [pid]
    while todo:
        for c in kids.get(todo.pop(), ()):
            out.append(c)
            todo.append(c[0])
    return out


def kill_procs(procs, sig=signal.SIGKILL):
    """sig to each (pid, start time) of procs_below that is still that process (not a pid given out again)."""
    for pid, start in procs:
        st = _stat(pid)
        if st and st[1] == start:
            try:
                os.kill(pid, sig)
            except OSError:
                pass


def killtree(p):
    """SIGKILL to p's process group and to everything below p: what it started that moved to a session of its own goes
    too (a CLI runs each shell command in a new session; killpg alone leaves those running after their parent is
    gone). They are stopped first (SIGSTOP), so none starts another between the look and the kill."""
    seen = {}
    for _ in range(5):
        try:
            os.killpg(p.pid, signal.SIGSTOP)
        except OSError:
            pass
        new = [x for x in procs_below(p.pid) if seen.get(x[0]) != x[1]]
        if not new:
            break
        seen.update(new)
        kill_procs(new, signal.SIGSTOP)
    killpg(p)
    kill_procs(seen.items())


def req_capture(t, argv, data=b'', timeout=None, cancel=None, partial=False):
    """One request, all of stdin given, all output collected: (exit code, text). See aosreq.capture."""
    return aosreq.capture(t, argv, data, timeout=timeout, cancel=cancel, partial=partial)


def req_stream(t, argv, in_file, write, write_err=None):
    """One request, streaming both ways (o frames to write, e frames to write_err or else write); returns the exit code.
    See aosreq.stream."""
    return aosreq.stream(t, argv, in_file, write, write_err=write_err)


def run_capture(t, argv, data=b'', timeout=None, cancel=None, env=None, procs=None, cwd=None, nostart=None,
                partial=False, stderr=subprocess.STDOUT, maxout=None):
    """Run t (a file, or a folder with an exec metatable) with all of stdin given and all output collected: (exit code,
    text). 127 = t is not there, 126 = cannot be run. 124 = timed out, 130 = cancelled (both kill the process group and
    everything below it: killtree).
    nostart (a dict): for hooks and the llm, where "could not be started" is its own case ("A hook cannot be called" in aos-spec/proc/hook, "Failed llm call" in aos-spec/agent):
    then nostart['why'] is set (English) -- nothing to run, an exec metatable that is unusable, Popen failed.
    partial: on a timeout or a cancel, give what the callee had printed so far instead of "timed out" / "cancelled".
    stderr: where the callee's stderr goes (joined to stdout unless told; X tooldef: away, "Only stdout is the result" in aos-spec/llm/tooldef).
    maxout: at most this many bytes of output are taken; more kills the process group: 1, an English line (ours)."""
    env = env or os.environ
    try:
        found = exec_target(t, env)
        bad = None if found else cannot_run_why(t, env)
    except MtppError:
        found, bad = None, cannot_run_why(t, env)
    if found is None:
        if nostart is not None:
            nostart['why'] = bad
        return (126 if os.path.exists(t) else 127), err_text(bad)
    f, obj = found
    end = time.time() + timeout if timeout else None

    over = []

    def expired():
        return (cancel is not None and cancel.is_set()) or (end is not None and time.time() > end) or bool(over)

    def why():
        if over:
            return 1, f'its output was longer than {maxout} bytes: stopped, the rest not read\n'
        if cancel is not None and cancel.is_set():
            return 130, 'cancelled\n'
        return 124, f'timed out after {timeout:g} s\n'
    try:
        p = subprocess.Popen([f] + list(argv), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
                             start_new_session=True, env=exec_env(env, obj), cwd=cwd)
    except OSError as e:
        if nostart is not None:
            nostart['why'] = f'{f}: {e.strerror or e}'
        return 126, err_text(f'cannot run {f}: {e}')
    if procs is not None:
        procs.add(p)
    buf = []

    def feed():
        try:
            p.stdin.write(data)
            p.stdin.close()
        except OSError:
            pass

    def drain():
        n = 0
        for b in iter(lambda: p.stdout.read1(65536), b''):
            n += len(b)
            if maxout is not None and n > maxout:
                over.append(1)
                break
            buf.append(b)
    threading.Thread(target=feed, daemon=True).start()
    td = threading.Thread(target=drain, daemon=True)
    td.start()
    try:
        while True:
            try:
                p.wait(timeout=0.03)
                break
            except subprocess.TimeoutExpired:
                if expired():
                    killtree(p)
                    p.wait()
                    if partial:
                        td.join(1)
                        return why()[0], b''.join(buf).decode('utf-8', 'replace')
                    return why()
        td.join(1)
        if over:
            return why()
    finally:
        if procs is not None:
            procs.discard(p)
    return p.returncode, b''.join(buf).decode('utf-8', 'replace')
