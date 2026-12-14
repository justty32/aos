# tree.py: what the p9ft mount shows -- views of one aos kernel tree (procs under X/kernel/procs), each view keeping only the nodes that fit what --have / --nohave / NAME=IFACE ask for; read from the disk through disk.py, each folder's list kept for a short time (--cache).
"""A view is (name, rule), rule = (have, nohave): a proc is kept when it fits every interface in have and none in nohave
(both empty = every proc). The mount-wide --have / --nohave go into every view; NAME=IFACE adds IFACE to that view's have.
With flat (mounted with just one view P) the mount point itself is P's root node, and the other views and the rule
folders are @-NAME at the top of it (@-NAME is there for any view or rule NAME; only the views other than P are listed).
A proc that is not kept is left out and the procs under it (it may be a kernel) are lifted up to its place ("hoist").
How a proc fits an interface: disk.py (its registration first, then its folders; nothing is called).
Under one node: the kept procs right under it keep their names; a lifted one whose name is taken there becomes
NAME@P (P: the proc it was lifted out of; NAME@P2, NAME@P3 .. when that is taken too). A place already shown higher up
on the way here (a link back up: `kernel add` can make one) is not shown again, and one real place shows once per folder.
A node folder holds its child nodes, plus
    @real  -> the real place (a link; cd there -- from there on it is the real body: what you write there is written)
    @state    a read-only copy of the real X/state when it is there (cat @state: running / stopping; gone = stopped)
    .sock  -> the real X/.sock when it is there (so `aos req . agent say hi` works from inside the node folder)
Each node's list is kept for ttl seconds (0: read every time): a change on the disk shows at most ttl seconds later."""
import os, threading, time

import disk as D
import rules as R

MAXDEPTH = 16          # how deep one folder's list looks down through procs that are left out
META = ('@real', '@state', '.sock')


