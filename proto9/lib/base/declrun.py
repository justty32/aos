# declrun.py: finds the `use` program and runs one require through it with a time limit, for decl-check.
import os, selectors, shutil, signal, subprocess, sys, time
sys.dont_write_bytecode = True


def find(use, base, path):
    """execvp convention: absolute as is, with a slash relative to base, bare name looked up in path; None if not runnable."""
    if "/" in use:
        exe = use if os.path.isabs(use) else os.path.join(base, use)
        return exe if os.path.isfile(exe) and os.access(exe, os.X_OK) else None
    return shutil.which(use, path=path)


def killg(p, sig):
    try:
        os.killpg(p.pid, sig)
    except OSError:
        pass


def run(argv, data, env, limit):
    """Returns (code, timed_out, ms, reason); code None = could not start."""
    # verdict = exit code only (+ timeout / could-not-start); reason is for humans, never decides ok/fail
    t0 = time.time()
    try:
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL if data is None else subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env=env, start_new_session=True)
    except (OSError, ValueError):
        return None, False, 0, ""
    bufs = {p.stdout: b"", p.stderr: b""}
    sel = selectors.DefaultSelector()
    for f in bufs:
        os.set_blocking(f.fileno(), False)
        sel.register(f, selectors.EVENT_READ)

    def pump(wait):     # reads what is ready for up to `wait` s; never blocks on EOF, a background child may hold the pipes
        for key, _ in sel.select(wait):
            try:
                chunk = key.fileobj.read(65536)
            except OSError:
                chunk = None
            if chunk:
                bufs[key.fileobj] += chunk
            elif chunk is not None:
                sel.unregister(key.fileobj)

    if data is not None:
        try:
            p.stdin.write(data)
            p.stdin.close()
        except OSError:
            pass
    deadline = t0 + limit / 1000
    while p.poll() is None and time.time() < deadline:
        pump(0.05)
    timed = p.poll() is None
    if timed:
        killg(p, signal.SIGTERM)
        try:
            p.wait(0.5)
        except subprocess.TimeoutExpired:
            killg(p, signal.SIGKILL)
            p.wait()
    ms = int((time.time() - t0) * 1000)
    end = time.time() + 0.2     # what is left in the pipes
    while sel.get_map() and time.time() < end:
        pump(0.02)
    for f in bufs:
        f.close()
    so, err = bufs[p.stdout], bufs[p.stderr]
    lines = [l.strip() for l in (err.strip() or so).decode("utf-8", "replace").splitlines() if l.strip()]  # no stderr: a sub-check summary
    reason = lines[-1].replace("\t", " ")[:200] if lines else ""
    code = p.returncode
    return (128 - code if code < 0 else code), timed, ms, reason
