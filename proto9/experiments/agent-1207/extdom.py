# extdom.py: ext on its own, apart from agents (user 12-09 paragraphs 299, 309-314) -- every level may have an ext that says what the level under it carries: X ext (the domains on X side by side: agent, eca, kernel), X agent ext (goal, compact, ...), X eca ext (eca-a2a). read_ext reads one level's list from a source folder (S/.aosm points a key at a meta: "meta" for X's own, "agent", "eca"; its "ext" lists them; nothing written = none); the running thing keeps its own copy in a meta.json a level (meta_path, read_meta, carried, write_meta); ExtList is one level's list (the unit: ext ls, ext add <name>; what taking one on does is registered by the owner, e.g. the agent makes its kernel part for kernel). It knows nothing of agents; the plain kernel uses it too.
import json, os, threading

import aoslib as L

USAGE = 'ext ls | ext add <name>   (what the level under it carries; add takes one on now and keeps it)'


def read_ext(S, domain):
    """S/.aosm -> the meta of `domain` -> its "ext": (the names as written, dropping repeats; warnings). Nothing there
    (no .aosm, not JSON, no key, the meta not there, no "ext") is none and says nothing; a meta or a list written wrong
    is none too, with one warning."""
    try:
        with open(os.path.join(S, '.aosm'), encoding='utf-8') as fh:
            m = json.load(fh)
    except (OSError, ValueError):
        return [], []
    if not isinstance(m, dict) or domain not in m:
        return [], []
    rel = m[domain]
    if not isinstance(rel, str) or not rel:
        return [], [f'{S}/.aosm: "{domain}" is not a path to a meta file; no {domain} extensions carried']
    p = os.path.normpath(rel if os.path.isabs(rel) else os.path.join(S, rel))
    if not os.path.isfile(p):
        return [], []
    try:
        with open(p, encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError) as e:
        return [], [f'{p}: cannot read it as JSON ({e}); no {domain} extensions carried']
    if not isinstance(d, dict):
        return [], [f'{p}: not a JSON object; no {domain} extensions carried']
    if 'ext' not in d:
        return [], []
    ext = d['ext']
    if not isinstance(ext, list) or not all(isinstance(x, str) for x in ext):
        return [], [f'{p}: "ext" is not a list of names; no {domain} extensions carried']
    out = []
    for x in ext:
        if x not in out:
            out.append(x)
    return out, []


# ----- the running thing's own copy (ext-common 0.2.0 rule 6; user 12-09 paragraphs 321-323): one meta.json a level,
# keys "ext" (what it had at first: copied from the source on the first start), "ext-added" (taken on later by add),
# "ext-deleted" (taken away: read and counted, nothing writes it yet -- there is no rm). Where (ours): X's own list in
# X/ext/meta.json (the top of X keeps proc entries only, base call rule 9), a domain's in X/<domain>/meta.json.
PLACE = {'X': 'ext', 'agent': 'agent', 'eca': 'eca'}


def meta_path(root, level):
    return os.path.join(root, PLACE[level], 'meta.json')


def names_of(v):
    """The names in a list as written, dropping repeats and what is not a name; not a list: none."""
    out = []
    for x in v if isinstance(v, list) else ():
        if isinstance(x, str) and x not in out:
            out.append(x)
    return out


def read_meta(p):
    """-> (the doc, or None: not there or written wrong; warnings: one when written wrong)."""
    try:
        with open(p, encoding='utf-8') as fh:
            d = json.load(fh)
    except FileNotFoundError:
        return None, []
    except (OSError, ValueError) as e:
        d, why = None, f'cannot read it as JSON ({e})'
    else:
        why = '' if isinstance(d, dict) else 'not a JSON object'
    if why:
        return None, [f'{p}: {why}; this run goes on with the list it would have had without it, and does not write '
                      'it (fix it and start again)']
    return d, []


def carried(doc):
    """What it carries now: ext + ext-added, less ext-deleted."""
    gone = names_of(doc.get('ext-deleted'))
    return [n for n in names_of(names_of(doc.get('ext')) + names_of(doc.get('ext-added'))) if n not in gone]


