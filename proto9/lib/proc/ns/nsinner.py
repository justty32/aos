# nsinner.py: the box inside the box -- the bwrap argv that runs one command (the shell tool's) where only the cwd is writable.
# "The inner box of the shell tool" in aos-spec/proc/ns impl. Not a proc: no list file, no kernel, no record. Built for code
# an agent that is itself shut in writes: it sees the cwd (rw), a fresh /tmp, $AOS_HOME and sys (ro) and nothing else -- not
# the agent's instance, not the source folder, not a socket; no network; its own pid, ipc, uts and cgroup namespaces; no
# new user namespaces of its own. Never reuses kernnsneed.needed (it adds the source folder). Failure: a reason, never a guess.
import os, shutil

import nsbwrap
import nslist

NPROC = 256             # RLIMIT_NPROC of the command, set inside the box by `ulimit -u` (before that, bwrap's own clone would count the whole account)
FSIZE = 1 << 30         # RLIMIT_FSIZE: the biggest file the command can write (1 GiB)
OOM_ADJ = 1000          # oom_score_adj: the command and what it starts are the first the system kills
FLAGS = ['--unshare-all', '--unshare-user', '--disable-userns', '--unshare-pid', '--unshare-ipc', '--unshare-uts',
         '--unshare-cgroup', '--new-session', '--die-with-parent']


def limit_self():
    """For Popen's preexec_fn: the file size limit and oom_score_adj, set before bwrap runs (they stay on everything inside)."""
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (FSIZE, FSIZE))
    with open('/proc/self/oom_score_adj', 'w') as fh:
        fh.write(str(OOM_ADJ))


def argv(cwd, tmp, home, env, proc):
    """-> the bwrap words up to and including `--`; the command follows. cwd: writable, bound at its own path; tmp: a folder
    bound at /tmp; home: $AOS_HOME ('' for none), read only; env: the whole environment inside (nothing else is passed);
    proc: also a fresh /proc (of the inner pid namespace; the outer /proc is never bound)."""
    a = [nsbwrap.bwrap_path()] + FLAGS + ['--dev', '/dev'] + (['--proc', '/proc'] if proc else [])
    real = os.path.realpath(home) if home else ''
    binds = [(d, 'ro', d) for d in nslist.place_paths('sys')]
    binds += [(real, 'ro', real)] if home else []
    binds += [('/tmp', 'rw', tmp), (cwd, 'rw', cwd)]
    links = [('--symlink', real, home)] if home and real != home else []
    for dst, kind, src in sorted(binds, key=lambda b: nsbwrap.depth(b[0])):      # deeper last, so what is deeper wins
        if os.path.islink(src):      # /bin -> usr/bin and the like: made as the same link
            links.append(('--symlink', os.readlink(src), dst))
        else:
            a += ['--bind' if kind == 'rw' else '--ro-bind', src, dst]
    for words in links:
        a += list(words)
    a += ['--clearenv']
    for k, v in env.items():
        a += ['--setenv', k, v]
    return a + ['--chdir', cwd, '--']


def make(cwd, tmp, home, env, program):
    """program: [shell, '-c', command]. -> (the full argv that runs it inside the inner box, ''), or (None, why it cannot be
    made). Each way is tried first with a harmless command: with a fresh /proc, and when this machine refuses that (a nested
    user namespace may), without any /proc. Never the outer /proc, never without the pid namespace."""
    if not nsbwrap.bwrap_path():
        return None, 'there is no bwrap (bubblewrap) on the PATH'
    if cwd == '/':
        return None, 'the cwd is /: only a folder below it can be the one writable place'
    why = ''
    for proc in (True, False):
        a = argv(cwd, tmp, home, env, proc)
        why = nsbwrap.run_probe(a + program[:1] + ['-c', ':'], env)
        if not why:
            return a + [program[0], '-c', f'ulimit -u {NPROC} && exec "$@"', 'ulimit'] + program, ''
    return None, f'bwrap cannot make the box here ({why}; unprivileged user namespaces off?)'


def encloses(cwd, other):
    """True when other is cwd or below it (then the box would give the command a writable way to it)."""
    return other == cwd or other.startswith(cwd.rstrip('/') + '/')


def drop(tmp):
    """Remove the folder tmp and all in it, also what the command made read only."""
    for d, ds, _fs in os.walk(tmp):
        try:
            os.chmod(d, 0o700)
        except OSError:
            pass
    shutil.rmtree(tmp, ignore_errors=True)
