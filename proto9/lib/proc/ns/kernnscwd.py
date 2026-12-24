# kernnscwd: what a proc shut in gets of its working folder, so that a cwd is no way round the list to the kernel that starts it.
# "A working folder is no way round the list" in aos-spec/proc/ns/kernel. X is the endpoint of the kernel that starts the proc; a
# kernel above X can start procs too, so each is judged the same. What makes a folder an instance (its socks, kernel/, agent/, ...)
# is given by the list only: of a cwd that is X or holds X, the rest is given. A cwd in that part itself was asked for: it is given.
import json
import os
import re
import stat

import kernnsplace
from nslist import under

# The top level of an instance as aos-layout-check has it ("Wrap the endpoint's top level" in aos-spec/base/req/top) ...
OWN = ('.sock', '.in', '.out', '.exec', '.aosm', '.decl', '.stat', '.ls', '.read', '.write', '.create', '.remove', '.wstat',
       'meta.json', 'state', 'log', 'logs', 'src', 'status', 'ctl', 'cwd')
# ... and the domain folders and files of the domains shipped (a folder with a socket in it, and what meta.json lists, count too)
DOMAINS = ('kernel', 'agent', 'ext', 'ns', 'attention', 'eca', 'eca-kernel', 'llm', 'wca', 'webchat', 'meweb', 'human-desk',
           'user-state.json', 'peer', 'leave.json', 'leave-conf.json', 'leave-log.jsonl', 'translate.json', 'cost.json')
# ... and what somebody working in X obeys or runs without asking: there to read, not to write (so is a folder with a .exec in it)
READ = ('.claude', '.codex', '.mcp.json', '.git', '.githooks', 'CLAUDE.md', 'CLAUDE.local.md', 'AGENTS.md')
CALLS = ('.sock', '.in', '.out')
META_MAX = 1 << 20      # bytes of an instance's meta.json read
ENTRIES_MAX = 500       # entries of one cwd given one by one: each is a mount


class Given:
    """How the cwd is placed. ro: read only; top: the folder of the kernel masked in it, or None; base: 'frame' (top is an
    empty read-only folder that can be listed) or 'ro' (top as a list gives it, read only); entries: [(path, kind, src)]
    of top given all the same; covers: the same kernels where another mount shows them in the cwd, to be covered."""

    def __init__(self, ro, top=None, base='', entries=()):
        self.ro, self.top, self.base, self.entries, self.covers = ro, top, base, list(entries), []

    def masks(self, p):
        """p is in the masked folder and in none of its entries that are given."""
        return self.base == 'frame' and under(p, self.top) and not any(under(p, e) for e, _k, _s in self.entries)


def kernels(K):
    """The endpoints of the kernel at the real path K and of the kernels above it, innermost first."""
    out = [K]
    while True:
        up = os.path.dirname(out[-1])
        if os.path.basename(up) != 'procs' or os.path.basename(os.path.dirname(up)) != 'kernel':
            return out
        out.append(os.path.dirname(os.path.dirname(up)))


def carried(I):
    """The domains the meta.json of the instance I lists."""
    try:
        with open(os.path.join(I, 'meta.json'), 'rb') as fh:
            d = json.loads(fh.read(META_MAX))
    except (OSError, ValueError, RecursionError):
        return set()
    if not isinstance(d, dict):
        return set()
    return {x for k, v in d.items() if k.startswith('ext') and isinstance(v, list) for x in v if isinstance(x, str)}


def read_only(I, n):
    """The entry n of I, not its own, is what somebody working in I obeys, or a program: given to read only."""
    return n in READ or os.path.lexists(os.path.join(I, n, '.exec'))


def is_own(I, n, domains):
    """Is the entry n of the instance I part of what makes it one? True also when that cannot be told."""
    if n in OWN or n in DOMAINS or n in domains or n.startswith(('log.', '.aos')) or n.endswith(('.log', '.sock')):
        return True
    p = os.path.join(I, n)
    try:
        m = os.lstat(p).st_mode
        if stat.S_ISLNK(m) or stat.S_ISREG(m):
            return False
        return not stat.S_ISDIR(m) or any(c in CALLS for c in os.listdir(p))
    except OSError:
        return True


