# aos_call.py: `aos call X [WORDS...]` -- look at X once, then aos exec or aos req; when both sides answer, neither (exit 2).
# "aos call" and "aos call chooses once" in aos-spec/base/cmd/req; the lines it says in the details of "aos call" there.
# The side is chosen from the files only (sides()): exactly one side answers, that one; both, the caller names the side.
import os
import shlex

import aos_aspect
import aos_mt
import aos_ops
import aos_req
from aos_wire import one_line


def exec_side(x, words, env):
    """What aos exec X WORDS would run ("aos exec" in aos-spec/base/cmd): the attached program X/<first word>/.exec,
    or X's own (a folder's exec metatable, an executable file). -> the file, or None."""
    a = aos_mt.attached(x, words, env)
    if a:
        return a[0]
    t = aos_mt.exec_target(x, env)
    return t[0] if t else None


def req_side(x):
    """Where aos req X would send ("Find where requests are accepted" in aos-spec/base/cmd/req). -> its name, or None."""
    r = aos_req.find(x)
    if r is None:
        return None
    kind, p = r
    return p if kind == 'sock' else '%sin and %sout' % (p, p)


def sides(x, words, env):
    """From the files: (what the exec side rests on, what the req side rests on), each None when that side does not answer."""
    e = exec_side(x, words, env)
    return (os.path.abspath(e) if e else None), req_side(x)


def choose(x, words, env):
    """Chooses, sends and runs nothing -> {'side': 'exec' | 'req' | 'both' | 'none', 'exec': what the exec side rests
    on or None, 'req': the same}, from the files (sides())."""
    e, r = sides(x, words, env)
    side = 'both' if e and r else 'exec' if e else 'req' if r else 'none'
    return {'side': side, 'exec': e or None, 'req': r or None}


def both_line(x, words, e, r):
    """The line for both sides answering: what each rests on, and the two calls to type instead."""
    c = shlex.join([x] + list(words))
    return one_line('%s answers both ways (exec: %s; req: %s); nothing done, aos call does not choose: '
                    'type aos exec %s or aos req %s' % (x, e, r, c, c))


def main(args, env, say, do_req):
    """aos call X [WORDS...]: chooses once, before anything is sent or run. Only the exec side: aos exec; only the req
    side: aos req (do_req); both: one line, exit 2, nothing sent or run; neither: a folder is 126 (with the aspect
    hint), anything else aos exec. Never the other side after a failure."""
    x, words = args[0], args[1:]
    c = choose(x, words, env)
    if c['side'] == 'both':
        say(both_line(x, words, c['exec'], c['req']))
        return 2
    if c['side'] == 'req':
        return do_req(args)
    if c['side'] == 'none' and os.path.isdir(x):
        say('%s takes no requests now and has no exec metatable: it is not running, and there is nothing to run' % x)
        h = aos_aspect.hint('call', x, words)
        if h:
            say(h)
        return 126
    return aos_ops.main('exec', args, env)      # back here only when aos itself could not run it
