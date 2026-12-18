# aosquick.py: run a program that only answers (aos help's exec side, a .cost program): stdin empty, stdout collected, given up after WAIT seconds.
# "aos help starts nothing" in base/cmd/help and "aos cost calls nothing" in base/cmd/cost: aos does not wait for it
# without end; how long is the implementation's (WAIT). Its stderr goes where ours goes. On giving up its whole process
# group is ended, so nothing it started is left behind.
import os
import signal
import subprocess

WAIT = 2.0          # seconds a program that only answers may take
TIMED_OUT = None    # what run_quick gives as the code when it gave up: no program's code can be it (the caller says so in words)


def run_quick(argv, env):
    """Run argv with env, stdin empty -> (exit code, its stdout as text). 126 with the reason when it cannot be started;
    TIMED_OUT ('' as stdout) when it took longer than WAIT."""
    try:
        p = subprocess.Popen(list(argv), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, env=env,
                             start_new_session=True)
    except OSError as e:
        return 126, 'cannot run %s: %s' % (argv[0], e.strerror)
    try:
        b, _ = p.communicate(timeout=WAIT)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        p.communicate()
        return TIMED_OUT, ''
    return p.returncode, b.decode('utf-8', 'replace')
