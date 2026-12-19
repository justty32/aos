# aosdeclread.py: one declaration as written in JSON (aos-spec/base/decl "One declaration"): "decl" and "calls" checked, its own entries that count, its "include" items, the files of a .decl folder.
# What is written wrong is one English line each, naming the declaration and why ("One declaration", "Declaration
# keys", "The fields of one call" in decl-detail.md; "Include" in decl-include.md); the caller says them.
import json
import os

import aosdecl
import aosmt
from aosdeclfields import bad_field

VERSION = 1      # the "decl" this reader knows


def why_not(doc):
    """Why the JSON value doc is not a declaration this reader takes, or None: not an object, a "decl" not known,
    "calls" not an object."""
    if not isinstance(doc, dict):
        return 'not a JSON object'
    v = doc.get('decl')
    if isinstance(v, bool) or v != VERSION:
        return '"decl" is %s, not %d' % ('missing' if 'decl' not in doc else repr(v), VERSION)
    if not isinstance(doc.get('calls'), dict):
        return '"calls" is not a JSON object'
    return None


def json_why(e):      # an error of aosmt.json_file, as one line
    return 'cannot be read as JSON (%s)' % ' '.join(str(e).split())


def read_file(f):
    """The file f -> (its declaration, []), or (None, [one line]): not read as JSON, or not a declaration; nothing of it
    counts."""
    try:
        doc = aosmt.json_file(f)
    except (OSError, ValueError) as e:
        return None, ['%s: %s; nothing of it is declared' % (f, json_why(e))]
    why = why_not(doc)
    return (doc, []) if why is None else (None, ['%s: %s; nothing of it is declared' % (f, why)])


def own_entries(doc, name):
    """The declaration doc's own "calls" -> ({key: fields} of the entries that count, [problems]); name is what the
    lines call it. A key not looked at is left out silently; one written wrong or with a field that does not fit: a line."""
    out, probs = {}, []
    for k, e in doc['calls'].items():
        if not aosdecl.is_key(k):
            continue
        if aosdecl.key_fault(k):
            probs.append('%s: the key %s is not declared (%s)' % (name, json.dumps(k), aosdecl.key_fault(k)))
            continue
        b = bad_field(e)
        if b is None:
            out[k] = e
        else:
            why = 'it is not a JSON object' if b.startswith('(') else 'its "%s" is not as the spec writes it' % b
            probs.append('%s: the entry "%s" is not declared (%s)' % (name, k, why))
    return out, probs


def _item(it):
    """One item of "include" -> ((address, [at words]), '') or (None, why it is written wrong)."""
    if isinstance(it, str):
        addr, at = it, None
    elif isinstance(it, dict):
        addr, at = it.get('path'), it.get('at')
        if 'path' not in it:
            return None, 'an object without "path"'
        if 'at' in it and (not isinstance(at, str) or at == '' or aosdecl.key_fault(at)):
            return None, '"at" is not words one blank apart'
    else:
        return None, 'neither an address nor an object'
    if not isinstance(addr, str):
        return None, 'the address is not a string'
    if addr == '':
        return None, 'the address is empty'
    return (addr, at.split(' ') if at else []), ''


def includes(doc, name):
    """The declaration doc's "include" -> ([(address, [at words])] in order, [problems]). No "include": none. Not an
    array: none, a line. An item written wrong: that item left out, a line; unknown keys of an item are ignored."""
    if 'include' not in doc:
        return [], []
    v = doc['include']
    if not isinstance(v, list):
        return [], ['%s: "include" is not a JSON array; it includes nothing' % name]
    out, probs = [], []
    for it in v:
        got, why = _item(it)
        if got is None:
            probs.append('%s: the include %s is written wrong (%s); it declares nothing'
                         % (name, json.dumps(it, ensure_ascii=False), why))
        else:
            out.append(got)
    return out, probs


def folder_files(d):
    """The files of a .decl folder that are declarations: names ending in .json, not starting with "."; links followed,
    a dangling one or one to a folder left out. Sorted by name. A folder that cannot be listed: OSError."""
    names = sorted(os.listdir(d))
    return [os.path.join(d, n) for n in names
            if n.endswith('.json') and not n.startswith('.') and os.path.exists(os.path.join(d, n))
            and not os.path.isdir(os.path.join(d, n))]
