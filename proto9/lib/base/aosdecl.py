# aosdecl.py: a declaration's keys and what they answer (aos-spec/base/decl): which keys are looked at and written right, which entry answers or starts with words, what help would give.
# decl.md ("Declaration keys", "Which declaration entry answers", "Asking without a side") and its details. Loading X's
# declaration (find, files, include) is aosdeclload; this module only looks at entries already loaded, never calls X.
# A loaded declaration d has d.entries {key: (fields, the declaration it came from)}.
import json

import aosmt

SIDES = ('exec', 'req')
OPS = tuple(o for o in aosmt.OPS if o not in SIDES)      # the six other base operations: a key about overriding one


def is_key(k):
    """A key this reader looks at: its first word, cut at any white space, is exec, req or one of OPS, or it is "."
    give or take white space. Others are not looked at ("Declaration keys")."""
    w = k.split()
    return bool(w) and (w[0] in SIDES or w[0] in OPS or w == ['.'])


def key_fault(k):
    """What is wrong with a key looked at, or None: "." alone, or words one blank apart, none with white space or a
    control character in it ("Declaration keys" in decl-detail)."""
    bad = [c for c in k if c != ' ' and (c.isspace() or not c.isprintable())]
    if bad:
        return 'it holds %s' % json.dumps(bad[0])
    return 'a blank at an end' if k != k.strip(' ') else 'two blanks together' if '  ' in k else None


# ---- which entry answers ("Which entry answers" and its details) ----

def is_name(w):      # a <name> word of a key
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
    """Not saying a side: {side: the key answering on that side, or None} for exec and req (an operation key never
    answers a call)."""
    return {s: answer(d, s, words) for s in SIDES}


def starting(d, words):
    """The keys starting with words, "." first, then by key: words first exec or req, that side only; else either side,
    the words after the side, and, words first one of OPS, that operation's keys from their first word. No words: all.
    Words ["."]: "." alone. A <name> in a key fits any one word."""
    out = []
    for k in d.entries:
        kw = k.split(' ')
        if k == '.':
            ok = words in ([], ['.'])
        elif words and words[0] in SIDES:
            ok = len(kw) >= len(words) and fits(kw[:len(words)], words)
        elif kw[0] in SIDES:
            ok = len(kw) > len(words) and fits(kw[1:1 + len(words)], words)
        else:      # an operation key: only by its own first word ("aos decl" in aos-spec/base/cmd/decl)
            ok = not words or (words[0] in OPS and len(kw) >= len(words) and fits(kw[:len(words)], words))
        if ok:
            out.append(k)
    return sorted(out, key=lambda k: (k != '.', k))


# ---- the lines help would give, from the declaration (aos help when X takes no requests; aos decl --check) ----

LEVEL = '(a level; what is under it is declared)'


def side_keys(d, side):      # {(the words after the side): key} of side's entries
    return {tuple(k.split(' ')[1:]): k for k in d.entries if k != '.' and k.split(' ')[0] == side}


def under(ks, words):
    """The words right under the level words (side_keys ks): {word: the key of its own entry, or None}, in key order;
    two keys of the same word (req 1 ls, req <n> ls at 1): the one answer() would pick, a word written out first."""
    n, out = len(words), {}
    for kw in sorted(ks):
        if len(kw) > n and fits(kw[:n], list(words)):
            old = out.get(kw[n])
            if len(kw) == n + 1 and (old is None or [is_name(w) for w in kw] < [is_name(w) for w in old.split(' ')[1:]]):
                out[kw[n]] = ks[kw]
            else:
                out.setdefault(kw[n], None)
    return out


def entry_lines(e, word):
    """An action's lines ("help with words after it" in base/call-help): (usage, sentence or None), its own line first
    (the usage, else the word), then each argument with a "usage", "stdin" when it is an object, "example"."""
    out = [(e.get('usage', word), e.get('help'))]
    out += [(a['usage'], a.get('help')) for a in e.get('args', ()) if 'usage' in a]
    if isinstance(e.get('stdin'), dict):
        out.append(('stdin', e['stdin'].get('help')))
    if 'example' in e:
        out.append(('example', e['example']))
    return out


def help_lines(d, side, words):
    """What side's help at words would print, from d: a level, a line for each word right under it (its entry's usage
    and sentence, or LEVEL); an action, entry_lines. -> [(usage, sentence or None)], [] when nothing is declared there."""
    ks = side_keys(d, side)
    got = under(ks, words)
    if got:
        return [(d.entries[k][0].get('usage', w), d.entries[k][0].get('help')) if k else (w, LEVEL) for w, k in got.items()]
    k = answer(d, side, words) if words else None
    if k is None or len(k.split(' ')) != len(words) + 1:
        return []
    return entry_lines(d.entries[k][0], words[-1])
