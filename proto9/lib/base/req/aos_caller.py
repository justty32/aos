# aos_caller.py: one call from the caller's side -- run_capture runs a file or an exec metatable with all output collected
# (timeout, cancel, "could not be started"); req_capture and req_stream send a request to a .sock or .in/.out through aos_req.
# Ending what it ran: aos_kill (killpg, killtree, ...), its names given on from here (aos_lib takes them with the rest).
import collections, os, subprocess, threading, time

import aos_path
from aos_wire import err_text
from aos_mt import MtppError, cannot_run_why, exec_env, exec_target
import aos_req
from aos_kill import *      # killpg, killtree, stop_kill, kill_procs, procs_below, proc_id, proc_alive, signal_proc
from aos_kill import _exited, _reap      # run_capture reaps its own under p.aos_lock (aos_kill._Held)


def req_capture(t, argv, data=b'', timeout=None, cancel=None, partial=False, maxout=None):
    """One request, all of stdin given, all output collected: (exit code, text). See aos_req.capture."""
    return aos_req.capture(t, argv, data, timeout=timeout, cancel=cancel, partial=partial, maxout=maxout)


def req_stream(t, argv, in_file, write, write_err=None):
    """One request, streaming both ways (o frames to write, e frames to write_err or else write); returns the exit code.
    See aos_req.stream."""
    return aos_req.stream(t, argv, in_file, write, write_err=write_err)


def run_capture(t, argv, data=b'', timeout=None, cancel=None, env=None, procs=None, cwd=None, nostart=None,
                partial=False, stderr=subprocess.STDOUT, maxout=None, before=None, keep=None):
    """Run t (a file, or a folder with an exec metatable) with all of stdin given and all output collected: (exit code,
    text). 127 = t is not there, 126 = cannot be run. 124 = timed out, 130 = cancelled (both kill the process group and
    everything below it: killtree).
    nostart (a dict): for hooks and the llm, where "could not be started" is its own case ("A hook cannot be called" in aos-spec/proc/hook, "Failed llm call" in aos-spec/agent):
    then nostart['why'] is set (English) -- nothing to run, an exec metatable that is unusable, Popen failed.
    partial: on a timeout or a cancel, give what the callee had printed so far instead of "timed out" / "cancelled".
    stderr: where the callee's stderr goes (joined to stdout unless told; X tooldef: away, "Only stdout is the result" in aos-spec/llm/tooldef).
    maxout: at most this many bytes of output are taken; more ends it as a timeout does (killtree): 1, an English line (ours).
    keep (bytes): only the last this many bytes of output are held (older ones dropped, the callee keeps running; maxout stops it).
    procs (a set): p is in it while it runs, for another thread's killtree/killpg (kill_children); p is reaped only under
    p.aos_lock, so those never signal its pid once it was given out again.
    before: called once t is found, right before Popen (t is not looked up again); what it returns, unless None, is
    returned as it is and nothing is started (a hook: the proc is ending, and its count of hooks being spawned)."""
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
    if before is not None:
        got = before()
        if got is not None:
            return got
    try:
        p = subprocess.Popen([f] + list(argv), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
                             start_new_session=True, env=exec_env(env, obj), cwd=cwd)
    except OSError as e:
        if nostart is not None:
            nostart['why'] = f'{f}: {e.strerror or e}'
        return 126, err_text(f'cannot run {f}: {e}')
    p.aos_lock = threading.Lock()
    if procs is not None:
        procs.add(p)
    buf = collections.deque()

    def feed():
        try:
            p.stdin.write(data)
            p.stdin.close()
        except OSError:
            pass

    def drain():
        n = held = 0
        for b in iter(lambda: p.stdout.read1(65536), b''):
            n += len(b)
            if maxout is not None and n > maxout:
                over.append(1)
                break
            buf.append(b)
            if keep is not None:      # drop from the front: held stays <= keep (the first kept chunk is cut)
                held += len(b)
                while held > keep:
                    cut = held - keep
                    if cut >= len(buf[0]):
                        held -= len(buf.popleft())
                    else:
                        buf[0] = buf[0][cut:]
                        held = keep
    threading.Thread(target=feed, daemon=True).start()
    td = threading.Thread(target=drain, daemon=True)
    td.start()
    nap = 0.001      # looks often at first (a short program is done in a few ms), then every 30 ms
    try:
        while True:
            if _exited(p):
                _reap(p)
                break
            if expired():
                killtree(p)
                _reap(p)
                if partial:
                    td.join(1)
                    return why()[0], b''.join(list(buf)).decode('utf-8', 'replace')
                return why()
            time.sleep(nap)
            nap = min(nap * 2, 0.03)
        td.join(1)
        if over:
            return why()
    finally:
        if procs is not None:
            procs.discard(p)
    return p.returncode, b''.join(list(buf)).decode('utf-8', 'replace')
