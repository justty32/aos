# aoscall.py: `aos call X [WORDS...]` -- look at X once, then aos exec or aos req; when both sides answer, neither (exit 2).
# "aos call", "aos call looks at the declaration first" and "aos call chooses once" in aos-spec/base/cmd/req; the lines
# it says in the details of "aos call" there. X's declaration first (aosdeclload, aosdecl), then the files (sides()).
import os
import shlex

import aosaspect
import aosdecl
import aosdeclload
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
    """From the files: (what the exec side rests on, what the req side rests on), each None when that side does not answer."""
    e = exec_side(x, words, env)
    return (os.path.abspath(e) if e else None), req_side(x)


def by_decl(d, k):
    return '"%s" in %s' % (k, os.path.abspath(d.entries[k][1]))


def choose(x, words, env, warn):
    """Chooses, sends and runs nothing -> {'side': 'exec' | 'req' | 'both' | 'none', 'by': 'decl' | 'files', 'exec': what
    the exec side rests on or None, 'req': the same}. X's declaration first: an entry answering on one side or both
    decides; none answering (or no declaration), the files. What is written wrong in the declaration: warn, a line each."""
    d = aosdeclload.load(x, env)
    for p in d.problems if d else ():
        warn(p)
    a = aosdecl.answers(d, words)
    if a['exec'] or a['req']:
        by, e, r = 'decl', a['exec'] and by_decl(d, a['exec']), a['req'] and by_decl(d, a['req'])
    else:
        by, (e, r) = 'files', sides(x, words, env)
    side = 'both' if e and r else 'exec' if e else 'req' if r else 'none'
    return {'side': side, 'by': by, 'exec': e or None, 'req': r or None}


def both_line(x, words, e, r):
    """The line for both sides answering: what each rests on, and the two calls to type instead."""
    c = shlex.join([x] + list(words))
    return one_line('%s answers both ways (exec: %s; req: %s); nothing done, aos call does not choose: '
                    'type aos exec %s or aos req %s' % (x, e, r, c, c))


def chose_line(c):
    """After a side chosen by the declaration could not be sent or run: which entry it was chosen by."""
    return 'aos call chose aos %s by the declaration %s' % (c['side'], c[c['side']])


def main(args, env, say, warn, do_req):
    """aos call X [WORDS...]: chooses once, before anything is sent or run. Only the exec side: aos exec; only the req
    side: aos req (do_req); both: one line, exit 2, nothing sent or run; neither: a folder is 126 (with the aspect
    hint), anything else aos exec. Never the other side after a failure; chosen by the declaration, aos's own failure
    line is followed by chose_line."""
    x, words = args[0], args[1:]
    c = choose(x, words, env, warn)
    if c['side'] == 'both':
        say(both_line(x, words, c['exec'], c['req']))
        return 2
    after = (lambda: say(chose_line(c))) if c['by'] == 'decl' else None
    if c['side'] == 'req':
        return do_req(args, after)
    if c['side'] == 'none' and os.path.isdir(x):
        say('%s takes no requests now and has no exec metatable: it is not running, and there is nothing to run' % x)
        h = aosaspect.hint('call', x, words)
        if h:
            say(h)
        return 126
    rc = aosops.main('exec', args, env)      # back here only when aos itself could not run it
    if after:
        after()
    return rc