class Tree:
    def __init__(self, root, views, mnt=None, have=(), nohave=(), ttl=1.0, log=None, flat=None):
        """views: [(name, iface or None)]; have / nohave: the mount-wide --have / --nohave, put into every folder;
        flat: the name of the one view when mounted with one (no top folders). Made before mounting: it takes the real
        paths of root and mnt then."""
        self.disk = D.Disk(mnt, log)
        self.log = log
        self.checked = set()          # interface names looked for already (warn_missing); a rule folder skips them
        self.root = os.path.abspath(root)
        self.rroot = self.disk.real(self.root) or self.root
        self.have, self.nohave = tuple(have), tuple(nohave)
        self.ttl = ttl
        self.flat = flat
        self.views = {}               # name -> (iface or None, rule); order kept; changed by ctl while mounted
        self.lock = threading.Lock()
        self.cache = {}               # (rule, node path) -> (until, info); used by the serving thread only
        for n, i in views:
            self.set_view(n, i)

    def rule(self, have=(), nohave=()):
        return tuple(dict.fromkeys(self.have + tuple(have))), tuple(dict.fromkeys(self.nohave + tuple(nohave)))

    def set_view(self, name, iface):
        with self.lock:
            self.views[name] = (iface, self.rule([iface] if iface else []))

    def drop_view(self, name):
        with self.lock:
            self.views.pop(name, None)

    def list_views(self):
        with self.lock:
            return [(n, v[0]) for n, v in self.views.items()]

    def top_rule(self, name):
        """The rule of a top folder: a declared one, or a folder named as a rule (have=a,b,nohave=c), or None (also
        when it would keep nothing: a name both in have and nohave, counting --have / --nohave)."""
        with self.lock:
            v = self.views.get(name)
        if v is not None:
            return v[1]
        r = R.parse_rule_name(name)
        if r is None:
            return None
        with self.lock:
            new = [i for i in dict.fromkeys(r[0] + r[1]) if i not in self.checked]
        if new:                       # a folder named as a rule: a name in it no proc fits is warned about once
            self.warn_missing(new)
        rule = self.rule(*r)
        return None if set(rule[0]) & set(rule[1]) else rule

    def collect(self, joined, rx, rule, anc, seen, depth):
        """[(name, lifted out of, path, real path, places passed)] of the nodes under the node at rx: first the kept
        procs right under it, then (depth first, by name) the ones lifted up out of the procs left out."""
        here, hidden = [], []
        for n, crx in self.disk.procs(rx):
            if crx in anc or crx in seen:      # a link back up (would go round forever) / shown already in this folder
                continue
            seen.add(crx)
            cj = joined + '/kernel/procs/' + n
            (here if self.disk.keep(crx, rule) else hidden).append((n, cj, crx))
        out = [(n, None, cj, crx, frozenset()) for n, cj, crx in here]
        if depth < MAXDEPTH:
            for n, cj, crx in hidden:
                for m, frm, mj, mrx, via in self.collect(cj, crx, rule, anc | {crx}, seen, depth + 1):
                    out.append((m, frm or n, mj, mrx, via | {crx}))
        return out

    def kids(self, joined, rx, rule, anc):
        """name -> (path, real path, places passed) under one node; names made unique as the module says."""
        out = {}
        found = self.collect(joined, rx, rule, anc, set(), 0)
        for n, frm, cj, crx, via in found:
            if frm is None:
                out[n] = (cj, crx, via)
        for n, frm, cj, crx, via in found:
            if frm is None:
                continue
            name, k = n, 2
            if name in out:
                name = f'{n}@{frm}'
            while name in out:
                name, k = f'{n}@{frm}{k}', k + 1
            out[name] = (cj, crx, via)
        return out

    def info(self, rule, path):
        """(path, real path, places on the way, kids) of the node at path (names under the top folder), or None."""
        now = time.monotonic()
        hit = self.cache.get((rule, path))
        if hit is not None and hit[0] > now:
            return hit[1]
        if not path:
            joined, rx, anc = self.root, self.rroot, frozenset([self.rroot])
        else:
            up = self.info(rule, path[:-1])
            k = None if up is None else up[3].get(path[-1])
            if k is None:
                return None
            joined, rx, via = k
            anc = up[2] | via | {rx}
        got = (joined, rx, anc, self.kids(joined, rx, rule, anc))
        if self.ttl > 0:
            if len(self.cache) > 4096:
                self.cache = {k: v for k, v in self.cache.items() if v[0] > now}
            self.cache[(rule, path)] = (now + self.ttl, got)
        return got

    def node(self, path):
        """info() for a mount path (top folder, n1, n2, ...), or None. With flat: (n1, n2, ...) under the flat view,
        or (@-NAME, n1, ...) under the view or rule NAME."""
        if self.flat is not None:
            if path and path[0].startswith('@-'):
                path = (path[0][2:],) + tuple(path[1:])
            else:
                path = (self.flat,) + tuple(path)
        rule = self.top_rule(path[0]) if path else None
        return None if rule is None else self.info(rule, tuple(path[1:]))

    def meta(self, nd, name):
        joined, rx = nd[0], nd[1]
        if name == '@real':
            return ('link', joined)
        if name == '@state' and self.disk.lexists(rx, 'state'):
            return ('file', os.path.join(rx, 'state'))
        if name == '.sock' and self.disk.lexists(rx, '.sock'):
            return ('link', os.path.join(joined, '.sock'))
        return None

    def entries(self, path):
        """name -> ('dir', None) | ('link', target) | ('file', real path) in the folder at path, or None."""
        if path == () and self.flat is None:
            return {v: ('dir', None) for v, _ in self.list_views()}
        if path and path[-1] in META:
            return None
        nd = self.node(path)
        if nd is None:
            return None
        ents = {n: ('dir', None) for n in nd[3]}
        for m in META:
            e = self.meta(nd, m)
            if e is not None:
                ents[m] = e
        if path == ():                 # flat: the other views at the top, as @-NAME
            ents.update(('@-' + v, ('dir', None)) for v, _ in self.list_views() if v != self.flat)
        return ents

    def lookup(self, path, name):
        """Like entries(path).get(name), but a top folder named as a rule is there without being listed (with flat:
        @-RULE at the top; @-P, P the flat view itself, too)."""
        if path == () and (self.flat is None or name.startswith('@-')):
            return ('dir', None) if self.top_rule(name[2:] if self.flat else name) is not None else None
        if path and path[-1] in META:
            return None
        nd = self.node(path)
        if nd is None:
            return None
        if name in nd[3]:
            return ('dir', None)
        return self.meta(nd, name) if name in META else None

    def read(self, real):
        """The bytes of a file entry (@state), or None when it is gone."""
        b = self.disk.read(real, D.FILE_MAX)
        return None if b is None else b[:D.FILE_MAX]

    def warn_missing(self, names):
        """One log line for the names no proc in the tree fits (most likely a typo); nothing is refused. The names are
        then checked: a folder named as a rule warns only about names not checked before (not on every lookup)."""
        with self.lock:
            self.checked.update(names)
        gone = self.missing(names)
        if gone and self.log:
            self.log(f'warning: no proc under {self.root} fits {",".join(gone)} (yet): a folder keeping only '
                     f'{"it" if len(gone) == 1 else "them"} shows nothing')

    def missing(self, names):
        """The names (interfaces) no proc anywhere under the root fits (for a warning: a typo shows nothing)."""
        left, seen, todo = set(names), {self.rroot}, [(self.rroot, 0)]
        while todo and left:
            rx, depth = todo.pop()
            for _, crx in self.disk.procs(rx):
                if crx in seen:
                    continue
                seen.add(crx)
                left -= {i for i in left if self.disk.fits(crx, i)}
                if depth < 64:
                    todo.append((crx, depth + 1))
        return sorted(left)
