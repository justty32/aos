# kernnsplace: the places of one start and the fds opened for them, and what under the kernel's endpoint may be given.
import os

import kernfd
from nslist import NsError, under


class Plan:
    """The places of one start (see nsbwrap.command) and the fds opened for them (closed by close())."""

    def __init__(self, K, procs):
        self.K, self.procs = K, procs
        self.fds, self.places, self.links = [], [], []      # links: the real place of each link followed while opening

    def keep(self, fd):
        self.fds.append(fd)
        return fd

    def open(self, p, where, last_dir=False):
        try:
            return self.keep(kernfd.open_path(p, self.procs, last_dir, self.links))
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


def widen_why(links, writable, lists=()):
    """'' or why (English): the proc must not be started when it may have widened its own namespace ("A proc shut in cannot
    change its own namespace"). links: real places of links followed to open the listed paths and the cwd; writable: real
    paths the proc may write (its rw paths, cwd, instance); lists: real paths of the --ns list files."""
    for lk in links:
        w = next((w for w in writable if under(lk, w)), None)
        if w:
            return (f'{lk} is a link under {w}, which the proc may write: it may have made the link to reach something '
                    f'else. Remove the link (or do not give the folder above it writable)')
    for lp in lists:
        w = next((w for w in writable if under(lp, w)), None)
        if w:
            return (f'the list file {lp} is under {w}, which the proc may write: it could rewrite its own list. '
                    f'Keep the list file outside every writable path of the proc and outside its cwd')
    return ''
