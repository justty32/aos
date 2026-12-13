# ecastepsbash.py: what one Bash command read, wrote, ran and asked (for eca-steps-view, ecasteps.py) -- the command is
# read with ecashell (anchor-1213's lib/shell.lua in Python: a word run as a program vs. data), then each program by
# the table below (README.md, eca-steps: "Bash 怎麼翻"). What it cannot be sure of it says sure: false; a program not in
# the table is listed in ran with known: false (what it read or wrote is not known).
import re

import ecashell as S

NOEFFECT = set('cd pushd popd echo printf true false : test [ [[ ]] export unset set local declare typeset read exit '
               'return shift wait trap pwd let readonly alias unalias shopt break continue umask ulimit hash getopts '
               'fi then do done else elif esac'.split())     # builtins: not listed in ran
QUIET = set('sleep kill ps date whoami id uname hostname seq yes basename dirname expr which type env printenv nproc '
            'free uptime df clear tput tty jobs sync'.split())     # programs known to read and write no file
READERS = set('cat head tail less more wc nl od xxd hexdump strings tac md5sum sha1sum sha256sum sha512sum b2sum '
              'cksum file diff cmp comm paste column fold fmt base64 sort uniq cut rev shuf expand unexpand source . '
              'bat zcat bzcat xzcat'.split())
NAMES = set('ls tree du stat realpath readlink'.split())     # read names of files, not what is in them
GREPS = set('grep egrep fgrep rg ag ack'.split())
WRITERS = set('tee touch mkdir rm rmdir unlink shred truncate'.split())
COPIERS = {'cp': 'read', 'mv': 'wrote', 'ln': None, 'install': 'read'}     # last operand (or -t DIR) written; the others
INTERP = set('python python3 node perl ruby lua lua5.1 lua5.4 luajit bash sh zsh dash ksh'.split())
OPTARG = {     # options that take the next word as their value
    'head': '-n -c', 'tail': '-n -c', 'sort': '-k -t -o -S -T', 'cut': '-d -f -c -b', 'nl': '-w -s', 'od': '-A -t -j -N',
    'xxd': '-s -l -c', 'fold': '-w', 'column': '-s -c', 'base64': '-w', 'uniq': '-f -s -w', 'paste': '-d',
    'diff': '-U -C -L', 'truncate': '-s -r', 'grep': '-e -f -m -A -B -C -d -D --regexp --file --max-count',
    'rg': '-e -f -m -A -B -C -g -t -T -M --glob --type --regexp', 'sed': '-e -f -l --expression --file',
    'awk': '-f -v -F', 'cp': '-t -S --suffix --target-directory',
    'mv': '-t -S --suffix --target-directory', 'ln': '-t -S --suffix --target-directory', 'install': '-m -o -g -t -S',
    'find': '', 'chmod': '--reference', 'git': '-C -c --git-dir --work-tree --namespace',
}
OPTARG = {k: set(v.split()) for k, v in OPTARG.items()}
for _a, _b in (('egrep', 'grep'), ('fgrep', 'grep'), ('ag', 'rg'), ('ack', 'rg'), ('gawk', 'awk'), ('mawk', 'awk')):
    OPTARG[_a] = OPTARG[_b]
JQ2 = {'--arg', '--argjson', '--slurpfile', '--rawfile'}     # jq options with two values
GIT_READ = {'diff', 'show', 'blame'}
GIT_NOREAD = {'--stat', '--numstat', '--shortstat', '--name-only', '--name-status', '--dirstat', '--summary', '--quiet',
              '--check', '--raw', '-s', '--no-patch'}
GIT_WRITE = set('add commit checkout switch restore reset stash merge rebase pull apply rm mv clean cherry-pick revert am '
                'tag init clone'.split())
DEVICES = re.compile(r'/dev/|/proc/self/fd/')
REV = re.compile(r'(HEAD|@|ORIG_HEAD|FETCH_HEAD)|[0-9a-f]{7,}$|main$|master$|origin/')
GLOB = re.compile(r'[*?\[]')
PREFIX = re.compile(r'\^([A-Za-z_][A-Za-z0-9_]*)')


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
        if t in ('', '-') or DEVICES.match(t):
            return
        it = {'by': by, 'sure': sure}
        if w['subst']:
            it.update(path=w['raw'], sure=False)
        elif not t.startswith(('/', '~')) and cwd is None:
            it.update(path=t, sure=False)
        else:
            it['path'] = join(cwd, t)
        if GLOB.search(t) and not w['quoted']:
            it['sure'] = False
        if what:
            it['what'] = what
        lst = getattr(self, kind)
        if it not in lst:
            lst.append(it)


def split(args, optarg=()):
    """-> (options [(text, value word or None)], operands [words]); "--" ends the options."""
    opts, ops, k = [], [], 0
    while k < len(args):
        t = args[k]['text']
        if t == '--':
            ops.extend(args[k + 1:])
            break
        if t.startswith('-') and t != '-' and not args[k]['subst']:
            if t in optarg and k + 1 < len(args):
                opts.append((t, args[k + 1]))
                k += 2
                continue
            opts.append((t, None))
        else:
            ops.append(args[k])
        k += 1
    return opts, ops


