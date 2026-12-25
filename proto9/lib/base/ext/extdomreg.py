# extdomreg.py: the register of one level's ext list: the meta.json the running thing keeps (read, merge, write) and the four keys in it.
# "The list in the instance", "The list is a record" in aos-spec/base/ext. Knows nothing of ExtList or of source folders.
# Also the one other key written here: the list of live formats a root answers (offer).
import os

import aos_use
from aos_file import write_json      # others call extdom.write_json (re-exported there)
import aos_json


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
            d = aos_json.load(fh)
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


def offer(path, format, on, tmpdir=None):
    """meta.json's list of the live formats its root answers (aos-spec/proc/kernel/costs): format listed (on) or taken off.
    The other entries and keys stay; written only on a change; a file that is not JSON is left alone. -> '' or why not."""
    doc, bad = read_meta(path)
    if bad:
        return f'{path}: not a JSON object; "{aos_use.KEY}" is not written'
    doc = doc or {}
    old = doc.get(aos_use.KEY, [])
    if not isinstance(old, list):
        return f'{path}: "{aos_use.KEY}" is not a list; not written'
    ours = lambda x: isinstance(x, dict) and x.get('format') == format
    want = [{'format': format, 'via': 'readings'}] if on else []
    if [x for x in old if ours(x)] == want:
        return ''
    new = [x for x in old if not ours(x)] + want
    if new:
        doc[aos_use.KEY] = new
    else:
        del doc[aos_use.KEY]
    try:
        write_json(path, doc, tmpdir)
    except OSError as e:
        return f'{path}: cannot write it ({e.strerror or e})'
    return ''


def unknown(known, level, names):
    """A warning for each name in a level's list that it does not know (it is not taken on, nor registered)."""
    return [f'"{n}" in the {level} ext list is not known here (known: {", ".join(known) or "none"}); not taken on'
            for n in names if n not in known]
