# tree.py: what the p9ft mount shows -- views of one aos kernel tree (procs under X/kernel/procs), each view keeping only the nodes that fit what --have / --nohave / NAME=IFACE ask for; read fresh from the disk on every call, files only.
"""A view is (name, rule), rule = (have, nohave): a proc is kept when it fits every interface in have and none in nohave
(both empty = every proc). The mount-wide --have / --nohave go into every view; NAME=IFACE adds IFACE to that view's have.
A proc that is not kept is left out and the procs under it (it may be a kernel) are lifted up to its place ("hoist").
Fits, judged by reading the folder only (nothing is called, nothing connected to):
    kernel: X/kernel/procs is a folder (kernel rule 14: X/kernel/procs/<id> is each proc's runtime body)
    other name N (agent, eca, llm, ...): X/N is a folder (base call rule 9: a domain's calls live in X/<domain>/)
A node folder holds its child nodes, plus
    @real  -> the real place (absolute; cd there)
    @state -> the real X/state when it is there (cat @state: running / stopping; gone = stopped)
    .sock  -> the real X/.sock when it is there (so `aoscall . agent say hi` works from inside the node folder)"""
import os, re, threading

MAXDEPTH = 16          # how deep a view looks (also stops loops made by `kernel add` links)
META = ('@real', '@state')


def fits(real, iface):
    if iface is None:
        return True
    if iface == 'kernel':
        return os.path.isdir(os.path.join(real, 'kernel', 'procs'))
    return os.path.isdir(os.path.join(real, iface))


def keep(real, rule):
    have, nohave = rule
    return all(fits(real, i) for i in have) and not any(fits(real, i) for i in nohave)


def procs(real):
    """The proc ids under the kernel at real (sorted), [] when it is not a kernel or cannot be read."""
    d = os.path.join(real, 'kernel', 'procs')
    try:
        names = os.listdir(d)
    except OSError:
        return []
    return sorted(n for n in names if not n.startswith('.') and not n.startswith('@'))


class Tree:
    def __init__(self, root, views, mnt=None, have=(), nohave=()):
        """views: [(name, iface or None)]; have / nohave: the mount-wide --have / --nohave, put into every folder."""
        self.root = os.path.abspath(root)
        self.have, self.nohave = tuple(have), tuple(nohave)
        self.views = {}               # name -> (iface or None, rule); order kept; changed by ctl while mounted
        self.lock = threading.Lock()
        for n, i in views:
            self.set_view(n, i)
        self.mnt = os.path.realpath(mnt) if mnt else None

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
        """The rule of a top folder: a declared one, or a folder named as a rule (have=a,b+nohave=c), or None."""
        with self.lock:
            v = self.views.get(name)
        if v is not None:
            return v[1]
        r = parse_rule_name(name)
        return None if r is None else self.rule(*r)

    def inside_mount(self, real):
        """A real path that leads back into our own mount would make us wait on ourselves: treat it as not there."""
        if not self.mnt:
            return False
        try:
            r = os.path.realpath(real)
        except OSError:
            return True
        return r == self.mnt or r.startswith(self.mnt + '/')

    def children(self, real, rule, depth=0, seen=None):
        """name -> real path of the nodes shown under the node at real, in a view with this rule."""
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
            if keep(c, rule):
                out[self.unique(out, n, os.path.basename(real))] = c
            else:                               # hoist: what fits under it takes its place
                for m, r in self.children(c, rule, depth + 1, seen).items():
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
        """(real, rule) for a node path (view, n1, n2, ...), or None."""
        rule = self.top_rule(path[0]) if path else None
        if rule is None:
            return None
        real = self.root
        for n in path[1:]:
            real = self.children(real, rule).get(n)
            if real is None:
                return None
        return real, rule

    def entries(self, path):
        if path == ():
            return {v: ('dir', None) for v, _ in self.list_views()}
        if path[-1] in META or path[-1] == '.sock':
            return None
        nd = self.node(path)
        if nd is None:
            return None
        real, rule = nd
        ents = {n: ('dir', None) for n in self.children(real, rule)}
        ents['@real'] = ('link', real)
        if os.path.lexists(os.path.join(real, 'state')):
            ents['@state'] = ('link', os.path.join(real, 'state'))
        if os.path.lexists(os.path.join(real, '.sock')):
            ents['.sock'] = ('link', os.path.join(real, '.sock'))
        return ents


    def lookup(self, path, name):
        """Like entries(path).get(name), but a top folder named as a rule is there without being listed."""
        if path == () and self.top_rule(name) is not None:
            return ('dir', None)
        ents = self.entries(path)
        return None if ents is None else ents.get(name)


def parse_rule_name(name):
    """A top folder named as a rule (user paragraph 330): "have=a,b", "nohave=q", "have=a,c;nohave=b" (";" needs quotes
    in a shell) and the same without quotes "have=a,c,nohave=b": split on ";" and ",", a word with "=" starts a group,
    one without goes on the group before. Either order, each key at most once. Returns (have, nohave) lists, or None
    when the name is not such a rule (then it is simply not there: No such file or directory)."""
    groups = {}
    key = None
    for word in name.replace(';', ',').split(','):
        k, eq, v = word.partition('=')
        if eq:
            if k not in ('have', 'nohave') or k in groups:
                return None
            key, groups[k] = k, []
        elif key is None:
            return None
        else:
            v = word
        if not iface_ok(v):
            return None
        groups[key].append(v)
    if not groups:
        return None
    return groups.get('have', []), groups.get('nohave', [])


def plain(x):
    return bool(x) and '/' not in x and '=' not in x and ',' not in x and x not in ('.', '..') and not x.startswith(('@', '.'))


def iface_ok(x):
    """An interface name is a domain name (or kernel): letters, digits, "_", "-" (no "+": one interface per --view item)."""
    return bool(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_-]*', x))


def parse_ifaces(opt, s):
    """--have / --nohave value: "a,b,c" -> ['a', 'b', 'c'] (plain names). Raises ValueError."""
    out = s.split(',')
    for x in out:
        if not iface_ok(x):
            raise ValueError(f'{opt}: bad interface name "{x}" in "{s}": want plain names split by commas, e.g. {opt} agent,kernel')
    return out


def parse_views(s):
    """--view value: "p1,p2,p3=x" -> [('p1', None), ('p2', None), ('p3', 'x')]. Raises ValueError."""
    out = []
    for item in s.split(','):
        name, eq, iface = item.partition('=')
        if not plain(name) or (eq and not iface_ok(iface)):
            raise ValueError(f'--view: bad item "{item}" in "{s}": want NAME or NAME=IFACE split by commas '
                             f'(plain names, one interface each), e.g. --view normals,agents=agent')
        out.append((name, iface or None))
    return out