def git(v, p, cwd):
    args, k, d = p['args'], 0, cwd
    while k < len(args) and args[k]['text'].startswith('-'):
        o = args[k]['text']
        if o == '-C' and k + 1 < len(args):
            d = None if (d is None and not args[k + 1]['text'].startswith(('/', '~'))) else join(d, args[k + 1]['text'])
        k += 2 if o in OPTARG['git'] else 1
    if k >= len(args):
        return
    sub, rest = args[k]['text'], args[k + 1:]
    if sub in GIT_READ:
        opts, ops = split(rest)
        if any(o.split('=')[0] in GIT_NOREAD for o, _ in opts):
            return
        dash = any(a['text'] == '--' for a in rest)
        after = rest[[a['text'] for a in rest].index('--') + 1:] if dash else []
        paths = after if dash else [w for w in ops if not REV.match(w['text']) and '..' not in w['text']]
        for w in paths:
            last = w['text'].rstrip('/').rsplit('/', 1)[-1]
            v.path('read', w, d, 'git ' + sub, sure=dash or '.' in last or w['text'].endswith('/'))
        if not paths and sub == 'diff':
            v.read.append({'path': d if d is not None else '.', 'by': 'git diff', 'what': 'tree', 'sure': d is not None})
    elif sub in GIT_WRITE:
        _, ops = split(rest, {'-m', '-F', '-b', '-B', '-c', '-C', '--message', '--file', '--author'})
        if '--' in [a['text'] for a in rest]:
            for w in rest[[a['text'] for a in rest].index('--') + 1:]:
                v.path('wrote', w, d, 'git ' + sub)
        else:
            v.wrote.append({'path': d if d is not None else '.', 'by': 'git ' + sub, 'what': 'repo', 'sure': False})


def aos(v, p):
    a = p['args']
    if not a:
        return
    sub = a[0]['text']
    if sub == 'req' and len(a) > 1:
        words = [w['text'] for w in a[2:]]
        it = {'to': a[1]['raw'] if a[1]['subst'] else a[1]['text'], 'via': 'aos req', 'what': ' '.join(words[:3])[:200],
              'sure': not a[1]['subst']}
        if words[:3] == ['agent', 'mail', 'send']:
            to = next((a[k + 1] for k in range(2, len(a) - 1) if a[k]['text'] == '--to'), None)
            it.update(via='mail', to=to['text'] if to else '(reply: its sender)', sure=bool(to) and not to['subst'])
        v.asked.append(it)
    elif sub in ('read', 'cat'):
        for w in a[1:]:
            v.path('read', w, '/', 'aos ' + sub)
    elif sub in ('write', 'create', 'touch', 'mkdir', 'remove', 'rm', 'wstat', 'mv'):
        for w in a[1:]:
            if not w['text'].startswith('-') and '=' not in w['text']:
                v.path('wrote', w, '/', 'aos ' + sub)


def program_io(v, p, c, cwd):
    """What the program p (in command c) read and wrote, by its name. -> False when it is not in the table."""
    n, args = p['name'], p['args']
    if n in QUIET:
        return True
    opts, ops = split(args, OPTARG.get(n, ()))
    flags = {o for o, _ in opts}
    if n in READERS:
        if n == 'uniq' and len(ops) > 1:
            v.path('wrote', ops[1], cwd, n)
            ops = ops[:1]
        for o, val in opts:
            if o == '-o' and val and n == 'sort':
                v.path('wrote', val, cwd, n)
        for w in ops:
            if not w['text'].isdigit():
                v.path('read', w, cwd, n)
    elif n in NAMES:
        for w in ops or [{'text': '.', 'raw': '.', 'subst': False, 'quoted': True}]:
            v.path('read', w, cwd, n, what='names')
    elif n in GREPS:
        given = flags & {'-e', '-f', '--regexp', '--file'} or any(o.startswith(('--regexp=', '--file=')) for o in flags)
        files = ops if given else ops[1:]
        for w in files:
            v.path('read', w, cwd, n)
        if not files and (n in ('rg', 'ag', 'ack') or flags & {'-r', '-R', '--recursive'} or
                          any(o.startswith('-') and not o.startswith('--') and ('r' in o or 'R' in o) for o in flags)):
            v.read.append({'path': cwd if cwd is not None else '.', 'by': n, 'what': 'tree', 'sure': cwd is not None})
    elif n == 'sed':
        inplace = any(o == '--in-place' or o.startswith(('-i', '--in-place=')) for o in flags)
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
        for w in ops:
            v.path('wrote', w, cwd, n)
    elif n in ('chmod', 'chown', 'chgrp'):
        for w in (ops if any(o.startswith('--reference') for o in flags) else ops[1:]):
            v.path('wrote', w, cwd, n)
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
        git(v, p, cwd)
    elif n == 'aos':
        aos(v, p)
    elif n in INTERP:
        has_c = any(o in ('-c', '-e') or (n in S.SHELLS and S.DASH_C.match(o)) for o in flags)
        if ops and not has_c:
            v.path('read', ops[0], cwd, n + ' (runs it)')
            return False
        return n in S.SHELLS and (has_c or bool(c['heredocs']))
    else:
        return False
    return True