def write_meta(p, doc):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = os.path.join(os.path.dirname(p), '.meta.json.tmp')
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False) + '\n')
    os.replace(tmp, p)


def unknown(known, level, names):
    """A warning for each name in a level's list that it does not know (it is left out; the thing starts anyway)."""
    return [f'"{n}" in the {level} ext list is not known here (known: {", ".join(known) or "none"}); left out'
            for n in names if n not in known]


class ExtList:
    """One level's list (the unit; user 12-09 paragraphs 313, 314: every level may have an ext, and it says what the level
    under it carries): X ext (the domains side by side on X: agent, eca, kernel), X agent ext (goal, compact, ...),
    X eca ext (eca-a2a). level: its name in messages; known: the names that can be taken on; items(): the list kept
    (changed in place); base(): names it has anyway, not kept in the list (e.g. "agent" for a running agent); fixed:
    names known here that cannot be taken on while running; lock; on_add: {name: fn()} run after an add (outside the
    lock); can_add(): '' or why nothing can be added now; after(): run after every call (e.g. save); meta: (path or
    None, doc) of the thing's own copy (rule 6), an add goes into its "ext-added" and is written at once."""

    def __init__(self, level, known, items, lock=None, can_add=None, after=None, base=None, fixed=(), meta=None):
        self.level, self.known, self.items = level, tuple(known), items
        self.lock = lock or threading.RLock()
        self.on_add = {}
        self.can_add, self.after, self.base, self.fixed = can_add, after, base, tuple(fixed)
        self.meta = meta

    def names(self):
        with self.lock:
            b = list(self.base()) if self.base else []
            return b + [n for n in self.items() if n not in b]

    def ls_text(self):
        """One name a line; a name not known at this level gets TAB not-known after it."""
        ok = self.known + self.fixed + tuple(self.base() if self.base else ())
        return ''.join(n + ('' if n in ok else '\tnot-known') + '\n' for n in self.names())

    def add(self, name):
        """-> (rc, text): 0 taken on now, or carried already; 1 not known here, cannot be taken on while running, or
        cannot now (nothing done)."""
        if name in self.names():
            return 0, f'it carries {name} already'
        if name in self.fixed:
            return 1, f'ext add: {name} cannot be taken on while running (only {", ".join(self.known) or "nothing"} can); nothing done'
        if name not in self.known:
            return 1, (f'ext add: "{name}" is not known at this level ({self.level}; known: '
                       f'{", ".join(self.known + self.fixed) or "none"}); nothing done')
        with self.lock:
            why = self.can_add() if self.can_add else ''
            if why:
                return 1, f'ext add: {why}; nothing done'
            self.items().append(name)
            if self.meta:
                p, doc = self.meta
                if name in names_of(doc.get('ext-deleted')):
                    doc['ext-deleted'] = [n for n in names_of(doc['ext-deleted']) if n != name]
                if name not in carried(doc):
                    doc['ext-added'] = names_of(doc.get('ext-added')) + [name]
                if p:
                    write_meta(p, doc)
        fn = self.on_add.get(name)
        if fn:
            fn()
        return 0, f'carries {name} now'

    def call(self, argv, out):
        """ls | add <name> (argv after "ext")."""
        try:
            if argv == ['ls']:
                out.write(self.ls_text())
                return 0
            if len(argv) == 2 and argv[0] == 'add':
                rc, text = self.add(argv[1])
                out.write(L.err_text(text) if rc else text + '\n')
                return rc
            raise L.UsageError(f'usage: {self.level + " " if self.level != "X" else ""}{USAGE}')
        finally:
            if self.after:
                self.after()

    def serve(self, root, name):
        """root/ext/.sock (argv after "ext"), so "X/ext ls" is a cut too (base call rule 4). -> the server."""
        d = os.path.join(root, 'ext')
        os.makedirs(d, exist_ok=True)
        return L.serve(os.path.join(d, '.sock'), lambda argv, stdin, out: self.call(argv, out), name)
