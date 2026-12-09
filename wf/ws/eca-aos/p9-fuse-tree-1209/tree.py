# tree.py: what the p9ft mount shows -- views of one aos kernel tree (procs under X/kernel/procs), each view optionally keeping only the nodes that fit one interface; read fresh from the disk on every call, files only.
"""A view is (name, iface): iface None = every proc; iface 'agent' = only the procs that fit the agent interface, a
proc that does not fit is left out and the procs under it (it may be a kernel) are lifted up to its place ("hoist").
Fits, judged by reading the folder only (nothing is called, nothing connected to):
    kernel: X/kernel/procs is a folder (kernel rule 14: X/kernel/procs/<id> is each proc's runtime body)
    other name N (agent, eca, llm, ...): X/N is a folder (base call rule 9: a domain's calls live in X/<domain>/)
A node folder holds its child nodes, plus
    @real  -> the real place (absolute; cd there)
    @state -> the real X/state when it is there (cat @state: running / stopping; gone = stopped)
    .sock  -> the real X/.sock when it is there (so `aoscall . agent say hi` works from inside the node folder)"""
import os

MAXDEPTH = 16          # how deep a view looks (also stops loops made by `kernel add` links)
META = ('@real', '@state')


def fits(real, iface):
    if iface is None:
        return True
    if iface == 'kernel':
        return os.path.isdir(os.path.join(real, 'kernel', 'procs'))
    return os.path.isdir(os.path.join(real, iface))


def procs(real):
    """The proc ids under the kernel at real (sorted), [] when it is not a kernel or cannot be read."""
    d = os.path.join(real, 'kernel', 'procs')
    try:
        names = os.listdir(d)
    except OSError:
        return []
    return sorted(n for n in names if not n.startswith('.') and not n.startswith('@'))


class Tree:
    def __init__(self, root, views, mnt=None):
        self.root = os.path.abspath(root)
        self.views = dict(views)      # name -> iface or None (order kept)
        self.mnt = os.path.realpath(mnt) if mnt else None

    def inside_mount(self, real):
        """A real path that leads back into our own mount would make us wait on ourselves: treat it as not there."""
        if not self.mnt:
            return False
        try:
            r = os.path.realpath(real)
        except OSError:
            return True
        return r == self.mnt or r.startswith(self.mnt + '/')

    def children(self, real, iface, depth=0, seen=None):
        """name -> real path of the nodes shown under the node at real, in a view keeping iface."""
        out = {}
        if depth > MAXDEPTH:
            return out
        seen = set() if seen is None else seen
        for n in procs(real):
            c = os.path.join(real, 'kernel', 'procs', n)
            if self.inside_mount(c):
                continue
            key = os.path.realpath(c)
            if key in seen:
                continue
            seen.add(key)
            if fits(c, iface):
                out[self.unique(out, n, os.path.basename(real))] = c
            else:                               # hoist: what fits under it takes its place
                for m, r in self.children(c, iface, depth + 1, seen).items():
                    out[self.unique(out, m, n)] = r
        return out

    @staticmethod
    def unique(out, name, parent):
        if name not in out:
            return name
        k, cand = 2, f'{name}@{parent}'
        while cand in out:
            cand, k = f'{name}@{parent}{k}', k + 1
        return cand

    def node(self, path):
        """(real, iface) for a node path (view, n1, n2, ...), or None."""
        if not path or path[0] not in self.views:
            return None
        iface, real = self.views[path[0]], self.root
        for n in path[1:]:
            real = self.children(real, iface).get(n)
            if real is None:
                return None
        return real, iface

    def entries(self, path):
        if path == ():
            return {v: ('dir', None) for v in self.views}
        if path[-1] in META or path[-1] == '.sock':
            return None
        nd = self.node(path)
        if nd is None:
            return None
        real, iface = nd
        ents = {n: ('dir', None) for n in self.children(real, iface)}
        ents['@real'] = ('link', real)
        if os.path.lexists(os.path.join(real, 'state')):
            ents['@state'] = ('link', os.path.join(real, 'state'))
        if os.path.lexists(os.path.join(real, '.sock')):
            ents['.sock'] = ('link', os.path.join(real, '.sock'))
        return ents


def parse_view(s):
    """"NAME" (every proc) or "NAME=IFACE" (only procs fitting IFACE). Returns (name, iface) or raises ValueError."""
    name, _, iface = s.partition('=')
    ok = lambda x: x and '/' not in x and x not in ('.', '..') and not x.startswith(('@', '.'))
    if not ok(name) or ('=' in s and not ok(iface)):
        raise ValueError(f'bad view "{s}": want NAME or NAME=IFACE (plain names, e.g. agents=agent)')
    return name, (iface or None)
