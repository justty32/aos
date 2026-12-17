# ecastepsrun.py: one Bash command of a step read whole, for eca-steps-view (ecasteps.py; README.md, eca-steps) --
# bash(command, cwd) cuts it with ecashell, follows the folder (cd, pushd, popd; a cd that may not have happened makes
# the folder unknown after it), says what each program read, wrote, ran and asked (ecastepsbash.py) and what of the
# environment was cleared for it, and names the parts it did not read (partial). The commands are made ready first
# (ecastepsprep.py: {a,b} expanded, xargs -I's word, a list sent off with &); more than CMDS_MAX of them: not read one by
# one (partial), so the time stays short on any command.
import re
from bisect import bisect_left

import ecashell as S
import ecastepsbash as B
import ecastepsinterp as I
from ecastepsprep import prepare
from ecastepstable import GLOB, NOEFFECT, PREFIX

ARGS_MAX, ARG_MAX = 32, 256       # a ran item keeps its first 32 arguments, each to 256 characters
CMDS_MAX = 256                    # simple commands read one by one in a step; more: partial, nothing listed
ARITH = re.compile(r'(?:^|[;&|\n(]|\b(?:for|while|until|if|then|do|else))[ \t]*\(\(')
OPEN = {'if', 'while', 'until', 'for', 'case', 'select'}
CLOSE = {'fi', 'done', 'esac'}


def pattern_key(w):
    """A word like $(env | grep -o '^AOS[0-9A-Z_]*') lists the variables whose names start with AOS -> 'AOS*'."""
    if w['subst'] and 'env' in w['raw'] and 'grep' in w['raw']:
        m = PREFIX.search(w['raw'])
        return (m.group(1) if m else '?') + '*'
    return None


def cleared(cmds, c, p, progs):
    """What of the environment is cleared for program p (command c) in this call: {name or 'AOS*' or '*': how}."""
    got = {}
    if p['env']['clear_all']:
        got['*'] = 'env -i'
    for name in p['env']['unset']:
        got[name] = 'env -u'
    up = c['parent']
    while up:      # env -i bash -c '...': what the launching command cleared reaches inside
        q = progs[up['index']]
        if q and q['env']['clear_all']:
            got['*'] = 'env -i (on the enclosing %s)' % q['name']
        for name in (q['env']['unset'] if q else ()):
            got.setdefault(name, 'env -u (on the enclosing %s)' % q['name'])
        up = up['parent']
    loopvar = {}
    for e in cmds:
        if e['index'] >= c['index']:
            break
        ws = [w for w in e['words'] if not w.get('redir')]
        if len(ws) > 2 and ws[0]['text'] == 'for' and ws[2]['text'] == 'in':
            for w in ws[3:]:
                if pattern_key(w):
                    loopvar[ws[1]['text']] = pattern_key(w)
        q = progs[e['index']]
        if q and q['name'] == 'unset' and S.reaches(e, c):
            for a in q['args']:
                v = a['raw'].strip('"').lstrip('$').strip('{}')
                if pattern_key(a):
                    got[pattern_key(a)] = 'unset $(env|grep)'
                elif a['raw'].lstrip('"').startswith('$') and v in loopvar:
                    got[loopvar[v]] = 'for loop over env|grep'
                elif not a['text'].startswith('-'):
                    got[a['text']] = 'unset'
    return got


def blocks(cmds):
    """-> {index: how deep in if/while/for/case its command is}, counted in its own shell and the ones around it."""
    deep, out = {}, {}
    for c in cmds:
        ws = [w for w in c['words'] if not w.get('redir') and not w['quoted']]
        first = ws[0]['text'] if ws else ''
        if first in OPEN:
            deep[c['scope']] = deep.get(c['scope'], 0) + 1
        out[c['index']] = sum(n for s, n in deep.items() if c['scope'] == s or c['scope'].startswith(s + '/'))
        if first in CLOSE:
            deep[c['scope']] = max(0, deep.get(c['scope'], 0) - 1)
    return out


