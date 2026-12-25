# extdomlist.py: ExtBase, the state and the add/rm of one level's ext list (what is carried, taken on or off, registered).
# The ls/add/rm words and the .sock are ExtList's (extdom.py), which builds on this; "Each level manages its own" in aos-spec/base/ext.
import contextlib
import threading

from extdomreg import enlist, names_of, write_meta


class ExtBase:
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
    with no register to write that in (reg: its path, for the message), rm of one carried only by default does nothing.
    An add or rm of a name waits for the add or rm of that name under way (name_locks), then judges."""

    def __init__(self, level, known, items, lock=None, can_add=None, after=None, base=None, fixed=(), meta=None,
                 defaults=None, reg=''):
        self.level, self.known, self.items = level, tuple(known), items
        self.lock = lock or threading.RLock()
        self.on_add, self.on_rm, self.on_rm_locked, self.notes, self.why_fixed = {}, {}, {}, {}, {}
        self.can_add, self.after, self.base, self.fixed = can_add, after, base, tuple(fixed)
        self.meta, self.defaults, self.reg = meta, defaults, reg
        # one a name, held over the whole call: on_add / on_rm run outside self.lock. Taken before self.lock, never while holding it
        self.name_locks = {n: threading.Lock() for n in self.known}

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
        with self.name_locks.get(name) or contextlib.nullcontext():      # no lock: not known, refused at once
            return self._add(name)

    def rm(self, name):
        with self.name_locks.get(name) or contextlib.nullcontext():
            return self._rm(name)

    def _add(self, name):
        """-> (rc, text): 0 taken on now and registered, or carried already; 1 not known here, cannot be taken on while
        running, cannot now, or taking it on failed (nothing registered)."""
        if name in self.names():
            return 0, f'it carries {name} already'
        if name in self.fixed:
            if not self.known:      # "only nothing can" says nothing: say what the level has
                has = ', '.join(self.names()) or 'nothing'
                return 1, f'ext add: {name} cannot be taken on: this level carries {has} and nothing else; nothing done'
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

    def _rm(self, name):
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
