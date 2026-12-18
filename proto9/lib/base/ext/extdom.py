# extdom.py: ext on its own, apart from agents: one level's list of what the level under it carries (ext ls, add, rm, help).
# "ext" in aos-spec/base/ext. Every level may have an ext: X ext (the domains on X side by side: agent, eca, kernel),
# X agent ext (goal, compact, ...), X eca ext (eca-a2a). A source folder's level keeps its meta in meta.json in that level's
# folder unless its own .aosm "meta" points elsewhere; read_ext reads one level's list from a source folder (nothing written
# = none); the running thing keeps its own copy, the register, in a meta.json a level (meta_path, read_meta, carried,
# enlist, write_meta: written after a thing is taken on, never read to tell what is there); ExtList is one level's list
# (what taking one on or off does is the owner's, e.g. the agent makes its kernel part for kernel and stops it again, and
# only what was taken on is registered, only what was taken off unregistered). A list may also carry names by default
# (defaults(), worked out by the owner each time, never written in "ext"): carried unless taken off ("ext-deleted").
# It knows nothing of agents; the plain kernel uses it too.
import errno, json, os, threading

import aoslib as L
from aosmt import aosm_meta

USAGE = ('ext ls | ext add <name> | ext rm <name>   (what the level under it carries; add takes one on now and registers it, '
         'rm takes one off now and registers that)')
HELP = [('ls', 'what this level carries, one a line'), ('add <name>', 'take one on now and register it'),
        ('rm <name>', 'take one off now and register that'), L.HELP_ROW]      # "help" in aos-spec/base/call
DEFAULT = 'meta.json'       # a source folder's level with no "meta" in its .aosm: this file in the level's folder ("What to write in the source folder" in aos-spec/base/ext)


def read_ext(d, level):
    """One level's list from a source folder (d: the folder of that level, e.g. S or S/agent; "What to write in the source folder" in aos-spec/base/ext): (the
    names as written, dropping repeats; warnings). Its meta is d/meta.json unless d/.aosm's "meta" points elsewhere: a
    string, or an object's "." entry (aosmt.aosm_meta: from d, absolute as it is, $AOS_HOME/ replaced). No .aosm, no
    "meta" in it, or an object with no "." is not written: d/meta.json. A .aosm not read as a JSON object: one warning,
    then d/meta.json. A "meta" written wrong (empty, a number, null, $AOS_HOME/ with AOS_HOME unset, ...): one warning,
    none. The meta not there, or no "ext" in it, is none and says nothing (a "meta" pointing at a file not there does
    not fall back to d/meta.json); a meta or a list written wrong is none too, with one warning."""
    ws = []
    a = os.path.join(d, '.aosm')
    try:
        with open(a, encoding='utf-8') as fh:
            m = json.load(fh)
    except FileNotFoundError:
        m = {}
    except (OSError, ValueError) as e:
        m, ws = {}, [f'{a}: cannot read it as JSON ({e}); taking the {level} ext list from {DEFAULT}']
    if not isinstance(m, dict):
        m, ws = {}, [f'{a}: not a JSON object; taking the {level} ext list from {DEFAULT}']
    p, why = aosm_meta(m, d)
    if why:
        return [], [f'{a}: {why}; nothing in the {level} ext list']
    p = p or os.path.join(d, DEFAULT)
    if not os.path.isfile(p):
        return [], ws
    try:
        with open(p, encoding='utf-8') as fh:
            doc = json.load(fh)
    except (OSError, ValueError) as e:
        return [], ws + [f'{p}: cannot read it as JSON ({e}); nothing in the {level} ext list']
    if not isinstance(doc, dict):
        return [], ws + [f'{p}: not a JSON object; nothing in the {level} ext list']
    if 'ext' not in doc:
        return [], ws
    if not isinstance(doc['ext'], list) or not all(isinstance(x, str) for x in doc['ext']):
        return [], ws + [f'{p}: "ext" is not a list of names; nothing in the {level} ext list']
    return names_of(doc['ext']), ws


# ----- the running thing's own copy, the register ("The list in the instance", "The list is a record" in aos-spec/base/ext): one
# meta.json a level, keys "ext" (all it carries now), "ext-original" (what it had on its first start), "ext-added" (taken
# on later), "ext-deleted" (gone since). Written after a thing is taken on; what is there is told by what is there, not
# by this file. Taken off (rm): out of "ext", into "ext-deleted"; "ext-original" and "ext-added" stay as they are.
# Where: X's own list in X/meta.json, a domain's in X/<domain>/meta.json; no .aosm is
# written or read for it ("The list in the instance": the place is fixed).
KEYS = ('ext', 'ext-original', 'ext-added', 'ext-deleted')


def meta_path(root, level):
    return os.path.join(root, 'meta.json') if level == 'X' else os.path.join(root, level, 'meta.json')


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
        return None, [f'{p}: {why}; this run goes on with the source\'s list, and does not write it (fix it and start '
                      'again)']
    return d, []


