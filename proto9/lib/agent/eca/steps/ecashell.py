# ecashell.py: reads a bash command line well enough to tell "this word is run as a program" from "this word is data".
# Data is an argument, a quoted string, a comment, a here-document fed to cat; the rules are those of a lib/shell.lua it was
# rewritten from in Python for eca-steps-view (ecasteps.py). Not a full bash parser; what it cannot tell the callers
# mark partial or sure: false. More than shell.lua: a redirection's target word keeps its operator ("op": ">", ">>",
# "<", "<<<", ">&", "&>", ...), so a writer can tell `> f` (writes f) from `< f` (reads f); and what ecashellparse.py
# and ecashellword.py list (case, <(...), $(...) in a here-document, $X in double quotes is subst, {a,b} is brace).
# commands(src) -> list of simple commands in the order bash would start them (a $(...) before the command it sits in;
#   the inside of `bash -c '...'`, `eval '...'` and a here-document fed to bash/sh right after that command). Each:
#   {"words": [{text, raw, start, quoted, subst, redir, op, brace?, procsub?}...], "scope": "0" | "0/3"..., "sub": bool
#    (runs in a subshell of its own: part of a pipeline, or ended by &), "ctx": "top"|"subst"|"group"|"sh-c"|"eval"|
#    "heredoc-sh", "heredocs": [{body, start, delim, expand}], "index": k, "parent": the bash/sh/eval command it came
#    from (None at the top), "before" / "after": the operator before and after it}; nesting past DEPTH_MAX: TooDeep.
#   start is the UTF-8 byte offset in src counted from 1 (as in shell.lua).
# program(cmd) -> None (not a program call) or {name, path, word, args, env: {clear_all, unset, assign}, via, dynamic,
#   repl (xargs -I / -i / --replace / -J's word)}
# shell_args(args) -> how sh / bash / zsh is called: -c STRING, a script file, or stdin (also bash -e x.sh)
import re

from ecashellparse import DEPTH_MAX, TooDeep, parse  # noqa: F401 (TooDeep: for the callers)


KEYWORD = set('if then else elif do while until ! { } fi done esac'.split())
NOCALL = set('for case select function'.split())
WRAP = {     # wrapper programs: they run the rest of their words. arg = options that take the next word as value
    'sudo': {'arg': set('-u -g -p -C -h -U -r -t -D -R'.split())}, 'doas': {'arg': {'-u', '-C'}},
    'env': {'arg': {'-u', '-C', '-S'}, 'env': True}, 'timeout': {'arg': {'-k', '-s'}, 'extra': 1},
    'nohup': {}, 'exec': {'arg': {'-a'}}, 'builtin': {}, 'nice': {'arg': {'-n'}}, 'ionice': {'arg': {'-c', '-n', '-p'}},
    'setsid': {}, 'stdbuf': {'arg': {'-i', '-o', '-e'}}, 'unbuffer': {}, 'chronic': {}, 'time': {'arg': {'-f', '-o'}},
    'command': {'stop': {'-v', '-V'}}, 'xargs': {'arg': set('-I -J -n -P -d -L -s -E -a'.split())},
    'watch': {'arg': {'-n', '-d'}},
}
ASSIGN = re.compile(r'[A-Za-z_][A-Za-z0-9_]*=')


def basename(p):
    return p.rsplit('/', 1)[-1]


def program(cmd):
    words = [w for w in cmd['words'] if not w.get('redir')]
    env = {'clear_all': False, 'unset': set(), 'assign': {}}
    via, k, repl = [], 0, None
    while k < len(words):
        w = words[k]
        t = w['text']
        if not w['quoted'] and t in KEYWORD:
            k += 1
        elif not w['quoted'] and t in NOCALL:
            return None
        elif ASSIGN.match(w['raw']):
            env['assign'][w['raw'].split('=', 1)[0]] = t.split('=', 1)[1] if '=' in t else ''
            k += 1
        else:
            b = basename(t)
            wr = None if w['subst'] else WRAP.get(b)
            if wr is None:
                return {'name': b, 'path': t, 'word': w, 'args': words[k + 1:], 'env': env, 'via': via,
                        'dynamic': w['subst'], 'repl': repl}
            via.append(b)
            k += 1
            while k < len(words):     # the wrapper's own options
                o = words[k]['text']
                if o in wr.get('stop', ()):
                    return None
                if b == 'xargs' and o.startswith(('-I', '-J', '-i', '--replace')):     # the word its input goes in
                    repl = (words[k + 1]['text'] if o in ('-I', '-J') and k + 1 < len(words) else o[2:] if o[:2] != '--'
                            and len(o) > 2 else o.split('=', 1)[1] if '=' in o else '{}') or '{}'
                if wr.get('env') and o in ('-i', '-', '--ignore-environment'):
                    env['clear_all'] = True
                    k += 1
                elif wr.get('env') and o == '-u' and k + 1 < len(words):
                    env['unset'].add(words[k + 1]['text'])
                    k += 2
                elif wr.get('env') and o.startswith('--unset='):
                    env['unset'].add(o.split('=', 1)[1])
                    k += 1
                elif wr.get('env') and o.startswith('-u') and len(o) > 2:
                    env['unset'].add(o[2:])
                    k += 1
                elif wr.get('env') and ASSIGN.match(o):
                    env['assign'][o.split('=', 1)[0]] = o.split('=', 1)[1]
                    k += 1
                elif o == '--':
                    k += 1
                    break
                elif o.startswith('-') and len(o) > 1:
                    k += 2 if o in wr.get('arg', ()) else 1
                else:
                    break
            k += wr.get('extra', 0)     # timeout's DURATION
            if k >= len(words):         # `env` alone, `nohup` alone: the wrapper itself runs
                return {'name': b, 'path': t, 'word': w, 'args': [], 'env': env, 'via': via, 'dynamic': False,
                        'repl': repl}
    return None


