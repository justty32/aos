# kernmv.py: `kernel rm --mv <folder> <id>` ("rm --mv" in aos-spec/proc/kernel): the proc leaves the list, its instance is moved to a folder the caller names.
# The move is one rename, so all or nothing. The instance of a proc shut in was written from inside: outside X/kernel/procs/ the
# place no longer tells that, so its record gets the mark P/ns/kept first (aos_box.KEPT), and those outside go on running nothing from it.
import errno, os

import aos_box
import aos_lib as L
import kernfd
import kernold
from kernexec import shown

WHAT, NONE = 'kernel rm --mv', 'nothing was changed'


def _mark(P):
    """P/ns/kept made (an empty file), never through a link. OSError, kernfd.LinkError when it cannot."""
    nfd = kernfd.walk(P, ['ns'])
    try:
        os.close(os.open(aos_box.KEPT, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=nfd))
    finally:
        os.close(nfd)


def _unmark(P):
    try:
        nfd = kernfd.walk(P, ['ns'])
        try:
            os.unlink(aos_box.KEPT, dir_fd=nfd)
        finally:
            os.close(nfd)
    except (kernfd.LinkError, OSError):
        pass      # left behind it changes nothing: in X/kernel/procs/ the place tells already


def _to_why(k, to):
    """'' when an instance can be moved to the path to, else why not."""
    if os.path.lexists(to):
        return f'{shown(to)} is there already'
    up = os.path.dirname(to)
    if not os.path.isdir(up):
        return f'{shown(up)} is not a folder'
    real = os.path.join(os.path.realpath(up), os.path.basename(to))
    if aos_box.INSTANCE.fullmatch(real) or aos_box.under(real, os.path.realpath(k.pdir)):
        return f'{shown(to)} is where a kernel keeps the instances of its procs'
    if aos_box.place(up) is not None:
        return f'{shown(to)} is in an instance shut in a namespace: the agent there could change what is kept'
    return ''


def c_mv(k, i, to, out):
    """rm --mv on kernel k. Success: 0, nothing printed. Any refusal: not 0, English, nothing changed."""
    bad = L.path_check(WHAT, shown(to), 'the folder to keep it at is a unix path')
    if bad:
        return k.fail(out, f'{bad[1]}; {NONE}', bad[0])
    to = os.path.normpath(to)
    no = lambda why: k.fail(out, f'{WHAT}: {why}; {NONE}')
    with k.lock:
        e = k.procs.get(i)
        if not e:
            return no(f'no proc "{i}"')
        if e['kind'] != 'exec':
            return no(f'{i} was added, its root is not here: "kernel rm {i}" takes it off the list and leaves it where it is')
        if e['status'] == 'running':
            return no(f'{i} is running: stop it first ("kernel kill {i}")')
        if e.get('busy'):
            return no(f'a call on {i} has not answered yet (exec, start, wake, kill or sleep): try again when it has')
        old = os.path.join(k.pdir, i)
        if os.path.islink(old) or not os.path.isdir(old):
            return no(f'its root {old} is not a folder (a link, or missing)')
        why = _to_why(k, to)
        if why:
            return no(why)
        alive = kernold.alive_under(old, e.get('pid'), 'AOS_PROC_SELF', e.get('pid_start'))
        if alive:
            return no(f'something under {old} is still alive ({alive}): stop that first ("kernel start {i}", then "kernel kill {i}")')
        boxed = aos_box.record_shuts(old)
        if not boxed and aos_box.place(old) is not None:      # its files came from inside a box above it, and no record of its own would tell
            return no(f'{old} is in an instance shut in a namespace: keep that whole instance instead')
        try:
            if boxed:
                _mark(old)
            os.rename(old, to)
        except (kernfd.LinkError, OSError) as x:
            if boxed:
                _unmark(old)
            return no(f'cannot move {old} to {shown(to)} (' + ('another file system; name a folder on the same one' if
                                                        getattr(x, 'errno', None) == errno.EXDEV else str(x)) + ')')
        k.procs.pop(i)
        try:
            k.save()
        except OSError as x:      # still on the list on disk: put it back, so it is as before
            k.procs[i] = e
            try:
                os.rename(to, old)
            except OSError as y:
                return k.fail(out, f'{WHAT}: cannot write the registry ({x}), nor move {shown(to)} back to {old} ({y}): it is at {shown(to)}, still on the list')
            if boxed:
                _unmark(old)
            return no(f'cannot write the registry ({x})')
    k.log(f'{i} taken off the list, its root kept at {shown(to)}')
    return 0
