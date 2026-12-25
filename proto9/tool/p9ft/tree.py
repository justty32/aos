# tree.py: what the p9ft mount shows -- views of one aos kernel tree (procs under X/kernel/procs).
# Each view keeps only the nodes that fit what --have / --nohave / NAME=SPEC ask for; read from the disk through disk.py, each folder's list kept for a short time (--cache).
"""A view is (name, rule), rule = (have, nohave): a proc is kept when it fits every interface in have and none in nohave
(both empty = every proc). The mount-wide --have / --nohave go into every view; NAME=SPEC adds SPEC to that view's have.
With flat (mounted with just one view P) the mount point itself is P's root node, and the other views and the rule
folders are @-NAME at the top of it (@-NAME is there for any view or rule NAME; only the views other than P are listed).
A proc that is not kept is left out and the procs under it (it may be a kernel) are lifted up to its place ("hoist").
How a proc fits an interface: disk.py (its registration first, then its folders; nothing is called).
A node registered as "folder" (aos-spec/other/folder: a plain folder for tidying, no program) has the folders right in it as
its child nodes, not X/kernel/procs; all else here holds for it too.
Under one node: the kept procs right under it keep their names; a lifted one whose name is taken there becomes
NAME@P (P: the proc it was lifted out of; NAME@P2, NAME@P3 .. when that is taken too). A place already shown higher up
on the way here (a link back up: `kernel add` can make one) is not shown again, and one real place shows once per folder.
A node folder holds its child nodes, plus
    @real  -> the real place (a link; cd there -- from there on it is the real body: what you write there is written)
    @state    a read-only copy of the real X/state when it is there (cat @state: running / stopping; gone = stopped)
    .sock  -> the real X/.sock when it is there (so `aos req . agent say hi` works from inside the node folder)
and, not listed (found when looked up by name; ls shows what it showed before), so that aos finds what it finds in X:
    .exec  -> the real X/.exec when it is there
    .decl  -> the real X/.decl, its declaration (draft thinking/2026-12/18/call-abi-1218, 06; aos-spec/base/decl), when
              that is a file or a folder (links followed through disk.py; a link to nothing gives none)
    meta.json  a read-only copy of the real X/meta.json when it is a plain file of at most FILE_MAX bytes (served
              whole or not at all)
    N/        one aspect folder (disk.py: N in the "ext" list of an X/meta.json with "ext-original", X/N a
              folder): a small folder holding only N/.exec -> X/N/.exec and N/.sock -> X/N/.sock, each when it is
              there (so `aos exec . eca open`, `aos exec eca open`, `aos req agent status` work from inside the
              node folder). A child node named N wins: then there is no small folder (the aspect is reached
              through @real/N).
The node folder at the top of each view (not a child's) also lists @<last part of srv> (@srv: the root's fixed links)
when <root>/<srv> is a folder: a small folder of links only, @real -> <root>/<srv> and NAME -> <root>/<srv>/NAME.
The links point at X's path as joined from the root (not resolved), as @real does. Each node's list is kept for ttl
seconds (0: read every time), its aspect folders with it: a change on the disk shows at most ttl seconds later."""
import os, threading, time

import disk as D
import rules as R

MAXDEPTH = 16          # how deep one folder's list looks down through procs that are left out
META = ('@real', '@state', '.sock')       # listed in a node folder
HIDDEN = ('.exec', 'meta.json', '.decl')  # found by name only


