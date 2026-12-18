# aosdecl.py: reading X's declaration ("decl" in aos-spec/base): find .decl, read the file or the folder, check, merge, which entry answers; never calls or runs X.
# decl.md (".decl", "File or folder", "One declaration", "The keys of a declaration", "Which entry answers", "Not saying
# a side"), decl-fields.md (the fields, an argument, stdin and stdout) and decl-detail.md (what is written wrong). Each
# entry kept carries the file it came from; what is written wrong is one line each in Decl.problems (the caller says them).
import numbers
import os

import aosmt

VERSION = 1                       # the "decl" this reader knows
SIDES = ('exec', 'req')
ARG_TYPES = ('string', 'integer', 'number', 'bool', 'path', 'json')
IN_TYPES = ('text', 'json', 'bytes')
OUT_TYPES = IN_TYPES + ('lines', 'none')
TOOLDEF = 'tooldef.json'


class Decl:
    """X's declaration: where (the .decl found, or the tooldef.json of a tool folder), entries {key: (fields, file)},
    problems [one English line each]."""

    def __init__(self, where):
        self.where = where
        self.entries = {}
        self.problems = []


def is_cost(v):
    """One cost ("One cost" in aos-spec/base/cost): a number, [low, high] with low not above high, null, a string, or an object of costs."""
    if isinstance(v, bool):
        return False
    if v is None or isinstance(v, (numbers.Real, str)):
        return True
    if isinstance(v, list):
        return len(v) == 2 and all(isinstance(n, numbers.Real) and not isinstance(n, bool) for n in v) and v[0] <= v[1]
    return isinstance(v, dict) and all(is_cost(c) for c in v.values())


def find(x, env):
    """X's .decl (".decl" and its details): the places of a metatable named decl (the meta "mapping" ".decl" first, then
    the AOS_MTPP prefixes); the first that is a file or a folder, links followed, a dangling one skipped. Only a folder
    has one. -> the path, or None."""
    if not os.path.isdir(x):
        return None
    return next((f for f in aosmt.candidates(x, 'decl', env) if os.path.isfile(f) or os.path.isdir(f)), None)


# ---- the fields (decl-fields.md; "The fields of a call" in decl-detail.md): a value not as written there -> the entry is not declared ----

def _str(v):
    return isinstance(v, str)


def _bool(v):
    return isinstance(v, bool)


def _strs(v):
    return isinstance(v, list) and all(isinstance(s, str) for s in v)


def _schema(v):
    return isinstance(v, (dict, bool))


def _fields(v, checks):
    """None when every known field of the object v has a value its check takes, else the first field that does not."""
    if not isinstance(v, dict):
        return '(not an object)'
    return next((k for k, ok in checks.items() if k in v and not ok(v[k])), None)


ARG = {'name': _str, 'flag': _str, 'type': lambda v: v in ARG_TYPES, 'required': _bool, 'many': _bool,
       'enum': lambda v: isinstance(v, list), 'value': lambda v: v == 'optional', 'dashdash': _bool,
       'help': _str, 'usage': _str}
STDIN = {'type': lambda v: v in IN_TYPES, 'schema': _schema, 'required': _bool, 'help': _str}
STDOUT = {'type': lambda v: v in OUT_TYPES, 'schema': _schema, 'last': _str, 'help': _str}


def _args(v):
    return isinstance(v, list) and all(_fields(a, ARG) is None for a in v)


def _exit(v):
    return isinstance(v, dict) and all(k.isdigit() and isinstance(s, str) for k, s in v.items())


FIELDS = {'help': _str, 'usage': _str, 'args': _args, 'stdin': lambda v: v is None or _fields(v, STDIN) is None,
          'stdout': lambda v: _fields(v, STDOUT) is None, 'exit': _exit, 'changes': _bool, 'needs': _strs,
          'cost': is_cost, 'example': _str, 'spec': _str, 'name': _str}


def bad_field(v):
    """None when the entry v is as decl-fields.md writes it; else which field is not ('(not an object)' for v itself)."""
    return _fields(v, FIELDS)


def is_key(k):
    """A key this reader looks at: ".", or exec/req, then the words of the call, one blank between."""
    return k == '.' or k.split(' ')[0] in SIDES


# ---- reading ----

