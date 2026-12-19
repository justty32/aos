# aosdeclfile.py: the files of a .decl (aos-spec/base/decl): one declaration as a file holds it (doc, dumps), and a running body's folder X/.decl/ written a file at a time.
# Every text is deterministic: the same declaration gives the same bytes (one entry a line, keys in the order given), so
# an aspect that did not change is written again byte for byte the same, and a writer can compare texts to skip a write.
# Writing ("Who writes declarations" in aos-spec/base/decl): write_one (beside, then renamed), drop, clear (a start);
# a X/.decl that is a file or a link is someone's own: place says so and nothing is written. warning: one log line.
import json, os

DECL = 1                 # the format's version ("decl" in the envelope)
FOLDER = '.decl'


def doc(frm, calls):
    """One declaration as written in full: {"decl", "from", "calls"}, no include."""
    return {'decl': DECL, 'from': frm, 'calls': calls}


def dumps(d):
    """The text of one file: the declaration's head (decl, from, include ...) on the first line, then one entry a line
    (stable: keys in the order given), ending in a newline."""
    calls = d.get('calls', {})
    head = json.dumps({k: v for k, v in d.items() if k != 'calls'}, ensure_ascii=False)[:-1]
    if not calls:
        return head + ', "calls": {}}\n'
    lines = ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in calls.items())
    return head + ', "calls": {\n' + lines + '\n}}\n'


def place(root):
    """-> (X/.decl, '' or why nothing is written there: it is a file or a link, someone's own, left as it is)."""
    d = os.path.join(root, FOLDER)
    if os.path.islink(d) or (os.path.lexists(d) and not os.path.isdir(d)):
        return d, f'{d} is a file or a link, not a folder of its own; left as it is, nothing declared there'
    return d, ''


def why_of(e):
    return f'{e.strerror or e}'


def warning(d, failed, clearing='', kept=()):
    """One log line for a start or a change: failed [(file name, why)] not written, kept [(file name, why)] not taken
    away, each grouped by why; clearing: why the folder could not be cleared. -> '' when nothing failed."""
    parts = [f'cannot clear it ({clearing}): its old files stay'] if clearing else []
    for verb, pairs, then in (('write', failed, 'its old file, if any, stays'), ('remove', kept, 'left as it was')):
        whys = {}
        for n, w in pairs:
            whys.setdefault(w, []).append(n)
        parts += [f'cannot {verb} {", ".join(ns)} ({w}): {then}' for w, ns in whys.items()]
    return f'{d}: ' + '; '.join(parts) if parts else ''


def write_one(d, name, text):
    """d/<name>.json = text, written beside (d/.<name>.json.tmp, a dot file readers do not look at) and renamed, so a
    reader never sees half of it. -> '' or why it could not be written."""
    p, tmp = os.path.join(d, name + '.json'), os.path.join(d, '.' + name + '.json.tmp')
    try:
        os.makedirs(d, exist_ok=True)
        if os.path.lexists(tmp):      # one left by a write cut short, or a link someone put there: not written through
            os.unlink(tmp)
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666), 'w', encoding='utf-8') as fh:
            fh.write(text)
        os.replace(tmp, p)
        return ''
    except OSError as e:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return why_of(e)


def drop(d, name):
    """d/<name>.json taken away (not there: nothing to do). -> '' or why it could not be."""
    try:
        os.unlink(os.path.join(d, name + '.json'))
    except FileNotFoundError:
        return ''
    except OSError as e:
        return why_of(e)
    return ''


def clear(d):
    """A start: every declaration file in d goes (a *.json not starting with ".") and every .<name>.json.tmp left by a write
    cut short; other dot files, folders and other files stay. Going on past one that cannot go.
    -> ('' or why d could not be listed, [(file name, why)] not taken away)."""
    try:
        names = sorted(os.listdir(d))
    except FileNotFoundError:
        return '', []
    except OSError as e:
        return why_of(e), []
    kept, tmp = [], '.json.tmp'
    for f in names:
        p = os.path.join(d, f)
        ours = f.endswith(tmp) and len(f) > len(tmp) + 1 if f.startswith('.') else f.endswith('.json')      # .<name>.json.tmp: a name
        if ours and (os.path.islink(p) or os.path.isfile(p)):
            try:
                os.unlink(p)
            except OSError as e:
                kept.append((f, why_of(e)))
    return '', kept