class Tree:
    def __init__(self, root, views, mnt=None, have=(), nohave=(), ttl=1.0, log=None, flat=None, srv=None):
        """views: [(name, spec_name or None)]; have / nohave: the mount-wide --have / --nohave, put into every folder;
        flat: the name of the one view when mounted with one (no top folders); srv: where the fixed links are, relative to
        a kernel root (None: no @srv folder). Made before mounting: it takes the real
        paths of root and mnt then."""
        self.disk = D.Disk(mnt, log)
        self.log = log
        self.checked = set()          # interface names looked for already (warn_missing); a rule folder skips them
        self.root = os.path.abspath(root)
        # None: given through a p9ft mount (its @real); followed by the OS then, we are not mounted yet
        self.rroot = self.disk.real(self.root) or os.path.realpath(self.root)
        self.have, self.nohave = tuple(have), tuple(nohave)
        self.ttl = ttl
        self.flat = flat
        self.srv = srv
        self.srvname = None if srv is None else '@' + os.path.basename(srv)
        self.views = {}               # name -> (spec_name or None, rule); order kept; changed by ctl while mounted
        self.lock = threading.Lock()
        self.cache = {}               # (rule, node path) -> (until, info); used by the serving thread only
        for n, i in views:
            self.set_view(n, i)

    def rule(self, have=(), nohave=()):
        return tuple(dict.fromkeys(self.have + tuple(have))), tuple(dict.fromkeys(self.nohave + tuple(nohave)))

    def set_view(self, name, spec_name):
        with self.lock:
            self.views[name] = (spec_name, self.rule([spec_name] if spec_name else []))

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
        plain = self.disk.is_folder(rx)
        for n, crx in self.disk.procs(rx, plain):
            if crx in anc or crx in seen:      # a link back up (would go round forever) / shown already in this folder
                continue
            seen.add(crx)
            cj = joined + ('/' if plain else '/kernel/procs/') + n
            (here if self.disk.keep(crx, rule, plain) else hidden).append((n, cj, crx))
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
        """(path, real path, places on the way, kids, slot) of the node at path (names under the top folder), or None.
        slot: a dict kept with the rest, filled when first needed (aspects())."""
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
        got = (joined, rx, anc, self.kids(joined, rx, rule, anc), {})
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
        """The entry of one name in META or HIDDEN in the node folder of nd, or None (not there)."""
        joined, rx = nd[0], nd[1]
        if name == '@real':
            return ('link', joined)
        if name == '@state' and self.disk.lexists(rx, 'state'):
            return ('file', os.path.join(rx, 'state'))
        if name in ('.sock', '.exec') and self.disk.lexists(rx, name):
            return ('link', os.path.join(joined, name))
        if name == '.decl' and self.disk.filedir(rx, name):
            return ('link', os.path.join(joined, name))
        if name == 'meta.json' and self.read(('whole', os.path.join(rx, 'meta.json'))) is not None:
            return ('file', ('whole', os.path.join(rx, 'meta.json')))
        return None

    def aspects(self, nd):
        """name -> {link name: target} for the aspect folders of the node nd that no child node's name takes."""
        slot = nd[4]
        if 'aspects' not in slot:
            slot['aspects'] = {n: {m: os.path.join(nd[0], n, m) for m in has}
                               for n, has in self.disk.aspects(nd[1]).items() if n not in nd[3]}
        return slot['aspects']

    def srv_links(self, nd):
        """{link name: target} for the @srv folder in the node folder of nd, or None (nd is not the root's node, or
        <root>/<srv> is not a folder). Names starting with "." or "@" are left out."""
        if self.srv is None or nd[0] != self.root:
            return None
        slot = nd[4]
        if 'srv' not in slot:
            d = self.disk.real(self.srv, self.rroot)
            links = None
            if d is not None and os.path.isdir(d):
                try:
                    names = sorted(os.listdir(d))
                except OSError:
                    names = []
                base = os.path.join(self.root, self.srv)
                links = {'@real': base}
                links.update((n, os.path.join(base, n)) for n in names if not n.startswith(('.', '@')))
            slot['srv'] = links
        return slot['srv']

    def folder(self, path):
        """('node', info) | ('links', {link name: target}) for the folder at path (not the top of a mount with top
        folders), or None. A folder of links (@srv, an aspect folder) is a name under a node folder that is not a child
        node."""
        if path and path[-1] in META:
            return None
        nd = self.node(path)
        if nd is not None:
            return ('node', nd)
        up = self.node(path[:-1]) if path else None
        if up is None:
            return None
        links = self.srv_links(up) if path[-1] == self.srvname else self.aspects(up).get(path[-1])
        return None if links is None else ('links', links)

    def entries(self, path):
        """name -> ('dir', None) | ('link', target) | ('file', key for read()) in the folder at path, or None."""
        if path == () and self.flat is None:
            return {v: ('dir', None) for v, _ in self.list_views()}
        f = self.folder(path)
        if f is None:
            return None
        if f[0] == 'links':
            return {m: ('link', t) for m, t in f[1].items()}
        nd = f[1]
        ents = {n: ('dir', None) for n in nd[3]}
        for m in META:
            e = self.meta(nd, m)
            if e is not None:
                ents[m] = e
        if self.srv_links(nd) is not None:
            ents[self.srvname] = ('dir', None)
        if path == ():                 # flat: the other views at the top, as @-NAME
            ents.update(('@-' + v, ('dir', None)) for v, _ in self.list_views() if v != self.flat)
        return ents

    def lookup(self, path, name):
        """Like entries(path).get(name), but some names are there without being listed: a top folder named as a rule
        (with flat: @-RULE at the top; @-P, P the flat view itself, too); in a node folder HIDDEN and the aspect
        folders. Order in a node folder: child nodes, then META / HIDDEN, then @srv (root only), then aspect folders."""
        if path == () and (self.flat is None or name.startswith('@-')):
            return ('dir', None) if self.top_rule(name[2:] if self.flat else name) is not None else None
        f = self.folder(path)
        if f is None:
            return None
        if f[0] == 'links':
            t = f[1].get(name)
            return None if t is None else ('link', t)
        nd = f[1]
        if name in nd[3]:
            return ('dir', None)
        if name in META or name in HIDDEN:
            return self.meta(nd, name)
        if name == self.srvname:
            return None if self.srv_links(nd) is None else ('dir', None)
        return ('dir', None) if name in self.aspects(nd) else None

    def read(self, key):
        """The bytes of a file entry, or None when it is gone. key: a real path (@state: at most FILE_MAX bytes of it),
        or ('whole', real path) (meta.json: None when it is over FILE_MAX bytes, never cut short)."""
        if isinstance(key, tuple):
            b = self.disk.read(key[1], D.FILE_MAX)
            return None if b is None or len(b) > D.FILE_MAX else b
        b = self.disk.read(key, D.FILE_MAX)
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
        # seen: with how it was reached; a place linked into a plain folder may fit less there than under its kernel
        left, seen, todo = set(names), {(self.rroot, False), (self.rroot, True)}, [(self.rroot, 0)]
        while todo and left:
            rx, depth = todo.pop()
            plain = self.disk.is_folder(rx)
            for _, crx in self.disk.procs(rx, plain):
                if (crx, plain) in seen:
                    continue
                seen.add((crx, plain))
                left -= {i for i in left if self.disk.fits(crx, i, plain)}
                if depth < 64:
                    todo.append((crx, depth + 1))
        return sorted(left)
