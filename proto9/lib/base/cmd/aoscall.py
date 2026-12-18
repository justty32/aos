# aoscall.py: `aos call X [WORDS...]` -- look at X once, then aos exec or aos req; when both sides answer, neither (exit 2).
# "aos call" and "aos call chooses once" in aos-spec/base/cmd/req; the lines it says in "aos call" of aos-spec/base/cmd/main-detail.
# Today the sides are seen from files only (sides()); X's declaration, when there is one, goes in front of that later.
import os
import shlex

import aosaspect
import aosmt
import aosops
import aosreq
from aoswire import one_line


def exec_side(x, words, env):
    """What aos exec X WORDS would run ("aos exec" in aos-spec/base/cmd): the attached program X/<first word>/.exec,
    or X's own (a folder's exec metatable, an executable file). -> the file, or None."""
    a = aosmt.attached(x, words, env)
    if a:
        return a[0]
    t = aosmt.exec_target(x, env)
    return t[0] if t else None


def req_side(x):
    """Where aos req X would send ("Find where requests are accepted" in aos-spec/base/cmd/req). -> its name, or None."""
    r = aosreq.find(x)
    if r is None:
        return None
    kind, p = r
    return p if kind == 'sock' else '%sin and %sout' % (p, p)


def sides(x, words, env):
    """(what the exec side rests on, what the req side rests on), each None when that side does not answer."""
    return exec_side(x, words, env), req_side(x)


def both_line(x, words, e, r):
    """The line for both sides answering: what each rests on, and the two calls to type instead."""
    c = shlex.join([x] + list(words))
    return one_line('%s answers both ways (exec: %s; req: %s); nothing done, aos call does not choose: '
                    'type aos exec %s or aos req %s' % (x, os.path.abspath(e), r, c, c))


def main(args, env, say, do_req):
    """aos call X [WORDS...]: chooses once, before anything is sent or run. Only the exec side: aos exec; only the req
    side: aos req (do_req); both: one line, exit 2, nothing sent or run; neither: a folder is 126 (with the aspect
    hint), anything else aos exec. Never the other side after a failure."""
    x, words = args[0], args[1:]
    e, r = sides(x, words, env)
    if e and r:
        say(both_line(x, words, e, r))
        return 2
    if r:
        return do_req(args)
    if e is None and os.path.isdir(x):
        say('%s takes no requests now and has no exec metatable: it is not running, and there is nothing to run' % x)
        h = aosaspect.hint('call', x, words)
        if h:
            say(h)
        return 126
    return aosops.main('exec', args, env)
