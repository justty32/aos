# ecatmp.py: the temp folder an eca's CLI gets as TMPDIR: which one, made when missing, old entries and an empty one taken away.
# "The CLI's temp folder" in aos-spec/agent/eca/impl/line. ecalib.start_env asks for it at every start of a CLI (off
# screen and in the screen); agentscreen takes an empty one away when the agent stops. What is in it may belong to a job
# that outlived its CLI, so nothing is deleted while in_use says that a process has to do with the folder.
import os
import re
import shutil
import stat
import time

import ecascreen

BASE = '/tmp'      # not X/eca: a sock's path holds 107 bytes
OURS = re.compile(re.escape(BASE) + r'/aos-eca-[0-9a-f]{10}/*')      # a folder() of any eca
OLD_S = 10 * 86400      # systemd-tmpfiles' age for /tmp


def folder(root):
    return os.path.join(BASE, ecascreen.screen_name(root))


def given(line_env):
    """Did a person set TMPDIR for this CLI: in the llm line's --env, or in our env (not another eca's folder, which a
    kernel started from inside that eca's CLI hands on)?"""
    mine = os.environ.get('TMPDIR', '')
    return 'TMPDIR' in line_env or mine != '' and not OURS.fullmatch(mine)


def make(root):
    """folder(root), there and this account's alone; OSError when it cannot be. /tmp is everybody's: what stands there
    already is looked at without following a link."""
    d = folder(root)
    try:
        os.mkdir(d, 0o700)
    except FileExistsError:
        pass
    st = os.lstat(d)
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise OSError(f'{d} is not a folder of this account')
    if stat.S_IMODE(st.st_mode) != 0o700:
        os.chmod(d, 0o700)
    return d


def in_use(d):
    """Has a process of this account d as its TMPDIR, its cwd in d, or a file open in it? True too when nobody can tell (no /proc)."""
    try:
        pids = [p for p in os.listdir('/proc') if p.isdigit()]
    except OSError:
        return True
    var, below = b'TMPDIR=' + os.fsencode(d), d + '/'
    for p in pids:
        at = '/proc/' + p
        try:
            if os.stat(at).st_uid != os.getuid():
                continue
            with open(at + '/environ', 'rb') as fh:
                if any(v.rstrip(b'/') == var for v in fh.read().split(b'\0')):
                    return True
            links = [at + '/cwd'] + [f'{at}/fd/{n}' for n in os.listdir(at + '/fd')]
        except OSError:      # it ended meanwhile, or is not ours to look at
            continue
        for x in links:
            try:
                if (os.readlink(x) + '/').startswith(below):
                    return True
            except OSError:
                pass
    return False


def old(path, before):
    """Was nothing in path (it and all below, no link followed) read, written or changed since before, and is it all files,
    folders and links? A folder's own reading does not count: looking at it here is one."""
    st = os.lstat(path)
    folder_ = stat.S_ISDIR(st.st_mode)
    if not (folder_ or stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)):
        return False
    if max(st.st_mtime, st.st_ctime, st.st_atime if stat.S_ISREG(st.st_mode) else 0) >= before:
        return False
    return not folder_ or all(old(e.path, before) for e in os.scandir(path))


def sweep(d, now=None):
    """Delete the old entries of d, unless d is in use."""
    before = (time.time() if now is None else now) - OLD_S
    gone = []
    for e in list(os.scandir(d)):
        try:
            if old(e.path, before):
                gone.append(e)
        except (OSError, RecursionError):      # cannot be looked at: left
            pass
    if not gone or in_use(d):
        return
    for e in gone:
        if e.is_dir(follow_symlinks=False):
            shutil.rmtree(e.path, ignore_errors=True)
        else:
            try:
                os.unlink(e.path)
            except OSError:
                pass


def start(root, line_env, warn):
    """What this start of root's CLI gets: {'TMPDIR': its folder}, made and swept; {} when a person set one. line_env: the
    llm line's --env. warn(text): called when the folder cannot be had; the CLI then gets /tmp."""
    if not root or given(line_env):
        return {}
    try:
        d = make(root)
        sweep(d)
        return {'TMPDIR': d}
    except OSError as e:
        warn(f'no temp folder of its own for the CLI ({e}); TMPDIR is {BASE}')
        return {'TMPDIR': BASE}


def drop_empty(root):
    """The agent stops: its folder goes when it is empty and no process has to do with it."""
    d = folder(root)
    try:
        if not os.listdir(d) and not in_use(d):
            os.rmdir(d)
    except OSError:      # none there, or something came into it
        pass
