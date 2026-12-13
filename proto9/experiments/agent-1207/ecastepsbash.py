# ecastepsbash.py: what one program of a Bash command read, wrote, ran and asked (for eca-steps-view; ecastepsrun.py
# walks the command) -- each program by the table (ecastepstable.py; git and aos in ecastepsgit.py; README.md,
# eca-steps: "Bash 怎麼翻"). What it cannot be sure of it says sure: false (a path from a variable, a glob, a {a,b}, the
# word after an option it does not know); a program not in the table is listed in ran with known: false.
import ecashell as S
from ecastepstable import (COPIERS, DEVICES, GLOB, GREPS, INTERP, JQ2, LONG_NOARG, NAMES, NOARG, OPTARG, QUIET,
                           READERS, STOP_AT, WRITERS)


def norm(p):
    """Fold . and .. (no file system access), as anchor-1213's events.norm."""
    out = []
    for part in p.split('/'):
        if part == '..':
            if out and out[-1] not in ('..', '~'):
                out.pop()
            elif not p.startswith('/'):
                out.append('..')
        elif part not in ('', '.'):
            out.append(part)
    return ('/' if p.startswith('/') else '') + '/'.join(out)


def join(d, p):
    if p.startswith(('/', '~')) or not d:
        return norm(p)
    return norm(d + '/' + p)


class Steps:
    """One Bash command's view: read, wrote, ran, asked (lists of items)."""

    def __init__(self):
        self.read, self.wrote, self.ran, self.asked = [], [], [], []

    def path(self, kind, w, cwd, by, what=None, sure=True):
        t = w['text']
        if t in ('', '-') or DEVICES.match(t) or w.get('procsub'):
            return
        it = {'by': by, 'sure': sure}
        if w.get('repl'):      # xargs -I{}: the word its input goes in, not a file
            it.update(path=t, sure=False, known=False)
        elif w['subst']:
            it.update(path=w['raw'], sure=False)
        elif not t.startswith(('/', '~')) and cwd is None:
            it.update(path=t, sure=False)
        else:
            it['path'] = join(cwd, t)
        if (GLOB.search(t) and not w['quoted']) or w.get('brace') or w.get('doubt'):
            it['sure'] = False
        if what:
            it['what'] = what
        lst = getattr(self, kind)
        if it not in lst:
            lst.append(it)


def _value(w, text):
    return dict(w, text=text, raw=text if not w['subst'] else w['raw'])


def split(args, optarg=(), prog=None):
    """-> (options [(name, value word or None)], operands [words]); "--" ends the options. --name=V and -nV (when -n
    takes a value) give their value; for a program in NOARG, the word after an option it does not know gets doubt."""
    opts, ops, k, doubt = [], [], 0, False
    known = NOARG.get(prog)
    while k < len(args):
        w = args[k]
        t = w['text']
        if t == '--':
            ops.extend(args[k + 1:])
            break
        if not (t.startswith('-') and t != '-' and not w['subst']):
            ops.append(dict(w, doubt=True) if doubt else w)
            doubt = False
            k += 1
            continue
        doubt = False
        name = t.split('=', 1)[0]
        if t.startswith('--'):
            if '=' in t:
                opts.append((name, _value(w, t.split('=', 1)[1])))
            elif t in optarg and k + 1 < len(args):
                opts.append((t, args[k + 1]))
                k += 1
            else:
                opts.append((t, None))
                doubt = known is not None and t not in LONG_NOARG
        elif t in optarg and k + 1 < len(args):
            opts.append((t, args[k + 1]))
            k += 1
        elif t[:2] in optarg and len(t) > 2:
            opts.append((t[:2], _value(w, t[2:])))
        else:
            opts.append((t, None))
            for j, ch in enumerate(t[1:], 1):
                if ch in STOP_AT.get(prog, ''):
                    break
                if '-' + ch in optarg:      # -rt DIR: t takes the rest or the next word
                    if j + 1 < len(t):
                        opts.append(('-' + ch, _value(w, t[j + 1:])))
                    elif k + 1 < len(args):
                        opts.append(('-' + ch, args[k + 1]))
                        k += 1
                    break
                if known is not None and ch not in known:
                    doubt = True
        k += 1
    return opts, ops


