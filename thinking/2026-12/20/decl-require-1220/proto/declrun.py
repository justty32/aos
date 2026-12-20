# declrun.py: finds the `use` program and runs one require through it with a time limit, for decl-check.
import os, shutil, signal, subprocess, sys, time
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
    timed = False
    try:
        so, err = p.communicate(data, timeout=limit / 1000 if limit else None)
    except subprocess.TimeoutExpired:
        timed = True
        killg(p, signal.SIGTERM)
        try:
            so, err = p.communicate(timeout=0.5)
        except subprocess.TimeoutExpired:
            killg(p, signal.SIGKILL)
            so, err = p.communicate()
    lines = [l.strip() for l in (err.strip() or so).decode("utf-8", "replace").splitlines() if l.strip()]  # no stderr: a sub-check summary
    reason = lines[-1].replace("\t", " ")[:200] if lines else ""
    code = p.returncode
    return (128 - code if code < 0 else code), timed, int((time.time() - t0) * 1000), reason
