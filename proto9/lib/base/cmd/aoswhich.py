# aoswhich.py: `aos which` -- say which metatable an operation would run, or which side `aos call` would choose; runs and sends nothing.
# aos-spec/base/cmd/which ("aos which", "By operation word", "-a", "--any", "which call").
import os
import sys

import aoscall
import aosmt
import aosops

OPWORDS = tuple(aosops.BASE)


def _labels(op, args):
    """[(label, args of one plan)] : one per path (several paths: each on its own)."""
    if op in ('exec', 'wstat', 'mv'):
        return [(' '.join(args[:2] if op != 'exec' else args[:1]), args)]
    opts, paths = aosops.split_args(args)
    if not paths and op in ('stat', 'ls'):
        paths = ['.']
    if not paths:
        return [('', args)]
    return [(p, opts + ['--', p]) for p in paths]


def _has_mt(p, env):
    return any(aosmt.find_mt(d, o, env) for d, o in p['searched'])


def _tail(f, m):
    """' (mapping in <meta>)' when f is what the meta "mapping" m (aosmt.mapped) points at, else ''."""
    return ' (mapping in %s)' % m[1] if m and os.path.abspath(f) == os.path.abspath(m[0]) else ''


def which_one(op, label, args, flag_a, env, say):
    p = aosops.plan(op, args, env)
    k = p['kind']
    if k == 'refuse' and not p['searched'] and p['code'] == 2:
        say(p['msg'])
        return 2
    if flag_a:
        for d, mop in p['searched']:
            m = aosmt.mapped(d, mop)
            for f in aosmt.candidates(d, mop, env):
                print('%s %s%s' % (f, 'yes' if aosmt.usable(f) else 'no', _tail(f, m)))
    elif k == 'mt':
        m = aosmt.mapped(p['dir'], p['mop'])
        print('%s %s: %s%s' % (op, label, os.path.abspath(p['file']), _tail(p['file'], m)))
    elif k == 'refuse':
        print('%s %s: refused (%s)' % (op, label, p['msg']))
    else:
        name = p['argv'][0] if k == 'cmd' else p['name']
        print('%s %s: default (%s)' % (op, label, name))
    return 0 if k == 'mt' or (k == 'refuse' and _has_mt(p, env)) else 1


def which_call(args, env, say, warn):
    """aos which call X [WORDS...]: the side aos call would choose and what it rests on (aoscall.choose), or that it
    would refuse, or nothing. 0: it would send or run; 1: it would not (both sides, neither, or exec by default)."""
    if not args:
        say('which call needs X')
        return 2
    x = args[0]
    c = aoscall.choose(x, args[1:], env, warn)
    s = c['side']
    if s == 'both':
        print('call %s: refused, both ways (exec: %s; req: %s)' % (x, c['exec'], c['req']))
    elif s != 'none':
        print('call %s: %s, by %s%s' % (x, s, 'the declaration ' if c['by'] == 'decl' else '', c[s]))
    elif os.path.isdir(x):
        print('call %s: nothing (no declaration answers, it takes no requests now, and there is nothing to run)' % x)
    else:
        print('call %s: exec, default (%s)' % (x, x))
    sys.stdout.flush()
    return 0 if s in ('exec', 'req') else 1


def main(args, env, say, warn, check_mtpp):
    """aos which ...: misuse is one line and exit 2."""
    def misuse(why):
        say(why)
        return 2
    if args[:1] == ['--any']:
        if len(args) != 2:
            return misuse('which --any needs one folder')
        rc = check_mtpp(env)
        return rc or (0 if any(aosmt.find_mt(args[1], o, env) for o in aosmt.OPS) else 1)
    flag_a = args[:1] == ['-a']
    args = args[1:] if flag_a else args
    if flag_a and args[:1] == ['call']:
        return misuse('which -a does not take call')
    if not args or args[0] not in OPWORDS + ('call',):
        return misuse('which needs a subcommand word: ' + ' '.join(OPWORDS + ('call',)))
    rc = check_mtpp(env)
    if rc:
        return rc
    if args[0] == 'call':
        return which_call(args[1:], env, say, warn)
    op, rest = args[0], args[1:]
    out = 1
    for label, a in _labels(op, rest):
        r = which_one(op, label, a, flag_a, env, say)
        if r == 2:
            return 2
        out = min(out, r)
    sys.stdout.flush()
    return out