def program_io(v, p, c, cwd):
    """What the program p (in command c) read and wrote, by its name. -> False when it is not in the table."""
    n, args = p['name'], p['args']
    if n in QUIET:
        return True
    if p.get('repl'):
        args = [dict(a, repl=True) if p['repl'] in a['text'] else a for a in args]
    opts, ops = split(args, OPTARG.get(n, ()), n)
    flags = {o for o, _ in opts}
    if n in READERS:
        if n == 'uniq' and len(ops) > 1:
            v.path('wrote', ops[1], cwd, n)
            ops = ops[:1]
        for o, val in opts:
            if o in ('-o', '--output') and val and n == 'sort':
                v.path('wrote', val, cwd, n)
        for w in ops:
            if not w['text'].isdigit():
                v.path('read', w, cwd, n)
    elif n in NAMES:
        for w in ops or [{'text': '.', 'raw': '.', 'subst': False, 'quoted': True}]:
            v.path('read', w, cwd, n, what='names')
    elif n in GREPS:
        given = flags & {'-e', '-f', '--regexp', '--file'}
        files = ops if given else ops[1:]
        for w in files:
            v.path('read', w, cwd, n)
        if not files and (n in ('rg', 'ag', 'ack') or flags & {'-r', '-R', '--recursive'} or
                          any(o.startswith('-') and not o.startswith('--') and ('r' in o or 'R' in o) for o in flags)):
            v.read.append({'path': cwd if cwd is not None else '.', 'by': n, 'what': 'tree', 'sure': cwd is not None})
    elif n == 'sed':
        inplace = any(o.startswith('--in-place') or (o[:1] == '-' and o[1:2] != '-' and 'i' in o.split('e')[0].split('f')[0])
                      for o in flags)
        files = ops if flags & {'-e', '-f', '--expression', '--file'} else ops[1:]
        for w in files:
            v.path('read', w, cwd, n)
            if inplace:
                v.path('wrote', w, cwd, 'sed -i')
    elif n in ('awk', 'gawk', 'mawk'):
        for w in (ops if '-f' in flags else ops[1:]):
            if '=' not in w['text']:
                v.path('read', w, cwd, n)
    elif n == 'jq':
        k, words, prog_file = 0, [], False
        while k < len(args):
            t = args[k]['text']
            if t in JQ2:
                if t in ('--slurpfile', '--rawfile') and k + 2 < len(args):
                    v.path('read', args[k + 2], cwd, n)
                k += 3
            elif t in ('-f', '--from-file'):
                prog_file = True
                if k + 1 < len(args):
                    v.path('read', args[k + 1], cwd, n)
                k += 2
            else:
                if t == '-' or not t.startswith('-'):
                    words.append(args[k])
                k += 2 if t == '--indent' else 1
        for w in (words if prog_file else words[1:]):
            v.path('read', w, cwd, n)
    elif n in WRITERS:
        for o, val in opts:
            if o in ('-r', '--reference') and val and n in ('touch', 'truncate'):
                v.path('read', val, cwd, n)
        for w in ops:
            v.path('wrote', w, cwd, n)
    elif n in ('chmod', 'chown', 'chgrp'):
        for w in (ops if any(o.startswith('--reference') for o in flags) else ops[1:]):
            v.path('wrote', w, cwd, n)
    elif n == 'install' and flags & {'-d', '--directory'} or n == 'install' and any(
            o[:1] == '-' and o[1:2] != '-' and 'd' in o for o in flags):
        for w in ops:
            v.path('wrote', w, cwd, 'install -d')
    elif n in COPIERS:
        to = next((val for o, val in opts if o in ('-t', '--target-directory') and val), None)
        srcs = ops if to else ops[:-1]
        to = to or (ops[-1] if len(ops) > 1 else None)
        if to:
            v.path('wrote', to, cwd, n)
        for w in srcs:
            if COPIERS[n]:
                v.path(COPIERS[n], w, cwd, n)
    elif n == 'dd':
        for w in ops:
            for key, kind in (('if=', 'read'), ('of=', 'wrote')):
                if w['text'].startswith(key):
                    v.path(kind, dict(w, text=w['text'][3:]), cwd, n)
    elif n == 'find':
        k, roots = 0, []
        while k < len(args) and args[k]['text'] in ('-L', '-H', '-P'):
            k += 1
        while k < len(args) and not args[k]['text'].startswith(('-', '(', '!')):
            roots.append(args[k])
            k += 1
        for w in roots or [{'text': '.', 'raw': '.', 'subst': False, 'quoted': True}]:
            v.path('read', w, cwd, n, what='names')
            if '-delete' in [a['text'] for a in args]:
                v.path('wrote', w, cwd, 'find -delete', sure=False)
        for j, a in enumerate(args[:-1]):
            if a['text'] in ('-exec', '-execdir', '-ok', '-okdir'):
                x = args[j + 1]
                v.ran.append({'name': S.basename(x['text']), 'word': x['text'], 'at': x['start'], 'sure': False,
                              'via': ['find ' + a['text']], 'known': False})
    elif n == 'git':
        return G.git(v, p, cwd)
    elif n == 'aos':
        G.aos(v, p)
    elif n in INTERP:
        has_c = any(o in ('-c', '-e') or (n in S.SHELLS and S.DASH_C.match(o)) for o in flags)
        if ops and not has_c:
            v.path('read', ops[0], cwd, n + ' (runs it)')
            return False
        return n in S.SHELLS and (has_c or bool(c['heredocs']))
    else:
        return False
    return True


import ecastepsgit as G  # noqa: E402 -- it imports join and split from here