def carried(doc):
    """What it had when it was last registered, to take on at a start: its "ext" (a hand edit of it counts as it is);
    with no "ext", ext-original + ext-added, less ext-deleted."""
    if isinstance(doc.get('ext'), list):
        return names_of(doc['ext'])
    gone = names_of(doc.get('ext-deleted'))
    return [n for n in names_of(names_of(doc.get('ext-original')) + names_of(doc.get('ext-added'))) if n not in gone]


def first_doc(names):
    """The register of a level's first start: what it carries is what it had at first."""
    return {'ext': list(names), 'ext-original': list(names)}


def enlist(doc, names):
    """Register `names` (what it carries now) in doc, in place: "ext" = names; one new to it goes into "ext-added" (out
    of "ext-deleted"), one gone into "ext-deleted", so the four keys agree (after a hand edit of "ext" too)."""
    doc['ext'] = list(names)
    had = names_of(doc.get('ext-original')) + names_of(doc.get('ext-added'))
    for n in names:
        if n in names_of(doc.get('ext-deleted')):
            doc['ext-deleted'] = [x for x in names_of(doc['ext-deleted']) if x != n]
        if n not in had:
            doc['ext-added'] = names_of(doc.get('ext-added')) + [n]
    for n in had:       # a name taken out of "ext" by hand while stopped counts as gone too
        if n not in names and n not in names_of(doc.get('ext-deleted')):
            doc['ext-deleted'] = names_of(doc.get('ext-deleted')) + [n]


def write_json(p, out, tmpdir=None):
    tmp = os.path.join(tmpdir or os.path.dirname(p), '.' + os.path.basename(p) + '.tmp')
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(out, ensure_ascii=False) + '\n')
    try:
        os.replace(tmp, p)
    except OSError as e:      # shut in by a namespace, X/agent is a mount of its own (kernns.mail_guard): next to it
        os.unlink(tmp)
        if e.errno != errno.EXDEV or not tmpdir:
            raise
        write_json(p, out)


def write_meta(p, doc, tmpdir=None):
    """The level's meta.json (no .aosm: "The list in the instance" in aos-spec/base/ext fixes the place). Only the four keys are ours: what else the
    file has now (another writer's keys) is kept as it is. tmpdir: where the temp file goes (X's in X/agent/, so the top
    of X gets no stray file even for a moment)."""
    d = os.path.dirname(p)
    os.makedirs(d, exist_ok=True)
    cur, _ = read_meta(p)
    out = {k: v for k, v in (cur or {}).items() if k not in KEYS}
    out.update({k: doc[k] for k in KEYS if k in doc})
    write_json(p, out, tmpdir)


def unknown(known, level, names):
    """A warning for each name in a level's list that it does not know (it is not taken on, nor registered)."""
    return [f'"{n}" in the {level} ext list is not known here (known: {", ".join(known) or "none"}); not taken on'
            for n in names if n not in known]