def other_names(p):
    """The paths where another mount shows the folder at the real path p too (the same file system mounted twice, as WSL's
    /mnt/wslg/distro is of /, or a bind mount above p). A mount of only a part of p is not looked for."""
    try:
        with open('/proc/self/mountinfo', encoding='utf-8', errors='surrogateescape') as fh:
            rows = [ln.split(' ') for ln in fh]
    except OSError:
        return []
    plain = lambda s: re.sub(r'\\([0-7]{3})', lambda g: chr(int(g.group(1), 8)), s)
    mounts = [(r[2], plain(r[3]), plain(r[4])) for r in rows if len(r) > 5]      # (device, folder of it that is mounted, where)
    join = lambda a, rel: a if rel == '.' else os.path.join(a, rel)
    at = max((m for m in enumerate(mounts) if under(p, m[1][2])), key=lambda m: (len(m[1][2]), m[0]), default=None)
    if at is None:
        return []
    dev, root, where = at[1]
    inner = join(root, os.path.relpath(p, where))      # p in its file system
    out = []
    for d, r, w in mounts:
        q = join(w, os.path.relpath(inner, r)) if d == dev and under(inner, r) else p
        try:
            if q != p and q not in out and os.path.samestat(os.stat(q), os.stat(p)):      # not: another mount lies over it
                out.append(q)
        except OSError:
            pass
    return out


def _by_list(p, see, hides, listed):
    """What the lists make of p: 'rw' or 'ro' (the deepest entry over it), 'rest' (seen as the rest is) or '' (not given)."""
    if kernnsplace.under_cover(p, hides, [rq for _, _, rq, _ in listed]):
        return ''
    over = [(rq.count('/') if rq != '/' else 0, kind == 'rw') for kind, _, rq, _ in listed if see.above(rq, p)]
    if over:
        return 'rw' if max(over)[1] else 'ro'
    return '' if see.gone(p) else 'rest'


def judge(see, K, rP, rcwd, ro, hides, listed):
    """rcwd: the real cwd, not hidden itself; K: the real endpoint of the kernel; rP: the real instance of the proc; ro: a list
    names just the cwd in "ro"; hides: the real hidden paths; listed: [(kind, written, real, fd)]. -> Given. Nothing is refused: a
    cwd in what makes a kernel's folder an instance was asked for, and is given; only a kernel that is the cwd or lies in it is masked."""
    if see.is_tmp(rcwd) or under(rcwd, rP):
        return Given(ro)
    chain = kernels(K)
    said = hides + [rq for _, _, rq, _ in listed]      # a path of these at the cwd or deeper says what is given of what it holds
    masked = lambda p: under(p, rcwd) and see.above(rcwd, p) and not any(under(q, rcwd) and under(p, q) for q in said)
    covers, tops = [], [i for i in chain if masked(i)]      # innermost first
    dom = os.path.dirname(os.path.dirname(rP))      # the kernel folder by where it really is: X/kernel may be a link out of X
    if not under(dom, chain[0]) and dom != rcwd and masked(dom) and not _by_list(dom, see, hides, listed):
        covers.append(dom)
    for i in chain:
        for a in other_names(i):
            if a == rcwd and masked(a):
                tops.append(a)
            elif masked(a) and not _by_list(a, see, hides, listed):
                covers.append(a)
    near = next((i for i in chain if under(rcwd, i)), None)
    if rcwd not in chain and near and is_own(near, os.path.relpath(rcwd, near).split('/')[0], carried(near)):
        ro = ro or _by_list(rcwd, see, hides, listed) == 'ro'      # a list gives that part, to read only
    got = Given(ro)
    if tops:
        top = tops[-1]      # the outermost: it holds the others
        how = _by_list(top, see, hides, listed)
        if how not in ('rw', 'rest'):
            base = 'ro' if how else 'frame'
            got = Given(ro, top, base, _entries(top, ro, base))
    got.covers = [a for a in covers if not (got.top and under(a, got.top)) and not any(a != b and under(a, b) for b in covers)]
    return got


def _entries(top, ro, base):
    """What of the folder top is not the kernel's: [(path, kind, src)], a link as the same link (with base 'ro' it is there)."""
    try:
        names = sorted(os.listdir(top))
    except OSError:      # it cannot be listed (a box around this kernel hides it): nothing of it to give
        return []
    domains, out = carried(top), []
    for n in names:
        if is_own(top, n, domains):
            continue
        p = os.path.join(top, n)
        try:
            if not os.path.islink(p):
                out.append((p, 'ro' if ro or read_only(top, n) else 'rw', ('try', p)))
            elif base == 'frame':
                out.append((p, 'link', os.readlink(p)))
        except OSError:      # it went away meanwhile
            continue
    out.sort(key=lambda e: e[1] != 'link' and not os.path.isdir(e[0]))      # past the limit the files left over are not given
    return out[:ENTRIES_MAX]
