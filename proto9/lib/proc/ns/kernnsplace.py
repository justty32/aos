# kernnsplace: the places of one start and the fds opened for them, what is seen under them, and why a proc that may have widened its namespace is not started.
import os

import kernfd
from nslist import NsError, under

OWN_DIRS = ('/dev', '/proc', '/sys')      # rest "hidden": the box has its own (no /sys)


class Plan:
    """The places of one start (see nsbwrap.command) and the fds opened for them (closed by close())."""

    def __init__(self, procs):      # procs: the real X/kernel/procs, inside which no link is followed
        self.procs = procs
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


def pin_ways(pl, hide_covers, rest):
    """Make each folder on the way to one of the paths in hide_covers a mount point inside (bound onto itself, writable) when
    the proc could otherwise rename or remove it: it could move what is mounted there along with the folder, and the next start
    would not find the path by its name. The paths: the hidden ones, the ones given read only (listed, the cwd, a need), and
    the instance of the proc (a folder above it renamed, one of its own making put there, would be read and run from outside
    as an instance not shut in). Call it after every other place is put."""
    for h in hide_covers:
        parts = os.path.realpath(h).split('/')[1:-1]
        for i in range(1, len(parts) + 1):
            a = '/' + '/'.join(parts[:i])
            if any(d == a for d, _k, _s in pl.places) or not os.path.isdir(a) or os.path.islink(a):
                continue
            if _writable_inside(pl.places, os.path.dirname(a), rest):
                pl.put('rw', pl.open(a, 'a folder on the way to a hidden or read-only path or the instance', True), a)


def _writable_inside(places, d, rest):
    """True when the proc may write in folder d: the deepest place that holds it is rw (none: only with rest "open")."""
    best = None
    for n, (dst, kind, _s) in enumerate(places):
        key = (dst.count('/') if dst != '/' else 0, n)
        if kind != 'link' and under(d, dst) and (best is None or key >= best[0]):
            best = (key, kind)
    return rest == 'open' if best is None else best[1] == 'rw'


class Sight:
    """What of the outside is seen inside by itself. private: rest "hidden" or "ro", the proc has a temp folder of its own
    at /tmp, so what is outside below /tmp is not there unless a place under /tmp gives it."""

    def __init__(self, rest, private):
        self.rest, self.private = rest, private
        self.tmp = os.path.realpath('/tmp')

    def is_tmp(self, p):
        return self.private and p in ('/tmp', self.tmp)

    def in_tmp(self, p):
        return self.private and (under(p, '/tmp') or under(p, self.tmp))

    def gone(self, p):
        """p (written or real) is not there unless a place gives it."""
        return self.rest == 'hidden' or self.in_tmp(p) or self.in_tmp(os.path.realpath(p))

    def gone_link(self, lp):
        """The same for a link itself (its folders already real), not followed."""
        return self.rest == 'hidden' or self.in_tmp(lp)

    def own(self, p):
        """p is in what the box has of its own (rest "hidden": /dev, /proc, no /sys), so the outside one is not seen there."""
        return self.rest == 'hidden' and any(under(p, d) for d in OWN_DIRS)

    def above(self, s, p):
        """A place given at s shows p (not: s is above /tmp and p below it, where the private temp folder lies between)."""
        return under(p, s) and (not self.in_tmp(p) or self.in_tmp(s))


def under_cover(x, covers, listed):
    """True when the deepest of the covers and the listed real paths that holds x is a cover."""
    def deep(ds):
        return max((d.count('/') if d != '/' else 0 for d in ds if under(x, d)), default=-1)
    return deep(covers) > deep(listed)


def inside_name(q, see, covers, shown, made, hops=40):
    """The name inside at which something for the written path q is placed: q walked part by part, a link followed only when it
    is there inside (in made, or given by the deepest of the covers and the real places shown that holds it, or held by none and
    not see.gone_link). From the first link that is not, the rest is taken as written. A place is never put on a link that is
    there: bwrap would follow it outside its new root and fail."""
    done, parts = '/', q.split('/')[1:]
    while parts:
        part = parts.pop(0)
        if part in ('', '.'):
            continue
        if part == '..':
            done = os.path.dirname(done)
            continue
        p = os.path.join(done, part)
        if not os.path.islink(p):
            done = p
            continue
        there = p in made or (not under_cover(p, covers, shown) and (any(see.above(s, p) for s in shown) or not see.gone_link(p)))
        if not there or not hops:
            return os.path.normpath(os.path.join(p, *parts))
        hops -= 1
        to = os.readlink(p)
        parts = to.split('/') + parts
        done = '/' if to.startswith('/') else done
    return done


def place_names(pl, named, inside):
    """Every place at or below a real path, once more under each written name of that path, so that a cover, a read-only path or
    a guard of the instance holds under all of them. named: [(written, real)]; inside: inside_name. A name that is there
    through a link seen inside needs nothing; one below another written name is reached through the link or folder there."""
    made = {}
    for q, r in named:
        d = inside(q)
        if d != r:
            made[d] = r
    real = [p for p in pl.places if p[1] != 'tmp']
    for d, r in made.items():
        if r == '/':
            raise NsError(f'{d} is a link to /, and the link itself is not seen inside: list "/" instead')
        o = max((o for o in made if o != d and under(d, o)), key=len, default=None)
        if o:      # what is at o is what is at its real path: does the rest of the name lead to r from there?
            ro = made[o].rstrip('/')
            x = inside(ro + d[len(o):])
            if x == r:
                continue
            d = o + x[len(ro):] if under(x, ro) else x      # no: a link on the way is not there
        if not any(p[0] == r for p in real):      # seen by itself or in a listed folder at r, but not at d
            pl.put('ro', None if d == r else r, d)
        for dst, kind, src in real:
            if under(dst, r):
                pl.put(kind, src if src is not None or kind == 'cover' else dst, d + dst[len(r):])


def real_name(p):
    """p with the links above its last name followed, not that name itself (p may be a link)."""
    return os.path.join(os.path.realpath(os.path.dirname(p)), os.path.basename(p))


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
