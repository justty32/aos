# aos_boxof.py: which box of the kernel's a live process is in, by what it cannot set for itself: its mount namespace, never its environment.
# A proc shut in (aos-spec/proc/ns) runs in a mount namespace bwrap made for it, in a user namespace of its own; the kernel
# binds its instance P there, and P/ns read only over it. So the mount table of that namespace says whose box it is. A
# program inside has no rights over that namespace. It can make a user namespace of its own below it (and in that one mount
# or chroot what it likes): such a process is not asked, the box above it is -- the user namespaces are climbed to the one
# right below the caller's, and only a process of a mount namespace that one owns, with its root where it was, is a witness.
# Seen from the caller: what runs in the caller's own mount namespace is in no box, for a caller in a box too.
import os
import re

import aos_box

NS_GET_USERNS, NS_GET_PARENT = 0xb701, 0xb702      # linux/nsfs.h: the user namespace that owns one; the one above a user namespace
DEEP = 40      # user namespaces nest at most 32 deep


def _id(st):
    return st.st_dev, st.st_ino


def _ns_mounts(n):
    """The instances P for which the process n ('self', a pid) sees a mount at P/ns, as a set of real paths; None when its table
    does not start at the top: its root was moved (chroot into another namespace: "/" as its root, and an empty table)."""
    out, top = set(), False
    with open(f'/proc/{n}/mountinfo', 'rb') as fh:
        for row in fh:
            f = row.split(b' ')
            top = top or len(f) > 4 and f[4] == b'/'
            if len(f) < 5 or not f[4].endswith(b'/ns'):
                continue
            at = os.fsdecode(re.sub(rb'\\([0-7]{3})', lambda m: bytes([int(m.group(1), 8)]), f[4]))
            if aos_box.INSTANCE.fullmatch(at[:-3]):
                out.add(os.path.realpath(at[:-3]))
    return out if top else None


class Boxes:
    """One look at the live processes. look(pid) -> the key of the box it is in, or None: in none, or it cannot be told here
    (no such namespaces, not ours to look at). homes: key -> the instances its witnesses name so far; empty: a box somebody else
    made (a CLI's own sandbox). A key not in it: nobody seen yet can say whose box it is; look at more processes."""

    def __init__(self):
        self.homes = {}
        try:
            self.mnt, self.user = _id(os.stat('/proc/self/ns/mnt')), _id(os.stat('/proc/self/ns/user'))
            self.own = _ns_mounts('self') or set()      # a box in a box sees the outer one's mounts too
        except OSError:
            self.mnt = None

    def look(self, pid):
        if self.mnt is None:
            return None
        try:
            if _id(os.stat(f'/proc/{pid}/ns/mnt')) == self.mnt:
                return None
            key, first = self._key(pid)
        except (OSError, ImportError):
            return None
        if first:
            try:
                if os.readlink(f'/proc/{pid}/root') == '/':
                    seen = _ns_mounts(pid)
                    if seen is not None:
                        self.homes[key] = self.homes.get(key, set()) | (seen - self.own)
            except OSError:      # it ended meanwhile, or is not to be looked at: no witness
                pass
        return key

    def _key(self, pid):
        """-> (what tells the box of pid from others, is its mount namespace the box's own)."""
        import fcntl
        fds = [os.open(f'/proc/{pid}/ns/mnt', os.O_RDONLY | os.O_CLOEXEC)]
        try:
            mnt = _id(os.fstat(fds[0]))
            fds.append(fcntl.ioctl(fds[0], NS_GET_USERNS))      # an OSError: its owner is not below the caller's
            if _id(os.fstat(fds[1])) == self.user:      # made without a user namespace (by root)
                return mnt, True
            for _ in range(DEEP):
                fds.append(fcntl.ioctl(fds[-1], NS_GET_PARENT))
                if _id(os.fstat(fds[-1])) == self.user:
                    return _id(os.fstat(fds[-2])), len(fds) == 3
            raise OSError('user namespaces nested too deep')
        finally:
            for fd in fds:
                os.close(fd)


def boxed_in(pid):
    """Whose box the process pid is in: '' in no box of a kernel's (or it cannot be told), else the instance P of the proc
    shut in; '?' when it is in a box and nobody left there can say whose."""
    b = Boxes()
    key = b.look(pid)
    if key is None:
        return ''
    if not b.homes.get(key):
        for n in os.listdir('/proc'):
            if n.isdigit():
                b.look(n)
                if b.homes.get(key):
                    break
    if key not in b.homes:
        return '?'
    return ' '.join(sorted(b.homes[key]))