class Lists:
    """The commands of each list (scope) in order, to find a command's place in a list fast."""

    def __init__(self, cmds):
        self.of = {}
        for c in cmds:
            self.of.setdefault(c['scope'], []).append(c)
        self.at = {s: [c['index'] for c in lst] for s, lst in self.of.items()}

    def after(self, e):
        """The commands of e's list after e."""
        return self.of[e['scope']][bisect_left(self.at[e['scope']], e['index']) + 1:]

    def head(self, c, scope):
        """The command of the list `scope` that c (inside one of its $(...), groups or bash -c) belongs to: the next one
        after c, or (bash -c '...' runs after its own words) the last one before it."""
        lst, k = self.of[scope], bisect_left(self.at[scope], c['index'])
        return lst[k] if k < len(lst) else lst[-1]


def effect_mode(lists, c, deep, progs):
    """How sure a cd in c is for what comes after: 'sure', 'tail' (only its && chain), 'block' (until its if/for... ends),
    'none'."""
    nxt = (lists.after(c) or [None])[0]
    np = progs[nxt['index']] if nxt else None
    if c.get('before') == '||' or (c.get('after') == '||' and not (np and np['name'] in ('exit', 'return'))):
        return 'none'
    if c.get('before') == '&&':
        return 'tail'
    return 'block' if deep[c['index']] else 'sure'


def cover(lists, e, mode, deep):
    """The indices of the commands of e's list after it that a cd in e is sure for ('tail': its && chain; 'block':
    until the if / while... it is in ends)."""
    same, got = lists.after(e), set()
    if mode == 'tail':
        prev = e
        for x in same:
            if prev.get('after') != '&&':
                break
            got.add(x['index'])
            prev = x
    elif mode == 'block':
        for x in same:
            if deep[x['index']] < deep[e['index']]:
                break
            got.add(x['index'])
    return got


def folder_at(lists, c, effects, cwd):
    here = cwd
    for e, d, mode, sure_for in effects:
        if not S.reaches(e, c):
            continue
        if mode == 'sure':
            here = d
        elif mode == 'none':
            here = None
        else:
            h = lists.head(c, e['scope']) if c['scope'] != e['scope'] else c
            here = d if h['index'] in sure_for else None
    return here


def cd_target(p):
    """The folder word of cd / pushd: options (-P, -L, -e, --) skipped. -> (word or None, given at all, more than one
    folder given: bash's cd fails)."""
    args, k = p['args'], 0
    while k < len(args) and args[k]['text'].startswith('-') and args[k]['text'] != '-' and not args[k]['subst']:
        k += 1
        if args[k - 1]['text'] == '--':
            break
    return (args[k] if k < len(args) else None), bool(args), len(args) - k > 1


def unsure_dir(a, here):
    """A cd / pushd target that leaves the folder not known: from a variable, a glob (cd a*), {a,b}, $'..', -, +N / -N
    (the stack), ~+ / ~-, or relative to a folder not known."""
    t = a['text']
    return (a['subst'] or a.get('brace') or a.get('expanded') or a.get('doubt') or a.get('repl') or t == '-'
            or (GLOB.search(t) and not a['quoted']) or (t[:1] in '+-' and t[1:].isdigit()) or t[:2] in ('~+', '~-')
            or (here is None and not t.startswith(('/', '~'))))


