# ecakspawn.py: eca-run starting its CLI -- found on PATH, put in a systemd scope of its own when it can be, as a child.
# "Starting the CLI in a scope" in aos-spec/agent/eca/kernel/impl/run and "Measuring" in aos-spec/agent/eca/kernel/impl: systemd-run --user --scope
# [--expand-environment=no] --slice=aos-eca.slice --unit=aos-eca-<number>-<pid>; stdin, stdout, stderr and the terminal are the CLI's as they are (eca-run never reads
# or writes them). systemd-run's own words go nowhere: a small sh between it and the CLI says "in the scope" on fd 3
# and gives the CLI back the real stderr (fd 4); no word on fd 3 = no scope (no user manager here): the CLI is started
# without one and the slot is not measured. A Windows program (its file starts with "MZ") runs outside Linux: no scope.
# Under a memory or cpu cap (aos_cgcap) there is no scope either: it would take the CLI out from under the cap.
import os, select, shutil, signal

from aos_cgcap import capped
from aos_sdrun import no_expand
from ecakbase import CANNOT_RUN, NOT_FOUND
from ecakmeasure import CGROUP

SLICE = 'aos-eca.slice'
SCOPE_WAIT = 10        # ours: seconds systemd-run may take to make the scope; longer: killed, the CLI runs without one
# in the scope: tell eca-run, give the CLI the real stderr back, take away an XDG_RUNTIME_DIR only systemd-run needed
SH = 'printf x >&3; exec 3>&- 2>&4 4>&-; [ "$1" = unset ] && unset XDG_RUNTIME_DIR; shift; exec "$@"'
DEFAULT = (signal.SIGPIPE, signal.SIGXFSZ)      # python ignores these; the CLI gets them as a shell would give them


def resolve(cmd):
    """-> (the program's path, None) or (None, (126|127, why)): looked up on PATH as a shell does."""
    path = cmd if '/' in cmd else shutil.which(cmd)
    if path is None or not os.path.exists(path):
        return None, (NOT_FOUND, f'{cmd}: not found' + ('' if '/' in cmd else ' on PATH'))
    if os.path.isdir(path) or not os.access(path, os.X_OK):
        return None, (CANNOT_RUN, f'{path}: cannot be run (not an executable file)')
    return path, None


def windows(path):
    try:
        with open(path, 'rb') as fh:
            return fh.read(2) == b'MZ'
    except OSError:
        return False


def spawn(path, argv, env, fa=()):
    return os.posix_spawn(path, argv, env, file_actions=list(fa), setsigmask=set(), setsigdef=DEFAULT)


def start(path, argv, unit):
    """Start the CLI (argv[0] its name) as a child -> (pid, its scope's cgroup folder or None). OSError when it cannot
    be started at all."""
    sd = shutil.which('systemd-run')
    if sd is None or windows(path) or capped():      # capped: it stays where the cap is; no scope line, not measured
        return spawn(path, argv, os.environ), None
    env, keep = dict(os.environ), 'keep'
    if not env.get('XDG_RUNTIME_DIR'):      # systemd-run --user finds the user's bus there (as nsbwrap.runtime_env)
        env['XDG_RUNTIME_DIR'], keep = f'/run/user/{os.getuid()}', 'unset'
    r, w = os.pipe()
    fa = [(os.POSIX_SPAWN_DUP2, w, 3), (os.POSIX_SPAWN_DUP2, 2, 4), (os.POSIX_SPAWN_OPEN, 2, os.devnull, os.O_WRONLY, 0)]
    try:
        pid = spawn(sd, [sd, '--user', '--scope', '--quiet', '--collect', *no_expand(sd), f'--slice={SLICE}', f'--unit={unit}',
                         '--', '/bin/sh', '-c', SH, 'sh', keep, path] + argv[1:], env, fa)
    except OSError:
        os.close(r)
        os.close(w)
        return spawn(path, argv, os.environ), None
    os.close(w)
    try:
        said = os.read(r, 1) if select.select([r], [], [], SCOPE_WAIT)[0] else None
    finally:
        os.close(r)
    if said == b'x':
        return pid, cgroup_of(pid, unit)
    if said is None:      # systemd-run hangs: the CLI has not started (it starts after the word)
        os.kill(pid, signal.SIGKILL)
    os.waitpid(pid, 0)
    return spawn(path, argv, os.environ), None


def cgroup_of(pid, unit):
    """The cgroup folder of pid when it is the scope eca-run made (<unit>.scope), else None."""
    try:
        with open(f'/proc/{pid}/cgroup') as fh:
            for line in fh:
                if line.startswith('0::') and line.rstrip().endswith(f'/{unit}.scope'):
                    return CGROUP + line[3:].rstrip()
    except OSError:
        pass
    return None
