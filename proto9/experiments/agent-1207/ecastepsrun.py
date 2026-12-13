# ecastepsrun.py: one Bash command of a step read whole, for eca-steps-view (ecasteps.py; README.md, eca-steps) --
# bash(command, cwd) cuts it with ecashell, follows the folder (cd, pushd, popd; a cd that may not have happened makes
# the folder unknown after it), says what each program read, wrote, ran and asked (ecastepsbash.py) and what of the
# environment was cleared for it, and names the parts it did not read (partial).
import ecashell as S
import ecastepsbash as B
from ecastepstable import NOEFFECT, PREFIX

ARGS_MAX, ARG_MAX = 32, 256       # a ran item keeps its first 32 arguments, each to 256 characters
OPEN = {'if', 'while', 'until', 'for', 'case', 'select'}
CLOSE = {'fi', 'done', 'esac'}


def pattern_key(w):
    """A word like $(env | grep -o '^AOS[0-9A-Z_]*') lists the variables whose names start with AOS -> 'AOS*'."""
    if w['subst'] and 'env' in w['raw'] and 'grep' in w['raw']:
        m = PREFIX.search(w['raw'])
        return (m.group(1) if m else '?') + '*'
    return None


def cleared(cmds, c, p):
    """What of the environment is cleared for program p (command c) in this call: {name or 'AOS*' or '*': how}."""
    got = {}
    if p['env']['clear_all']:
        got['*'] = 'env -i'
    for name in p['env']['unset']:
        got[name] = 'env -u'
    up = c['parent']
    while up:      # env -i bash -c '...': what the launching command cleared reaches inside
        q = S.program(up)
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
        q = S.program(e)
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


def chain_head(cmds, c, scope):
    """The command of the list `scope` that c (inside one of its $(...) or groups) belongs to: the next one after c."""
    return next((e for e in cmds if e['index'] >= c['index'] and e['scope'] == scope), c)


def effect_mode(cmds, c, deep):
    """How sure a cd in c is for what comes after: 'sure', 'tail' (only its && chain), 'block' (until its if/for... ends),
    'none'."""
    nxt = next((e for e in cmds if e['index'] > c['index'] and e['scope'] == c['scope']), None)
    np = S.program(nxt) if nxt else None
    if c.get('before') == '||' or (c.get('after') == '||' and not (np and np['name'] in ('exit', 'return'))):
        return 'none'
    if c.get('before') == '&&':
        return 'tail'
    return 'block' if deep[c['index']] else 'sure'


def folder_at(cmds, c, effects, deep, cwd):
    here = cwd
    for e, d, mode in effects:
        if not S.reaches(e, c):
            continue
        if mode == 'sure':
            here = d
            continue
        same = [x for x in cmds if x['scope'] == e['scope'] and x['index'] > e['index']]
        h = chain_head(cmds, c, e['scope']) if c['scope'] != e['scope'] else c
        if mode == 'tail':
            ok, prev = False, e
            for x in same:
                if x['index'] > h['index'] or prev.get('after') != '&&':
                    break
                ok, prev = x is h, x
            here = d if ok else None
        elif mode == 'block':
            end = next((x for x in same if deep[x['index']] < deep[e['index']]), None)
            here = d if end is None or h['index'] < end['index'] else None
        else:
            here = None
    return here


def cd_target(p):
    """The folder word of cd / pushd: options (-P, -L, -e, --) skipped. -> (word or None, given at all)."""
    args, k = p['args'], 0
    while k < len(args) and args[k]['text'].startswith('-') and args[k]['text'] != '-' and not args[k]['subst']:
        k += 1
        if args[k - 1]['text'] == '--':
            break
    return (args[k] if k < len(args) else None), bool(args)


def partial_why(cmds):
    why = []
    for c in cmds:
        p = S.program(c)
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
    return sorted(set(why))


def bash(command, cwd):
    """-> {read, wrote, ran, asked[, partial, partial_why]} of one Bash command run in cwd (None: not known)."""
    v = B.Steps()
    cmds = S.commands(command)
    deep = blocks(cmds)
    effects, pushes = [], []     # (command, the folder after it, how sure); (pushd command, the folder before it)
    for c in cmds:
        here = folder_at(cmds, c, effects, deep, cwd)
        for w in c['words']:
            op = w.get('op', '')
            if op in ('<', '<>'):
                v.path('read', w, here, op)
            if op in ('>', '>>', '>|', '&>', '&>>', '<>') or (op == '>&' and not w['text'].isdigit() and w['text'] != '-'):
                v.path('wrote', w, here, op)
        p = S.program(c)
        if not p:
            continue
        if p['name'] in ('cd', 'pushd', 'popd') and not p['dynamic']:
            a, given = cd_target(p)
            if p['name'] == 'popd':
                up = [(e, d) for e, d in pushes if S.reaches(e, c)]
                d = up[-1][1] if up and not given else None
                if up:
                    pushes.remove(up[-1])
            elif a is None:
                d = None if given or p['name'] == 'pushd' else '~'
            elif a['subst'] or a.get('brace') or a['text'] == '-' or (here is None and not a['text'].startswith(('/', '~'))):
                d = None
            else:
                d = B.join(here, a['text'])
            if p['name'] == 'pushd':
                pushes.append((c, here))
            effects.append((c, d, effect_mode(cmds, c, deep)))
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
        got = cleared(cmds, c, p)
        if got:
            it['cleared'] = got
        known = not p['dynamic'] and B.program_io(v, p, c, here)
        if not known or 'xargs' in p['via']:
            it['known'] = False
        v.ran.append(it)
    out = {'read': v.read, 'wrote': v.wrote, 'ran': v.ran, 'asked': v.asked}
    why = partial_why(cmds)
    if why:
        out.update(partial=True, partial_why=why)
    return out
