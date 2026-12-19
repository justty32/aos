# aosdeclflat.py: one declaration flattened with its includes (aos-spec/base/decl-include): includes first, in order, `at` applied, equal entries once, then its own laid over.
# "What comes in", "at", "The same key twice", "Not found", "A loop" in decl-include.md. Everything met on the way is
# noted on out (an aosdeclload.Decl): problems (one line each, once), claims, unresolved, clashes.
import numbers
import os

import aosdeclinc
import aosdeclread
from aosdecl import SIDES


def same(a, b):
    """Equal as JSON values: true and 1 differ, 1 and 1.0 do not; objects by keys, arrays in order."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, numbers.Number) and isinstance(b, numbers.Number):
        return a == b
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


def mount(es, at):
    """An included declaration's entries as they come in under the words at: "." never; no words, the rest as they
    are; words, each exec and req key with them after its first word, and the other operations' keys left out."""
    out = {}
    for k, v in es.items():
        w = k.split(' ')
        if k == '.' or (at and w[0] not in SIDES):
            continue
        out[' '.join(w[:1] + at + w[1:])] = v
    return out


def _say(out, line):
    if line not in out.problems:
        out.problems.append(line)


def _note(out, kind, rec):
    lst = getattr(out, kind)
    if rec not in lst:
        lst.append(rec)


def _claim(out, rec):      # each (address, at) once, the first met
    if not any(c['address'] == rec['address'] and c['at'] == rec['at'] for c in out.claims):
        out.claims.append(rec)


def _one(addr, at, f, name, env, chain, above, out):
    """One include of the declaration name (in the file f) -> its entries as they come in, {} when it declares nothing."""
    printed = aosdeclinc.printed(addr, f)
    rec = {'address': printed, 'at': ' '.join(above + at), 'by': name}
    got, why = aosdeclinc.resolve(addr, f, env)
    doc, sub, line = None, None, '%s: the include "%s" is not resolved (%s); it declares nothing'
    if got:
        doc, why = aosdeclinc.declaration(*got)
        sub = aosdeclinc.name_of(*got)
        if doc is not None and (os.path.realpath(got[0]), got[1]) in chain:
            doc, why = None, '%s is already being expanded (a loop)' % sub
            line = '%s: the include "%s" is not expanded again (%s); it declares nothing here'
    _claim(out, dict(rec, where=sub if doc is not None else None))
    if doc is None:
        _say(out, line % (name, addr, why))
        _note(out, 'unresolved', dict(rec, why=why))
        return {}
    es = flatten(doc, sub, got[0], env, chain + [(os.path.realpath(got[0]), got[1])], above + at, out)
    return mount(es, at)


def flatten(doc, name, f, env, chain, above, out):
    """The declaration doc (checked; name: what lines call it; f: the file it is in) -> {key: (fields, the declaration
    it was written in)} in its own words. chain: (real path, keys) of the declarations being expanded, its own
    included; above: the at words it is mounted under, for the claims."""
    items, probs = aosdeclread.includes(doc, name)
    for p in probs:
        _say(out, p)
    came = {}
    for addr, at in items:
        for k, v in _one(addr, at, f, name, env, chain, above, out).items():
            came.setdefault(k, []).append(v)
    own, probs = aosdeclread.own_entries(doc, name)
    for p in probs:
        _say(out, p)
    flat = {}
    for k, got in came.items():
        if all(same(got[0][0], g[0]) for g in got[1:]):
            flat[k] = got[0]
        elif k not in own:      # unequal: the key gives nothing, unless the declaration's own entry stands for it
            froms = []
            for g in got:
                froms += [] if g[1] in froms else [g[1]]
            _say(out, '%s: the key "%s" is included unequal from %s; it is not declared' % (name, k, ' and '.join(froms)))
            _note(out, 'clashes', {'key': k, 'from': froms, 'in': name, 'at': ' '.join(above)})
    for k, e in own.items():      # its own entry over the included one, field by field at the top level
        flat[k] = ({**flat[k][0], **e} if k in flat else e, name)
    return flat


def flatten_file(f, env, out):
    """The declaration file f (X's .decl, a file of its folder, or an interface file) -> its entries flattened."""
    doc, probs = aosdeclread.read_file(f)
    for p in probs:
        _say(out, p)
    if doc is None:
        return {}
    return flatten(doc, f, f, env, [(os.path.realpath(f), ())], [], out)
