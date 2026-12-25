# aos_real.py: the real path of a path that leads through stand-in folders (a folder with a link @real): real_of(p), for whoever keeps or uses a path it was given.
# "The real path of a path" in aos-spec/base/real.md. Links are only looked at (lstat, readlink). An @real lying in an instance shut in
# (aos-spec/proc/ns) is its agent's to write: from outside it is not followed, as aos_box does, so nobody in there sends a path elsewhere.
import errno
import os
import stat

import aos_box

REAL = '@real'


class NoReal(Exception):
    """The real path cannot be found, or nothing is there: the English reason, naming the stand-in folder. Paths in it are as given (not made fit to print)."""


def _stand_in(p):
    """The deepest stand-in folder on the way of the normalized path p, as (its path, what comes after it in p), or None."""
    parts = [x for x in p.split('/') if x]
    found = []
    for i in range(len(parts) + 1):
        if parts[i - 1:i] == [REAL]:
            continue      # Q/@real is the link itself, not one more level
        q = '/' + '/'.join(parts[:i])
        try:
            if stat.S_ISLNK(os.lstat(os.path.join(q, REAL)).st_mode):
                found.append((q, parts[i:]))
        except OSError as e:
            if e.errno == errno.ENOTCONN:
                raise NoReal(f'{q} is in a mount whose server is gone (unmount it, then mount it again)')
        except ValueError:      # a NUL, a lone surrogate: no such name, so nothing stands there
            break
    for q, rest in reversed(found):
        try:
            if not aos_box.walk(q)[1]:
                return q, rest
        except OSError:      # cannot tell whose it is: not followed
            pass
    return None


def real_of(path):
    """The real path of the absolute path, normalized; a path through no stand-in folder is only normalized (its ordinary links stay). NoReal: why not."""
    p = os.path.normpath(path)
    for n in range(aos_box.REALS + 1):
        at = _stand_in(p)
        if at is None:
            return p
        q, rest = at
        if n == aos_box.REALS:
            break
        try:
            to = os.readlink(os.path.join(q, REAL))
        except OSError as e:
            raise NoReal(f'{q} is a stand-in folder, but its {REAL} cannot be read ({e.strerror or e})')
        if not to.startswith('/'):
            raise NoReal(f'{q} is a stand-in folder, but its {REAL} is broken: it points at "{to}", not at an absolute path')
        try:
            there = stat.S_ISDIR(os.stat(to).st_mode)
        except OSError as e:
            why = 'nothing is there now' if e.errno in (errno.ENOENT, errno.ENOTDIR) else f'that cannot be looked at ({e.strerror or e})'
            raise NoReal(f'{q} is a stand-in folder for {to}, but {why}')
        if not there:
            raise NoReal(f'{q} is a stand-in folder for {to}, but that is not a folder')
        p = os.path.normpath(os.path.join(to, *(rest[1:] if rest[:1] == [REAL] else rest)))
    raise NoReal(f'{path} leads through more than {aos_box.REALS} stand-in folders, one to the next (the last one: {q})')