SHELLS = set('bash sh zsh dash ksh'.split())
SH_FLAGS = set('abefhiklmnprtuvxBCDEHPTV')      # one-letter options of sh/bash/zsh that take no value (c, s, o, O apart)
SH_LONG = set('--login --norc --noprofile --posix --restricted --verbose --noediting --debugger --dump-strings '
              '--dump-po-strings --pretty-print --no-rcs --no-globalrcs --version --help'.split())
SH_LONG_ARG = {'--rcfile', '--init-file'}


def shell_args(args):
    """The words of sh / bash / zsh ... -> {"c": index of the command string (-c: the first word after the options) or
    None, "script": index of the script file or None, "stdin": the script comes on stdin (no -c and no file, or -s),
    "doubt": an option it does not know (what follows may be read wrong)}. -o NAME / +o NAME take a value; -e -x -u...
    do not (bash -e script.sh: script.sh is the script, not a command string)."""
    k, cflag, sflag, doubt = 0, False, False, False
    while k < len(args):
        a, t = args[k], args[k]['text']
        if a['subst'] or t == '-':
            sflag = sflag or t == '-'
            break
        if t == '--':
            k += 1
            break
        if t.startswith('--'):
            doubt = doubt or t.split('=', 1)[0] not in SH_LONG | SH_LONG_ARG
            k += 2 if t in SH_LONG_ARG else 1
            continue
        if not (t[:1] in '-+' and len(t) > 1):
            break
        k += 1
        for ch in t[1:]:
            if ch == 'c' and t[0] == '-':
                cflag = True
            elif ch == 's':
                sflag = True
            elif ch in 'oO':
                k += 1
            elif ch not in SH_FLAGS:
                doubt = True
    first = k if k < len(args) and args[k]['text'] != '-' else None
    if cflag:
        return {'c': first, 'script': None, 'stdin': False, 'doubt': doubt}
    return {'c': None, 'script': None if sflag else first, 'stdin': sflag or first is None, 'doubt': doubt}


def _expand(lst, st, out, depth=0):
    if depth > DEPTH_MAX:
        raise TooDeep('bash -c / eval inside each other deeper than %d' % DEPTH_MAX)
    for cmd in lst:
        out.append(cmd)
        p = program(cmd)
        inner = None
        if p and not p['dynamic'] and p['name'] in SHELLS:
            how = shell_args(p['args'])
            if how['c'] is not None:
                s = p['args'][how['c']]
                inner, ibase, ictx = s['text'], s['start'] + (1 if s['raw'][:1] in ('"', "'") else 0), 'sh-c'
            elif how['stdin'] and cmd['heredocs']:
                h = cmd['heredocs'][0]
                inner, ibase, ictx = h['body'], h['start'], 'heredoc-sh'
        elif p and not p['dynamic'] and p['name'] == 'eval' and p['args']:
            s = p['args'][0]
            inner = ' '.join(a['text'] for a in p['args'])
            ibase, ictx = s['start'] + (1 if s['raw'][:1] in ('"', "'") else 0), 'eval'
        if inner is not None:
            st['n'] += 1
            sub = parse(inner, ibase - 1, cmd['scope'] + '/' + str(st['n']), ictx, st, [])
            for c in sub:
                c['parent'] = c['parent'] or cmd
            _expand(sub, st, out, depth + 1)
    return out


def commands(src):
    st = {'n': 0}
    out = _expand(parse(src, 0, '0', 'top', st, []), st, [])
    pos = None
    if not src.isascii():      # offsets in UTF-8 bytes, as shell.lua counts them
        pos, b = [1], 1
        for ch in src:
            b += len(ch.encode('utf-8', 'surrogatepass'))
            pos.append(b)
    for k, c in enumerate(out, 1):
        c['index'] = k
        if pos:
            for w in c['words'] + c['heredocs']:
                w['start'] = pos[min(w['start'] - 1, len(pos) - 1)]
    return out


def reaches(earlier, later):
    """What an earlier command did to the environment (unset, cd) reaches a later one only when the earlier one ran in
    the same shell or a parent of it, and not in a subshell of its own."""
    if earlier['sub'] or earlier['index'] >= later['index']:
        return False
    a, b = earlier['scope'], later['scope']
    return a == b or b.startswith(a + '/')
