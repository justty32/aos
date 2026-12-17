# ecastepsprep.py: the commands of one Bash step made ready before ecastepsrun.py reads them (eca-steps-view; README.md,
# eca-steps): prepare(cmds) -- a word with a simple unquoted {a,b} / {1..3} is expanded into the words bash makes of it
# (a word too hard to expand keeps "brace": sure false); every word of a command run by xargs -I / -i / --replace / -J
# that holds the replace string, also inside sh -c '...' under it at any depth, gets "repl" (not a path that is known);
# an and-or list ended by & (cd /a && cat x & cat y) is put in a scope of its own, since bash runs it in a subshell: a cd
# in it does not reach what comes after.
import re

import ecashell as S

BRACE_MAX = 64              # words one word may expand into; more: not expanded (sure false)
OPENERS = {'if', 'while', 'until', 'for', 'case', 'select', '{'}
CLOSERS = {'fi', 'done', 'esac', '}'}
_RANGE = re.compile(r'(-?\d{1,6})\.\.(-?\d{1,6})(?:\.\.(-?\d{1,4}))?$|([A-Za-z])\.\.([A-Za-z])(?:\.\.(-?\d{1,4}))?$')
_PLAIN = re.compile(r'[^\'"\\$`]*$')
_ASSIGN = re.compile(r'[A-Za-z_][A-Za-z0-9_]*=')


def _alternatives(body):
    """The words of one {...} body: a,b,c (commas at the top level) or a range; None when it is not a brace list."""
    parts, depth, k = [], 0, 0
    for j, ch in enumerate(body):
        depth += (ch == '{') - (ch == '}')
        if ch == ',' and depth == 0:
            parts.append(body[k:j])
            k = j + 1
    if parts:
        return parts + [body[k:]]
    m = _RANGE.match(body)
    if not m:
        return None
    step = abs(int(m.group(3) or m.group(6) or 1)) or 1
    if m.group(1) is not None:
        a, b = int(m.group(1)), int(m.group(2))
        pad = any(re.match(r'-?0\d', x) for x in (m.group(1), m.group(2)))      # {01..10}: as wide as the widest
        width = max(len(m.group(1)), len(m.group(2))) if pad else 0
        nums = range(a, b + 1, step) if a <= b else range(a, b - 1, -step)
        return None if len(nums) > BRACE_MAX else ['%0*d' % (width, x) for x in nums]
    a, b = ord(m.group(4)), ord(m.group(5))
    return [chr(x) for x in (range(a, b + 1, step) if a <= b else range(a, b - 1, -step))]


def _first_group(w):
    """(start, end, alternatives) of the first {...} in w that bash expands, or None."""
    for s, ch in enumerate(w):
        if ch != '{':
            continue
        depth = 0
        for e in range(s, len(w)):
            depth += (w[e] == '{') - (w[e] == '}')
            if depth == 0:
                alts = _alternatives(w[s + 1:e])
                if alts is not None:
                    return s, e + 1, alts
                break
    return None


def brace(w):
    """The words bash makes of w by brace expansion (left to right), or None when they are more than BRACE_MAX."""
    todo, done = [w], []
    while todo:
        x = todo.pop(0)
        g = _first_group(x)
        if g is None:
            done.append(x)
            continue
        todo[:0] = [x[:g[0]] + a + x[g[1]:] for a in g[2]]
        if len(todo) + len(done) > BRACE_MAX:
            return None
    return done


def expand(c):
    """The words of command c with each simple brace word expanded (in place)."""
    out = []
    for w in c['words']:
        got = None
        if w.get('brace') and not w.get('redir') and _PLAIN.match(w['raw']) and not _ASSIGN.match(w['raw']):
            got = brace(w['raw'])
        if got is None:
            out.append(w)
        else:
            out.extend(dict(w, text=t, raw=t, brace=False, expanded=w['raw']) for t in got)
    c['words'] = out


def _lead(c):
    """How many blocks the leading keywords of c close (fi, done, esac, }) less the ones they open (if, while, {...)."""
    n = 0
    for w in c['words']:
        if w.get('redir'):
            continue
        if w['quoted'] or w['text'] not in OPENERS | CLOSERS | {'then', 'do', 'else', 'elif', '!'}:
            break
        n += (w['text'] in CLOSERS) - (w['text'] in OPENERS)
    return n


def background(cmds):
    """Each and-or list ended by & (with the if / while / { } blocks it closes) moved into a scope of its own, and the
    commands of the scopes under it ($(...), bash -c '...') with it."""
    scopes, n = {}, 0
    for c in cmds:
        scopes.setdefault(c['scope'], []).append(c)
    for sc, lst in scopes.items():
        for k, c in enumerate(lst):
            if c.get('after') != '&' or c['scope'] != sc:
                continue
            j, depth = k, _lead(c)
            while j > 0 and (depth > 0 or lst[j - 1].get('after') in ('&&', '||', '|')):
                j -= 1
                depth += _lead(lst[j])
            n += 1
            new = '%s/bg%d' % (sc, n)
            lo = lst[j - 1]['index'] if j else 0
            group = lst[j:k + 1]
            for e in cmds:
                inside = lo < e['index'] <= c['index'] or any(p in group for p in _parents(e))
                if e in group:
                    e['scope'] = new
                elif inside and e['scope'].startswith(sc + '/'):
                    e['scope'] = new + e['scope'][len(sc):]


def _parents(c):
    up = c['parent']
    while up:
        yield up
        up = up['parent']


def mark_repl(cmds):
    """xargs -I{} ...: the words holding {} in that command and in the commands under it get "repl"."""
    for c in cmds:
        toks = set()
        for up in [c] + list(_parents(c)):
            p = S.program(up)
            if p and p['repl']:
                toks.add(p['repl'])
        for w in c['words']:
            if any(t in w['text'] for t in toks):
                w['repl'] = True


def prepare(cmds):
    for c in cmds:
        if any(w.get('brace') for w in c['words']):
            expand(c)
    background(cmds)
    mark_repl(cmds)
    return cmds