class ExtList:
    """One level's list (the unit; "Each level manages its own" in aos-spec/base/ext: every level may have an ext, and it says what the level
    under it carries): X ext (the domains side by side on X: agent, eca, kernel), X agent ext (goal, compact, ...),
    X eca ext (eca-a2a). level: its name in messages; known: the names that can be taken on; items(): the list of what
    was taken on (changed in place); base(): what is there anyway, not kept in the list (e.g. "agent" for a running
    agent); fixed: names known here that cannot be taken on while running; lock; on_add: {name: fn() -> '' or why it
    could not be taken on}, run before it is registered; can_add(): '' or why nothing can be added now; after(): run after
    every call (e.g. save); meta: (path or None, doc[, tmpdir]) of the register ("The list in the instance"), written once it was taken on.
    Taking off ("Remove now: rm" in aos-spec/base/ext): on_rm: {name: fn() -> '' or why it could not be taken off},
    run outside the lock before it is unregistered (one that takes long, e.g. a kernel putting its procs to sleep);
    on_rm_locked: the same, run under the lock together with unregistering it (nothing can come in between); notes:
    {name: fn() -> '' or one more line said once it was taken off (who still needs it)}; why_fixed: {name: why it cannot
    be taken off}, for the fixed and base names (the owner fills it; nothing here knows what they are). defaults(): the
    names it carries by default now (the owner's to work out), listed and taken off like the others but never put in
    "ext": rm registers one in "ext-deleted", and it stays off until add takes it on (then it is in "ext" as any other);
    with no register to write that in (reg: its path, for the message), rm of one carried only by default does nothing."""

    def __init__(self, level, known, items, lock=None, can_add=None, after=None, base=None, fixed=(), meta=None,
                 defaults=None, reg=''):
        self.level, self.known, self.items = level, tuple(known), items
        self.lock = lock or threading.RLock()
        self.on_add, self.on_rm, self.on_rm_locked, self.notes, self.why_fixed = {}, {}, {}, {}, {}
        self.can_add, self.after, self.base, self.fixed = can_add, after, base, tuple(fixed)
        self.meta, self.defaults, self.reg = meta, defaults, reg

    def kept(self):
        """What the list itself holds (base, then items): what the register's "ext" says."""
        with self.lock:
            b = list(self.base()) if self.base else []
            return b + [n for n in self.items() if n not in b]

    def by_default(self):
        """The defaults it carries now: not in the list itself, not taken off (the register's "ext-deleted")."""
        with self.lock:
            doc = self.meta[1] if self.meta else None
            gone = names_of(doc.get('ext-deleted')) if isinstance(doc, dict) else []
            k = self.kept()
            return [n for n in (self.defaults() if self.defaults else []) if n not in gone and n not in k]

    def names(self):
        with self.lock:
            return self.kept() + self.by_default()

    def add(self, name):
        """-> (rc, text): 0 taken on now and registered, or carried already; 1 not known here, cannot be taken on while
        running, cannot now, or taking it on failed (nothing registered)."""
        if name in self.names():
            return 0, f'it carries {name} already'
        if name in self.fixed:
            return 1, f'ext add: {name} cannot be taken on while running (only {", ".join(self.known) or "nothing"} can); nothing done'
        if name not in self.known:
            return 1, (f'ext add: "{name}" is not known at this level ({self.level}; known: '
                       f'{", ".join(self.known + self.fixed) or "none"}); nothing done')
        with self.lock:
            why = self.can_add() if self.can_add else ''
        if not why and self.on_add.get(name):
            why = self.on_add[name]()       # take it on first ("The list is a record" in aos-spec/base/ext: registered only once it is there)
        if why:
            return 1, f'ext add: {why}; nothing registered'
        with self.lock:
            if name not in self.items():
                self.items().append(name)
            if self.meta:
                p, doc = self.meta[:2]
                enlist(doc, self.kept())
                if p:
                    write_meta(p, doc, *self.meta[2:])
        return 0, f'carries {name} now'

    def rm(self, name):
        """-> (rc, text): 0 taken off now and unregistered (into "ext-deleted"), or not carried; 1 cannot be taken off (a
        fixed or base name), not known here, cannot now (stopping), or taking it off failed (nothing changed). Taken off
        first, unregistered only once it is off ("Remove now: rm", "The list is a record" in aos-spec/base/ext); the source folder is not written."""
        with self.lock:
            base = list(self.base()) if self.base else []
        if name in self.fixed or name in base:
            why = self.why_fixed.get(name) or 'it is there anyway at this level'
            return 1, f'ext rm: {name} cannot be taken off ({why}); nothing done'
        if name not in self.known:
            return 1, (f'ext rm: "{name}" is not known at this level ({self.level}; known: '
                       f'{", ".join(self.known + self.fixed) or "none"}); nothing done')
        with self.lock:
            if name not in self.items() and name not in self.by_default():
                return 0, f'it does not carry {name}'
            if name not in self.items() and not (self.meta and self.meta[0]):      # off by default only if registered
                return 1, (f'ext rm: {name} is carried by default and taking it off cannot be registered: '
                           f'{self.reg or "its register"} cannot be read or written (fix it, then call again); nothing changed')
            why = self.can_add() if self.can_add else ''
        if not why and self.on_rm.get(name):
            why = self.on_rm[name]()        # take it off first ("The list is a record", the other way round)
        if why:
            return 1, f'ext rm: {why}; nothing changed'
        with self.lock:
            if self.on_rm_locked.get(name) and name in self.items():
                why = self.on_rm_locked[name]()
                if why:
                    return 1, f'ext rm: {why}; nothing changed'
            if name in self.items():
                self.items().remove(name)
            if self.meta:
                p, doc = self.meta[:2]
                enlist(doc, self.kept())
                if name not in names_of(doc.get('ext-deleted')):     # one put into "ext" by hand, or carried by default
                    doc['ext-deleted'] = names_of(doc.get('ext-deleted')) + [name]
                if p:
                    write_meta(p, doc, *self.meta[2:])
        note = self.notes[name]() if self.notes.get(name) else ''
        return 0, f'took off {name}' + (f'\n{note}' if note else '')

    def call(self, argv, out):
        """ls | add <name> | rm <name> (argv after "ext")."""
        try:
            if argv == ['ls']:
                out.write(''.join(n + '\n' for n in self.names()))
                return 0
            rc = L.help_at(argv, HELP, out, 'ext')      # "help" in aos-spec/base/call
            if rc is not None:
                return rc
            if len(argv) == 2 and argv[0] in ('add', 'rm'):
                rc, text = (self.add if argv[0] == 'add' else self.rm)(argv[1])
                out.write(L.err_text(text) if rc else text + '\n')
                return rc
            raise L.UsageError(f'usage: {self.level + " " if self.level != "X" else ""}{USAGE}')
        finally:
            if self.after:
                self.after()

    def serve(self, root, name):
        """root/ext/.sock (argv after "ext"), so "X/ext ls" is a cut too ("Each level manages its own" in aos-spec/base/ext). -> the server."""
        d = os.path.join(root, 'ext')
        os.makedirs(d, exist_ok=True)
        return L.serve(os.path.join(d, '.sock'), lambda argv, stdin, out: self.call(argv, out), name)
