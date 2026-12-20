# peergit.py: the port's working copy of the hub repo (N/peer/repo): made like the remote before a sync, and one commit pushed after.
"""The working copy is a cache: ready() throws away whatever in it was not pushed, so a sync that died leaves nothing
to repair. What must survive is in N/peer/state.json and in the stubs, never only here.

Each function raises GitError(why in English) when git fails or does not answer in time."""
import os
import subprocess

NET_WAIT = 120      # seconds for a git command that talks to the remote
LOCAL_WAIT = 60     # seconds for one that does not
PUSH_TRIES = 3      # a push refused because the remote moved is tried again this many times in all


class GitError(Exception):
    """git failed: one English line."""


def _git(conf, words, wait=LOCAL_WAIT, ok=(0,)):
    """Run git in the working copy. -> (exit code, output). Raises GitError on an exit code not in ok."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', LC_ALL='C')
    argv = ['git', '-C', conf.clone, '-c', f'user.name=aos peer {conf.me}', '-c', f'user.email=peer@{conf.me}.invalid',
            '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null',
            '-c', 'core.symlinks=false'] + list(words)      # core.symlinks: a link in the hub arrives as a plain file (not vouched for)
    try:
        r = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                           timeout=wait)
    except subprocess.TimeoutExpired:
        raise GitError(f'git {words[0]} did not finish within {wait} s')
    except OSError as e:
        raise GitError(f'git cannot be run ({e.strerror})')
    out = r.stdout.decode('utf-8', 'replace').strip()
    if r.returncode not in ok:
        raise GitError(f'git {words[0]} failed ({r.returncode}): {_last(out)}')
    return r.returncode, out


def _last(out):
    """The line of git's output that says why: the first "fatal:" or "error:" line, else the last line."""
    lines = [x.strip() for x in out.splitlines() if x.strip()]
    why = [x for x in lines if x.startswith(('fatal:', 'error:'))]
    return (why[0] if why else lines[-1])[:300] if lines else 'no output'


def _remote_ref(conf):
    return f'refs/remotes/origin/{conf.branch}'


def has_remote_branch(conf):
    return _git(conf, ['rev-parse', '-q', '--verify', _remote_ref(conf)], ok=(0, 1))[0] == 0


def ready(conf):
    """Make the working copy the same as the remote branch (an empty one when the remote has no such branch yet).
    Whatever was committed or changed here and not pushed is thrown away."""
    if not os.path.isdir(os.path.join(conf.clone, '.git')):
        try:
            os.makedirs(conf.clone, mode=0o700, exist_ok=True)
        except OSError as e:
            raise GitError(f'cannot make {conf.clone} ({e.strerror})')
        _git(conf, ['init', '-q'])
    if _git(conf, ['remote', 'get-url', 'origin'], ok=(0, 1, 2))[1] != conf.repo:
        _git(conf, ['remote', 'remove', 'origin'], ok=(0, 1, 2))
        _git(conf, ['remote', 'add', 'origin', conf.repo])
    _unlink_links(conf.clone)
    _git(conf, ['rebase', '--abort'], ok=(0, 1, 128))
    _git(conf, ['fetch', '-q', '--prune', 'origin'], wait=NET_WAIT)
    if has_remote_branch(conf):
        _git(conf, ['checkout', '-q', '-f', '-B', conf.branch, _remote_ref(conf)])
    else:
        _git(conf, ['symbolic-ref', 'HEAD', f'refs/heads/{conf.branch}'])
        _git(conf, ['update-ref', '-d', f'refs/heads/{conf.branch}'], ok=(0, 1))
        _git(conf, ['read-tree', '--empty'])
    _git(conf, ['clean', '-q', '-f', '-d', '-x'])


def _unlink_links(top):
    """Delete every link in the working copy (not in .git): one made by a git of before core.symlinks=false must not
    be followed by the checkout below or by what the port writes after it. A link itself is removed, never its target."""
    for dirpath, dirnames, filenames in os.walk(top):
        if dirpath == top and '.git' in dirnames:
            dirnames.remove('.git')
        for name in dirnames + filenames:
            p = os.path.join(dirpath, name)
            if os.path.islink(p):
                try:
                    os.unlink(p)
                except OSError:
                    pass


def in_history(conf, path):
    """True when the remote branch, as last fetched, has ever held the file path."""
    if not has_remote_branch(conf):
        return False
    return bool(_git(conf, ['log', '-1', '--format=%H', _remote_ref(conf), '--', path])[1])


def publish(conf, message):
    """Commit every change in the working copy and push it. -> True when something was pushed, False when there was
    nothing to commit. A push refused because the remote moved: fetch, rebase, push again."""
    _git(conf, ['add', '-A', '.'])
    if _git(conf, ['diff', '--cached', '--quiet'], ok=(0, 1))[0] == 0:
        return False
    _git(conf, ['commit', '-q', '-m', message])
    why = ''
    for _ in range(PUSH_TRIES):
        rc, out = _git(conf, ['push', '-q', 'origin', f'HEAD:refs/heads/{conf.branch}'], wait=NET_WAIT, ok=(0, 1))
        if rc == 0:
            return True
        why = _last(out)
        _git(conf, ['fetch', '-q', 'origin'], wait=NET_WAIT)
        if has_remote_branch(conf):
            try:
                _git(conf, ['rebase', '-q', _remote_ref(conf)])
            except GitError:
                _git(conf, ['rebase', '--abort'], ok=(0, 1, 128))
                raise
    raise GitError(f'git push was refused {PUSH_TRIES} times: {why}')
