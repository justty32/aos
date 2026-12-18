# aosdeclw.py: the writing side of a declaration (aos-spec/base/decl): help rows made into its entries, and a running body's folder X/.decl/ written one aspect a file.
# A level's help rows [(usage, sentence[, details[, fields]])] (aoshelp) are the one table: rows_to_calls makes them the
# entries of the minimal form (a help row: "help", "usage", "args" of "usage" + "help"; details named stdin, example
# become those fields; fields, a dict help never prints, e.g. {"needs": ["tty"]}, merged in last), keyed "<side> <words>" up to the action word, a name someone else gives written as it is in the usage
# (<event>). envelope wraps them, by_aspect splits one body's entries into its files (x.json: X's own top-level words).
# Writing ("do, then write"): write_all on start clears the folder's *.json and writes one file an aspect; write_one
# (beside, then renamed), drop; a X/.decl that is a file or a link is someone's own: place says so and nothing is
# written. Every text is deterministic: an aspect that did not change is written again byte for byte the same.
import json, os

from aoshelp import HELP, word_of

DECL = 1                 # the format's version ("decl" in the envelope)
FOLDER = '.decl'
X = 'x'                  # the file of X's own top-level words


def norm(s):
    """As help prints it (aoshelp.help_text): blanks, TABs and newlines inside become one blank."""
    return ' '.join(str(s).split())


def key_words(usage):
    """The word of a row's usage that goes into its key: the first ("An action word is not a level, even with words
    after it" in aos-spec/base/call: "ctl stop" -> ctl; "ext ls | add <name>" -> ext)."""
    return norm(usage).split(' ')[:1]


def key(side, words):
    return ' '.join((side,) + tuple(words))


def entry(row):
    """An action's row -> its entry: "help" (the sentence), "usage", then its details: a row named stdin is "stdin"
    ({"help": ...}), one named example is "example"; the others are "args", one {"usage", "help"} each, in order."""
    e = {'help': norm(row[1]), 'usage': norm(row[0])}
    args, more = [], {}
    for d in (row[2] if len(row) > 2 else ()):
        u, h = norm(d[0]), norm(d[1])
        if u == 'stdin':
            more['stdin'] = {'help': h}
        elif u == 'example':
            more['example'] = h
        else:
            args.append({'usage': u, 'help': h})
    if args:
        e['args'] = args
    e.update(more)
    return extra(e, row)


def extra(e, row):
    """e with the row's fields merged in (a 4th element, a dict of more declaration fields help does not print)."""
    if len(row) > 3 and isinstance(row[3], dict):
        e.update(row[3])
    return e


def level_entry(row, word):
    """A word that is a level (its own rows below): only its sentence, and its usage when that says more than the word
    ("cwd [set <absolute folder>]" is a call of its own too: it prints the folder)."""
    e = {'help': norm(row[1])}
    if norm(row[0]) != word:
        e['usage'] = norm(row[0])
    return extra(e, row)


def rows_to_calls(side, level, rows, levels=None, keep=None, fix=None, out=None):
    """One level's help rows -> {key: entry}, in the order help lists them, going down every level under it.
    side: "req" or "exec"; level: the words from X down to these rows (a tuple); levels(words) -> the rows of the level
    those words lead to, [] for a level whose rows are not known here (only its own entry is written), None for an
    action; keep(level, word) -> False for a row help does not list now; fix(row) -> the row as help prints it now. The
    row "help" is not declared (every level takes it, "help" in aos-spec/base/call). A key met twice: the first stays."""
    out = {} if out is None else out
    for r in rows:
        w = word_of(r)
        if w == HELP or (keep is not None and not keep(level, w)):
            continue
        r = fix(r) if fix is not None else r
        below = levels(level + (w,)) if levels is not None else None
        if below is None:
            out.setdefault(key(side, level + tuple(key_words(r[0]))), entry(r))
            continue
        out.setdefault(key(side, level + (w,)), level_entry(r, w))
        rows_to_calls(side, level + (w,), below, levels, keep, fix, out)
    return out


def by_aspect(calls, names):
    """One body's entries -> {file name: its entries}: a key whose first word after the side is one of names (what X
    carries: agent, eca, kernel, ...) goes to that name's file, any other to x (X's own top-level words). Every name gets
    a file, with no entries if none is its."""
    out = {X: {}}
    out.update((n, {}) for n in names)
    for k, e in calls.items():
        w = k.split(' ')[1] if ' ' in k else ''
        out[w if w in names and w != X else X][k] = e
    return out


def envelope(frm, calls):
    return {'decl': DECL, 'from': frm, 'calls': calls}


def dumps(doc):
    """The text of one file: the envelope with one entry a line (stable: keys in the order given), ending in a newline."""
    calls = doc.get('calls', {})
    head = json.dumps({k: v for k, v in doc.items() if k != 'calls'}, ensure_ascii=False)[:-1]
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
    parts = [f'cannot clear it ({clearing})'] if clearing else []
    for verb, pairs in (('write', failed), ('remove', kept)):
        whys = {}
        for n, w in pairs:
            whys.setdefault(w, []).append(n)
        parts += [f'cannot {verb} {", ".join(ns)} ({w})' for w, ns in whys.items()]
    return f'{d}: ' + '; '.join(parts) + '; those are not declared' if parts else ''


def write_one(d, name, text):
    """d/<name>.json = text, written beside (d/.<name>.json.tmp, a dot file readers do not look at) and renamed, so a
    reader never sees half of it. -> '' or why it could not be written."""
    p, tmp = os.path.join(d, name + '.json'), os.path.join(d, '.' + name + '.json.tmp')
    try:
        os.makedirs(d, exist_ok=True)
        with open(tmp, 'w', encoding='utf-8') as fh:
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
    """A start: every *.json file in d goes (and a .*.json.tmp left by a write cut short); folders and other files stay.
    -> '' or why one could not."""
    try:
        names = sorted(os.listdir(d))
    except FileNotFoundError:
        return ''
    except OSError as e:
        return why_of(e)
    for f in names:
        p = os.path.join(d, f)
        if f.endswith('.json') or (f.startswith('.') and f.endswith('.json.tmp')):
            if os.path.isfile(p) or os.path.islink(p):
                try:
                    os.unlink(p)
                except OSError as e:
                    return why_of(e)
    return ''


def write_all(root, docs):
    """A start ("do, then write": call it once X's .sock is open): X/.decl cleared, then one file an aspect.
    docs: {name: envelope}. -> ({name: the text written, also when the write failed}, '' or one warning line: the
    folder is someone's own (nothing written), or what could not be cleared or written: those aspects are not declared)."""
    d, why = place(root)
    if why:
        return {}, why
    texts = {n: dumps(docs[n]) for n in docs}
    clearing = clear(d)
    failed = [(n + '.json', w) for n, w in ((n, write_one(d, n, t)) for n, t in texts.items()) if w]
    return texts, warning(d, failed, clearing)
