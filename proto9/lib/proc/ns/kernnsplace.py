# kernnsplace: the places of one start and the fds opened for them, and what under the kernel's endpoint may be given.
import os

import kernfd
from nslist import NsError, under


class Plan:
    """The places of one start (see nsbwrap.command) and the fds opened for them (closed by close())."""

    def __init__(self, K, procs):
        self.K, self.procs = K, procs
        self.fds, self.places = [], []

    def keep(self, fd):
        self.fds.append(fd)
        return fd

    def open(self, p, where, last_dir=False):
        try:
            return self.keep(kernfd.open_path(p, self.procs, last_dir))
        except (FileNotFoundError, NotADirectoryError):
            raise NsError(f'{where}: {p}: no such file or folder' + (' (or not a folder)' if last_dir else ''))
        except kernfd.LinkError as x:
            raise NsError(f'{where}: {x}')
        except OSError as x:
            raise NsError(f'{where}: {p}: {x.strerror or x}')

    def walk(self, fd, parts, where, create=False):
        try:
            return self.keep(kernfd.walk(fd, parts, create))
        except kernfd.LinkError as x:
            raise NsError(f'{where}: {x}')
        except OSError as x:
            raise NsError(f'{where}: {os.path.join(kernfd.real(fd), *parts)}: {x.strerror or x}')

    def put(self, kind, fd, *dsts):
        for d in dict.fromkeys(os.path.normpath(x) for x in dsts):
            self.places.append((d, kind, fd))

    def close(self):
        for fd in self.fds:
            os.close(fd)
        self.fds = []


def kept_away(rp, K, P):
    """'' when the real path rp may be given to the proc on instance P, else why: under X outside P only what is inside
    another proc's instance may be listed ("The kernel itself is never given away")."""
    if not under(rp, K) or under(rp, P):
        return ''
    rel = os.path.relpath(rp, K).split('/')
    if rel[:2] == ['kernel', 'procs'] and len(rel) >= 4:
        return ''
    return f'{rp} is in the endpoint of the kernel that starts it ({K}); only a folder or file inside the instance of a proc may be listed'
