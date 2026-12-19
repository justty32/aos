# aosdeclcmp.py: one exec or req entry of X's declaration against X's help, and the words a help lists that no entry covers (aos decl --check).
# aos-spec/base/cmd/decl-check ("aos decl --check"); what an entry says help prints: aosdecl.entry_lines. A finding is
# (kind, key, sentence), kind mismatch, not declared or skipped; the key is the key as X has it (an included one with
# its at words). Asking: aosdeclask.
import json
import shlex

import aoscall
import aosdecl


def q(s):
    return json.dumps(s, ensure_ascii=False)


def first_word(u):
    return u.split(' ')[0] if u else ''


def why_skipped(k, e):
    """Why the entry k cannot be compared with a help, or None."""
    side, *w = k.split(' ')
    if k == '.':
        return 'not a call: what X is'
    if not w:
        return 'the whole %s side: no word to look for in a help' % side
    if any(aosdecl.is_name(v) for v in w):
        return 'a <name> in the key: no word to ask with'
    if 'usage' not in e and 'help' not in e:
        return 'neither "usage" nor "help" is declared'
    return None


def check_entry(k, e, ks, asker):
    """One entry -> (checked, [(kind, key, what)]): an exec entry has something to run (the key alone too); its line in
    its level's help (usage, sentence), then, for an action, its detail lines in the action's help. No findings when it
    all matches; not compared, one "skipped"."""
    side, *w = k.split(' ')
    why = why_skipped(k, e)
    if (why is None or not w) and side == 'exec' and aoscall.exec_side(asker.x, w, asker.env) is None:
        return True, [('mismatch', k, 'declared, but there is nothing to run for it (aos exec %s)' % shlex.join([asker.x] + w))]
    if why is None:
        st, why = asker.ask(side, w[:-1])
        if st == 'bad':
            return True, [('mismatch', k, why)]
    if not isinstance(why, tuple):
        return False, [('skipped', k, why)]
    return True, compare(k, e, ks, asker, why)


def compare(k, e, ks, asker, got):
    """The entry k against its level's help got (how it was asked, rows), then an action's details -> findings."""
    side, *w = k.split(' ')
    shown, rs = got
    mine = [r for r in rs if first_word(r[0]) == w[-1]]
    if not mine:
        return [('mismatch', k, '%s lists no %s' % (shown, q(w[-1])))]
    out = []
    u, h = e.get('usage'), e.get('help')
    row = next((r for r in mine if r[0] == u), mine[0])
    if u is not None and row[0] != u:
        out.append(('mismatch', k, 'usage: declared %s, %s has %s' % (q(u), shown, q(row[0]))))
    if h is not None and row[1] != h:
        out.append(('mismatch', k, 'help: declared %s, %s has %s' % (q(h), shown, q(row[1]))))
    details = aosdecl.entry_lines(e, w[-1])[1:]
    if not details or aosdecl.under(ks, w):      # a level's own entry has no details
        return out
    st, got = asker.ask(side, w)
    if st != 'ok':
        return out + [('skipped' if st == 'skip' else 'mismatch', k, 'its details: ' + got)]
    shown, rs = got
    have = dict(rs[1:])      # the first line is the action's own line again
    for du, dh in details:
        if du not in have:
            out.append(('mismatch', k, 'detail %s: declared, %s does not list it' % (q(du), shown)))
        elif dh is not None and have[du] != dh:
            out.append(('mismatch', k, 'detail %s: declared %s, %s has %s' % (q(du), q(dh), shown, q(have[du]))))
    return out


def levels_of(keys, words):
    """The levels whose help is read for words not declared: for each exec or req key, its parent level and the levels
    above it, down from where the words asked start; a level with a <name> in it has no words to ask with, nor the ones
    under it."""
    side_given = bool(words) and words[0] in aosdecl.SIDES
    base = len(words) - 1 if side_given else len(words)
    out = []
    for k in keys:
        side, *w = k.split(' ')
        if side not in aosdecl.SIDES or not w:
            continue
        top = next((i for i, v in enumerate(w[:-1]) if aosdecl.is_name(v)), len(w) - 1)      # req a <n> rm: up to req a
        for n in range(base, top + 1):      # with words, not above their level (the entry of the words itself is checked)
            if (side, tuple(w[:n])) not in out:
                out.append((side, tuple(w[:n])))
    return out


def undeclared(levels, d, asker):
    """Words a level's help lists that no entry covers (an entry of that word, or one under it) -> findings."""
    out, seen = [], set()
    for side, lv in levels:
        st, got = asker.ask(side, lv)
        if st != 'ok':
            continue
        shown, rs = got
        ks = aosdecl.side_keys(d, side)
        for u, _ in rs:
            wd = first_word(u)
            if not wd or wd == 'help' or wd.startswith('('):
                continue
            ws = list(lv) + [wd]
            key = ' '.join([side] + ws)
            if key in seen or any(len(kw) >= len(ws) and aosdecl.fits(kw[:len(ws)], ws) for kw in ks):
                continue
            seen.add(key)
            out.append(('not declared', key, '%s lists %s' % (shown, q(u))))
    return out
