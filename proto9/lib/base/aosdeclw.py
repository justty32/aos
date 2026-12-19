# aosdeclw.py: the writing side of a declaration (aos-spec/base/decl): help rows made into a body's entries, split one aspect a file, claimed, and written at a start.
# A level's help rows [(usage, sentence[, details[, fields]])] (aoshelp) are the one table: rows_to_calls makes them the
# entries of the minimal form (a help row: "help", "usage", "args" of "usage" + "help"; details named stdin, example
# become those fields; fields, a dict help never prints, e.g. {"needs": ["tty"]}, merged in last), keyed "<side> <words>" up to the action word, a name someone else gives written as it is in the usage
# (<event>). by_aspect splits one body's entries into its files (x.json: X's own top-level words); envelope makes one
# file's declaration: the interfaces its entries cover included, the rest its extras (aosdeclclaim, looked up in this
# process's environment). write_all ("do, then write") on start clears the folder's declaration files and writes one
# file an aspect; the files themselves, and writing one later: aosdeclfile.
import os

import aosdeclclaim
import aosdeclfile as F
from aoshelp import HELP, word_of

X = 'x'                  # the file of X's own top-level words


def norm(s):
    """As help prints it (aoshelp.help_text): blanks, TABs and newlines inside become one blank."""
    return ' '.join(str(s).split())


def key_words(usage):
    """The words of a row's usage that go into its key: up to the first that is not a <name> ("An action word is not a
    level, even with words after it" in aos-spec/base/call: "ctl stop" -> ctl; "ext ls | add <name>" -> ext; a <name>
    first is a level, not an action: "<event> ls" -> <event> ls)."""
    ws = norm(usage).split(' ')
    n = next((i for i, w in enumerate(ws) if not (len(w) > 2 and w[0] == '<' and w[-1] == '>')), len(ws) - 1)
    return ws[:n + 1]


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


def typed(details, types, more=()):
    """A row's typed "args" (its 4th element's, aos-spec/base/decl-fields "One argument item"), made from its details so
    the two never disagree: each detail whose usage is a key of types gives one item, types[usage] then that "usage" and
    "help" as help prints them (aos decl --check still finds each line); stdin, example and details not in types give
    none. more: items with no line of their own (a positional help does not explain), put after, in order."""
    out = [dict(types[d[0]], usage=norm(d[0]), help=norm(d[1])) for d in details if d[0] in types]
    return out + [dict(m) for m in more]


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
    """One file's declaration: the entries calls written as "from" frm, with the interfaces they cover included and only
    the extras left (aosdeclclaim, with this process's environment); in full when it claims nothing."""
    return aosdeclclaim.claimed(F.doc(frm, calls), os.environ)


def write_all(root, docs):
    """A start ("do, then write": call it once X's .sock is open): X/.decl cleared, then one file an aspect.
    docs: {name: envelope}. -> ({name: the text written, also when the write failed}, '' or one warning line: the
    folder is someone's own (nothing written), or what could not be cleared or written: those aspects are not declared)."""
    d, why = F.place(root)
    if why:
        return {}, why
    texts = {n: F.dumps(docs[n]) for n in docs}
    clearing, kept = F.clear(d)
    failed = [(n + '.json', w) for n, w in ((n, F.write_one(d, n, t)) for n, t in texts.items()) if w]
    return texts, F.warning(d, failed, clearing, [k for k in kept if k[0][:-5] not in texts])