def read_one(f):
    """One file -> ({key: fields} of the entries that count, [problems]). A file not read as a JSON object, a "decl" not
    known, or "calls" not an object: nothing of it counts, one line saying why."""
    try:
        doc = aosmt.json_file(f)
    except (OSError, ValueError) as e:
        return {}, ['%s: cannot be read as JSON (%s); nothing of it is declared' % (f, ' '.join(str(e).split()))]
    if not isinstance(doc, dict):
        return {}, ['%s: not a JSON object; nothing of it is declared' % f]
    v = doc.get('decl')
    if isinstance(v, bool) or v != VERSION:
        return {}, ['%s: "decl" is %s, not %d; nothing of it is declared' % (f, 'missing' if 'decl' not in doc else repr(v), VERSION)]
    calls = doc.get('calls')
    if not isinstance(calls, dict):
        return {}, ['%s: "calls" is not a JSON object; nothing of it is declared' % f]
    out, probs = {}, []
    for k, e in calls.items():
        if not is_key(k):
            continue
        b = bad_field(e)
        if b is None:
            out[k] = e
        else:
            why = 'it is not a JSON object' if b.startswith('(') else 'its "%s" is not as the spec writes it' % b
            probs.append('%s: the entry "%s" is not declared (%s)' % (f, k, why))
    return out, probs


def folder_files(d):
    """The files of a .decl folder that are declarations: names ending in .json, not starting with "."; links followed,
    a dangling one or one to a folder left out. Sorted by name."""
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    return [os.path.join(d, n) for n in names
            if n.endswith('.json') and not n.startswith('.') and os.path.exists(os.path.join(d, n))
            and not os.path.isdir(os.path.join(d, n))]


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


def load(x, env):
    """X's declaration -> Decl, or None: X declares nothing at all (no .decl, not a tool folder, not a folder).
    An empty .decl folder is a Decl with no entries. The same key in two files: neither counts, one line."""
    p = find(x, env)
    if p is None:
        return tool_entry(x) if os.path.isdir(x) else None
    d = Decl(p)
    files = folder_files(p) if os.path.isdir(p) else [p]
    seen = {}
    for f in files:
        es, probs = read_one(f)
        d.problems += probs
        for k, e in es.items():
            seen.setdefault(k, []).append((e, f))
    for k, got in seen.items():
        if len(got) == 1:
            d.entries[k] = got[0]
        else:
            d.problems.append('the key "%s" is declared in %s; it is not declared' % (k, ' and '.join(f for _, f in got)))
    return d


# ---- which entry answers ("Which entry answers" and its details) ----

def is_name(w):
    return len(w) > 2 and w[0] == '<' and w[-1] == '>'


def fits(kw, words):
    """The key's words kw fit words, one by one: the same word, or a <name> fitting any one word that is not empty."""
    return len(kw) == len(words) and all(k == w or (is_name(k) and w != '') for k, w in zip(kw, words))


def answer(d, side, words):
    """The key that answers side + words, or None: the whole words, then one word fewer from the end, down to the side
    alone; at the same length the key with a word written out at the first place they differ ("." answers nothing)."""
    if d is None:
        return None
    for n in range(len(words), -1, -1):
        got = [k for k in d.entries if k != '.' and k.split(' ')[0] == side and fits(k.split(' ')[1:], list(words[:n]))]
        if got:
            return min(got, key=lambda k: ([is_name(w) for w in k.split(' ')], k))
    return None


def answers(d, words):
    """Not saying a side: {side: the key answering on that side, or None} for exec and req."""
    return {s: answer(d, s, words) for s in SIDES}


def starting(d, words):
    """The keys starting with words, "." first, then by key: words first exec or req, that side only; else either side,
    the words after the side. No words: all. Words ["."]: "." alone. A <name> in a key fits any one word."""
    out = []
    for k in d.entries:
        kw = k.split(' ')
        if k == '.':
            ok = words in ([], ['.'])
        elif words and words[0] in SIDES:
            ok = len(kw) >= len(words) and fits(kw[:len(words)], words)
        else:
            ok = len(kw) > len(words) and fits(kw[1:1 + len(words)], words)
        if ok:
            out.append(k)
    return sorted(out, key=lambda k: (k != '.', k))
