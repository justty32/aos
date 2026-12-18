# aosdeclcheck.py: `aos decl --check X [WORDS...]` -- ask X's help, entry by entry of its declaration, and list what does not match; it calls X with help only.
# aos-spec/base/cmd/decl ("aos decl --check"); the help asked for is "help" and "help with words after it" in
# aos-spec/base/call-help, the exec side asked as aos help asks it (aoshelpobj). What an entry says help prints:
# aosdecl.entry_lines. One finding a line on stdout, "KIND TAB KEY TAB WHAT" (KIND: mismatch, not declared, skipped),
# then one "summary" line. X taking no requests when a request entry is to be asked: stop as aos req does (126, 127).
import json
import shlex

import aoscall
import aosdecl
import aosreq
from aoshelpobj import exec_side, run_help
from aosquick import TIMED_OUT, WAIT

OK, MISMATCH = 0, 1      # nothing mismatches; something does
ASK_WAIT = 10.0          # seconds one request for help may take


class Gone(Exception):
    """X takes no requests (127) or cannot be reached (126): the check stops, as aos req would."""


def q(s):
    return json.dumps(s, ensure_ascii=False)


def rows(text):
    """help's answer -> [(usage, sentence)], one a line; a line without a TAB is a usage with no sentence."""
    out = []
    for line in text.splitlines():
        if line.strip():
            u, _, h = line.partition('\t')
            out.append((u.strip(), h.strip()))
    return out


def first_word(u):
    return u.split(' ')[0] if u else ''


def tail(text):
    lines = [l for l in text.splitlines() if l.strip()]
    return ': ' + lines[-1].strip().removeprefix('error: ') if lines else ''


class Asker:
    """X's help at one level of one side, each asked once: ('ok', (how it was asked, rows)), ('bad', why: a mismatch),
    ('skip', why: nothing to ask there). The request side by one request; the exec side by running what aos help runs."""

    def __init__(self, x, env):
        self.x, self.env, self.memo = x, env, {}

    def ask(self, side, words):
        k = (side,) + tuple(words)
        if k not in self.memo:
            self.memo[k] = self._req(list(words)) if side == 'req' else self._exec(list(words))
        return self.memo[k]

    def _req(self, words):
        shown = 'aos req %s' % shlex.join([self.x, 'help'] + words)
        x_said = []
        rc, text = aosreq.capture(self.x, ['help'] + words, timeout=ASK_WAIT, answered=x_said)
        if rc in (126, 127) and not x_said:      # not reached; X itself answering 126 / 127 is a mismatch below
            raise Gone(rc, text.strip().removeprefix('error: '))
        if rc == 124 and not x_said:      # capture gave up waiting; X itself answering 124 is a code like any other
            return 'bad', '%s: no answer within %g s' % (shown, ASK_WAIT)
        if rc != OK:
            return 'bad', '%s: exit code %d%s' % (shown, rc, tail(text))
        return 'ok', (shown, rows(text))

    def _exec(self, words):
        got = exec_side(self.x, words, self.env)
        if got is None:
            return 'bad', 'aos exec %s: there is nothing to run' % shlex.join([self.x] + words)
        _, kind, what = got
        if kind == 'text':
            return 'skip', 'a tool: it takes no words, and is not asked for help'
        if kind == 'attached':
            return 'skip', 'what is attached is listed by aos help itself, not asked'
        if kind == 'file':
            return 'skip', 'a file is not asked for help'
        shown = 'aos help %s (the exec side)' % shlex.join([self.x] + words)
        rc, text = run_help(*what, self.env)
        if rc is TIMED_OUT:
            return 'bad', '%s: no answer within %g s' % (shown, WAIT)
        if rc != OK:
            return 'bad', '%s: exit code %d%s' % (shown, rc, tail(text))
        return 'ok', (shown, rows(text))


def why_skipped(k, e):
    """Why the entry k cannot be checked, or None."""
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
    """One entry -> (checked, [(kind, key, what)]): its line in its level's help (usage, sentence), then, for an action,
    its detail lines in the action's help. No findings when it all matches; not checked, one "skipped"."""
    side, *w = k.split(' ')
    why = why_skipped(k, e)
    if why is None and side == 'exec' and aoscall.exec_side(asker.x, w, asker.env) is None:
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
    """The levels whose help is read for words not declared: for each key, its parent level and the levels above it,
    down from where the words asked start; a level with a <name> in it has no words to ask with, nor the ones under it."""
    side_given = bool(words) and words[0] in aosdecl.SIDES
    base = len(words) - 1 if side_given else len(words)
    out = []
    for k in keys:
        side, *w = k.split(' ')
        if k == '.' or not w:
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


def run(x, d, keys, words, env, say):
    """Check the entries keys of d (X's declaration) against X's help -> exit code: 0 nothing mismatches, 1 something
    does, 126 / 127 X takes no requests when a request entry is to be asked (said through say, nothing on stdout)."""
    asker = Asker(x, env)
    found, skipped = [], 0
    try:
        for k in keys:
            checked, got = check_entry(k, d.entries[k][0], aosdecl.side_keys(d, k.split(' ')[0]), asker)
            skipped += not checked
            found += got
        found += undeclared(levels_of(keys, words), d, asker)
    except Gone as g:
        say('%s (aos decl --check asks its help)' % g.args[1])
        return g.args[0]
    bad = sum(f[0] == 'mismatch' for f in found)
    nd = sum(f[0] == 'not declared' for f in found)
    print(''.join('%s\t%s\t%s\n' % f for f in found), end='')
    print('summary\t%d entries, %d checked, %d skipped\t%d mismatch, %d not declared'
          % (len(keys), len(keys) - skipped, skipped, bad, nd))
    return MISMATCH if bad else OK
