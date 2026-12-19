# aosdeclload.py: X's declaration loaded (Decl): find X's .decl, flatten its file or each file of its folder and merge them; a tool folder's tooldef.json; a .json file as one.
# decl.md (".decl", "File or folder", "Who writes declarations") and decl-detail.md; includes in each file are expanded
# by aosdeclflat. Each entry kept carries the declaration it was written in; what is written wrong is one line each in
# Decl.problems (the caller says them). What the lookups (which entry answers, help lines) do with it: aosdecl.
import os

import aosdeclread
import aosmt
from aosdeclfields import bad_field
from aosdeclflat import flatten_file, same

TOOLDEF = 'tooldef.json'


class Decl:
    """X's declaration: where (the .decl found, the tooldef.json of a tool folder, or the .json file given), entries
    {key: (fields, the declaration it was written in)}, problems [one English line each]; and, as data:
    claims [{'address': as printed, 'at': words or '', 'where': the declaration reached or None, 'by': who includes}],
    in the order met, each (address, at) once; unresolved [{'address', 'at', 'by', 'why'}] (a loop too);
    clashes [{'key', 'from': [declarations that disagree], 'in': where they met, 'at': the words 'in' is mounted under}],
    each a key that gives nothing (the key in the words of 'in')."""

    def __init__(self, where):
        self.where = where
        self.entries = {}
        self.problems = []
        self.claims = []
        self.unresolved = []
        self.clashes = []


def find(x, env):
    """X's .decl (".decl" and its details): the places of a metatable named decl (the meta "mapping" ".decl" first, then
    the AOS_MTPP prefixes); the first that is a file or a folder, links followed, a dangling one skipped. Only a folder
    has one. -> the path, or None."""
    if not os.path.isdir(x):
        return None
    return next((f for f in aosmt.candidates(x, 'decl', env) if os.path.isfile(f) or os.path.isdir(f)), None)


def tool_entry(x):
    """A tool folder (tooldef.json, no .decl): one "exec" entry from its tooldef ("Who writes a declaration", details).
    -> Decl, or None when x has no tooldef.json."""
    f = os.path.join(x, TOOLDEF)
    if not os.path.isfile(f):
        return None
    d = Decl(f)
    try:
        t = aosmt.json_file(f)
    except (OSError, ValueError) as e:
        d.problems.append('%s: cannot be read as JSON (%s); nothing declared' % (f, ' '.join(str(e).split())))
        return d
    if not isinstance(t, dict):
        d.problems.append('%s: not a JSON object; nothing declared' % f)
        return d
    e = {}
    for src, dst in (('name', 'name'), ('description', 'help')):
        if src in t:
            e[dst] = t[src]
    if 'inputSchema' in t:
        e['stdin'] = {'type': 'json', 'schema': t['inputSchema']}
    b = bad_field(e)
    if b is None:
        d.entries['exec'] = (e, f)
    else:
        d.problems.append('%s: the entry "exec" made from it is not declared (its "%s" is not as the spec writes it)' % (f, b))
    return d


def merge(d, files, env):
    """Each file flattened, then the same key from two files: equal entries count once; unequal, neither counts (a line
    naming the files)."""
    seen = {}
    for f in files:
        for k, e in flatten_file(f, env, d).items():
            seen.setdefault(k, []).append((e, f))
    for k, got in seen.items():
        if all(same(got[0][0][0], g[0][0]) for g in got[1:]):
            d.entries[k] = got[0][0]
        else:
            fs = [f for _, f in got]
            d.problems.append('the key "%s" is declared in %s; it is not declared' % (k, ' and '.join(fs)))
            d.clashes.append({'key': k, 'from': fs, 'in': d.where, 'at': ''})


def load(x, env):
    """X's declaration -> Decl, or None: X declares nothing at all (no .decl, not a tool folder, not a folder).
    An empty .decl folder is a Decl with no entries."""
    p = find(x, env)
    if p is None:
        return tool_entry(x) if os.path.isdir(x) else None
    d = Decl(p)
    try:
        files = aosdeclread.folder_files(p) if os.path.isdir(p) else [p]
    except OSError as e:
        d.problems.append('%s: the folder cannot be listed (%s); nothing of it is declared' % (p, e.strerror or e))
        files = []
    merge(d, files, env)
    return d


def load_file(f, env):
    """A regular file whose name ends in .json (an interface file), read as one declaration -> Decl."""
    d = Decl(f)
    merge(d, [f], env)
    return d