def partial_why(cmds, progs):
    why = []
    for c in cmds:
        p = progs[c['index']]
        if c.get('funcdef') or (c['words'] and c['words'][0]['text'] == 'function' and not c['words'][0]['quoted']):
            why.append('a function is defined: its body is not read as commands')
        if not p:
            continue
        if p['name'] in ('trap', 'alias') and len(p['args']) > 0:
            why.append('%s keeps a command for later: not read' % p['name'])
        if p['name'] in ('ssh', 'mosh') and len(p['args']) > 1:
            why.append('a command run on another machine (%s): not read' % p['name'])
        if p['name'] in ('source', '.') and p['args']:
            why.append('a script run with %s: its commands are not read' % p['name'])
        if p['name'] in S.SHELLS | {'eval'} and any(a['subst'] for a in p['args']):
            why.append('a script made when it runs (%s with a variable or $(...)): not read' % p['name'])
        if I.why(p, c):
            why.append(I.why(p, c))
    return sorted(set(why))


def bash(command, cwd):
    """-> {read, wrote, ran, asked[, partial, partial_why]} of one Bash command run in cwd (None: not known)."""
    v = B.Steps()
    cmds = S.commands(command)
    if len(cmds) > CMDS_MAX:
        return {'read': [], 'wrote': [], 'ran': [], 'asked': [], 'partial': True,
                'partial_why': ['%d simple commands, more than %d: not read one by one' % (len(cmds), CMDS_MAX)]}
    prepare(cmds)
    deep, lists = blocks(cmds), Lists(cmds)
    progs = {c['index']: S.program(c) for c in cmds}
    effects, pushes = [], []     # (command, the folder after it, how sure, for what); (pushd command, the folder before)
    for c in cmds:
        here = folder_at(lists, c, effects, cwd)
        for w in c['words']:
            op = w.get('op', '')
            if op in ('<', '<>'):
                v.path('read', w, here, op)
            if op in ('>', '>>', '>|', '&>', '&>>', '<>') or (op == '>&' and not w['text'].isdigit() and w['text'] != '-'):
                v.path('wrote', w, here, op)
        p = progs[c['index']]
        if not p:
            continue
        if p['name'] in ('cd', 'pushd', 'popd') and not p['dynamic']:
            a, given, more = cd_target(p)
            if p['name'] == 'popd':
                up = [(e, d) for e, d in pushes if S.reaches(e, c)]
                d = up[-1][1] if up and not given else None
                if up:
                    pushes.remove(up[-1])
            elif a is None:
                d = None if given or p['name'] == 'pushd' else '~'
            elif more or unsure_dir(a, here):
                d = None
            else:
                d = B.join(here, a['text'])
            if p['name'] == 'pushd':
                pushes.append((c, here))
            mode = effect_mode(lists, c, deep, progs)
            effects.append((c, d, mode, cover(lists, c, mode, deep)))
        if p['name'] in NOEFFECT and not p['dynamic']:
            continue
        it = {'name': p['name'] if not p['dynamic'] else p['word']['raw'], 'word': p['word']['raw'] if p['dynamic']
              else p['path'], 'at': p['word']['start'], 'sure': not p['dynamic'] and c['ctx'] != 'eval',
              'args': [a['text'][:ARG_MAX] for a in p['args'][:ARGS_MAX]]}
        if '/' in p['path'] and not p['dynamic']:
            it['path'] = B.join(here, p['path']) if (here is not None or p['path'].startswith(('/', '~'))) else p['path']
        if p['via']:
            it['via'] = list(p['via'])
        if c['ctx'] != 'top':
            it['in'] = c['ctx']
        got = cleared(cmds, c, p, progs)
        if got:
            it['cleared'] = got
        known = not p['dynamic'] and B.program_io(v, p, c, here)
        if not known or 'xargs' in p['via']:
            it['known'] = False
        v.ran.append(it)
    out = {'read': v.read, 'wrote': v.wrote, 'ran': v.ran, 'asked': v.asked}
    why = partial_why(cmds, progs)
    if ARITH.search(command):      # (( i < 3 )), for ((...)): read as a group of commands here (< as a redirection)
        why.append('an arithmetic (( )) is read as commands: nothing in the step is sure')
        for it in v.read + v.wrote + v.ran + v.asked:
            it['sure'] = False
    if why:
        out.update(partial=True, partial_why=why)
    return out
