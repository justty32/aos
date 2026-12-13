# ecastepsinterp.py: what an interpreter call of a Bash step reads (eca-steps-view; ecastepsbash.py calls run(); README.md,
# eca-steps) -- python / node / perl / ruby / lua by their option tables: -c / -e CODE (code on the command line: no
# script), -m MODULE (runs a module: no file read, the words after it are its arguments), options that take a value
# (-W ignore, -X dev, -r ts-node/register, -I lib: the value is not the script), flags; the first word after them is the
# script (read; sure false when an option not in the table came before it). sh / bash / zsh by ecashell.shell_args:
# -c STRING (its commands are read as commands), a script file (read; what it runs is not known: partial), stdin (a
# here-document is read as commands; a pipe is not known: partial). An interpreter is always known: false (what the
# code does is not read), except a shell whose commands are all read.
import ecashell as S

TABLE = {     # code: options whose value is code; module: runs a module; arg: take a value (glued or the next word);
    # opt: take the rest of the word as a value, if any (perl -i.bak); flags: one-letter options with no value; long:
    # long options with no value (or always written --name=value)
    'python': {'code': '-c', 'module': '-m', 'arg': '-W -X --check-hash-based-pycs', 'opt': '', 'flags': 'bBdEhiIOPqsSuvVx?',
               'long': '--help --version --help-env --help-xoptions --help-all'},
    'node': {'code': '-e --eval -p --print', 'module': '', 'arg': '-r --require --import --loader --experimental-loader -C '
             '--conditions --input-type --inspect-port --title --env-file --redirect-warnings --stack-trace-limit '
             '--icu-data-dir --openssl-config --diagnostic-dir --report-dir', 'opt': '', 'flags': 'ic',
             'long': '--inspect --inspect-brk --trace-warnings --no-warnings --enable-source-maps --expose-gc --test '
             '--watch --check --interactive --abort-on-uncaught-exception --trace-uncaught --throw-deprecation '
             '--no-deprecation --pending-deprecation --preserve-symlinks --experimental-vm-modules --version --help '
             '--experimental-strip-types --max-old-space-size --stack-size --max-semi-space-size'},
    'perl': {'code': '-e -E', 'module': '', 'arg': '-I -M -m', 'opt': '-i -l -0 -x -d -D -C -F', 'flags': 'wWXnpasTtcUvuS',
             'long': '--help --version'},
    'ruby': {'code': '-e', 'module': '', 'arg': '-I -r -C -E -F', 'opt': '-i -0 -x -W -T -K', 'flags': 'wvdnpaslcUyS',
             'long': '--verbose --version --help --disable-gems --enable-frozen-string-literal --jit --yjit'},
    'lua': {'code': '-e', 'module': '', 'arg': '-l', 'opt': '', 'flags': 'ivEW', 'long': ''},
}
TABLE = {k: {f: set(v.split()) if f != 'flags' else set(v) for f, v in t.items()} for k, t in TABLE.items()}
NAMES = {'python': 'python python3 python2 pypy pypy3', 'node': 'node nodejs', 'perl': 'perl', 'ruby': 'ruby',
         'lua': 'lua lua5.1 lua5.2 lua5.3 lua5.4 luajit'}
KIND = {n: k for k, v in NAMES.items() for n in v.split()}


def kind(name):
    if name in KIND:
        return KIND[name]
    return 'python' if name.startswith('python3.') or name.startswith('python2.') else None


def interp(name, args):
    """-> {"script": the word of the script or None, "code": code given, "module": a module name or None, "stdin",
    "doubt": an option not in the table came first, "seen": the one-letter options given, "rest": the words after}."""
    t, k, doubt, seen = TABLE[kind(name)], 0, False, set()
    out = {'script': None, 'code': False, 'module': None, 'stdin': False}

    def done(**kw):
        out.update(kw, doubt=doubt, seen=seen)
        return out
    while k < len(args):
        a, w = args[k], args[k]['text']
        if a['subst']:
            break
        if w == '-':
            return done(stdin=True, rest=args[k + 1:])
        if w == '--':
            k += 1
            break
        if w.startswith('--'):
            name = w.split('=', 1)[0]
            if name in t['code']:
                return done(code=True, rest=args[k + (1 if '=' in w else 2):])
            if name in t['arg']:
                k += 1 if '=' in w else 2
                continue
            doubt = doubt or name not in t['long']
            k += 1
            continue
        if not (w.startswith('-') and len(w) > 1):
            break
        k += 1
        for j in range(1, len(w)):
            o, rest = '-' + w[j], w[j + 1:]
            seen.add(w[j])
            if o in t['code']:
                return done(code=True, rest=args[k + (0 if rest else 1):])
            if o in t['module']:
                mod = rest or (args[k]['text'] if k < len(args) else '')
                return done(module=mod, rest=args[k + (0 if rest else 1):])
            if o in t['arg']:
                k += 0 if rest else 1
                break
            if o in t['opt']:
                break
            if w[j] not in t['flags']:
                doubt = True
    if k >= len(args):
        return done(stdin=True, rest=[])
    return done(script=args[k], rest=args[k + 1:])


def run(v, p, c, cwd):
    """What the interpreter call p (command c) read -> known (True only for a shell whose commands are all read)."""
    n, args = p['name'], p['args']
    if n in S.SHELLS:
        how = S.shell_args(args)
        if how['c'] is not None:
            return True
        if how['script'] is not None:
            v.path('read', args[how['script']], cwd, n + ' (runs it)', sure=not how['doubt'])
            return False
        return bool(c['heredocs'])
    if kind(n) is None:
        return False
    r = interp(n, args)
    if r['script'] is not None:
        v.path('read', r['script'], cwd, n + ' (runs it)', sure=not r['doubt'])
    elif r['code'] and kind(n) in ('perl', 'ruby') and r['seen'] & set('np'):      # perl -pi -e '...' f: reads f
        for w in r['rest']:
            v.path('read', w, cwd, n, sure=not r['doubt'])
            if 'i' in r['seen']:
                v.path('wrote', w, cwd, n + ' -i', sure=not r['doubt'])
    return False


def why(p, c):
    """Why the step is partial because of this shell call (a script file, a script on a pipe), or None."""
    if p['name'] not in S.SHELLS or p['dynamic']:
        return None
    how = S.shell_args(p['args'])
    if how['script'] is not None:
        return 'a script file run by %s: its commands are not read' % p['name']
    if how['stdin'] and not c['heredocs']:
        return 'a script %s reads from stdin (a pipe, < F): its commands are not read' % p['name']
    return None
