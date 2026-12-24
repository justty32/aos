# aos_call.py: `aos call X [WORDS...]` -- look at X once, then aos exec or aos req; when X's own program and requests both answer, neither (exit 2).
# "aos call" and "aos call chooses once" in aos-spec/base/cmd/req; the lines it says in the details of "aos call" there.
# The side is chosen from the files only (sides()): one side answers, that one; an attached program, it; else both, the caller names the side.
import os
import shlex

import aos_aspect
import aos_box
import aos_mt
import aos_ops
import aos_req
import aos_srv
from aos_wire import one_line


def exec_side(x, words, env):
    """What aos exec X WORDS would run (aos_mt.pick) -> (file, whether it is attached under X: it gets fewer words), or
    (None, False)."""
    got = aos_mt.pick(x, words, env)
    return (got[0], len(got[2]) < len(words)) if got else (None, False)


def req_side(x):
    """Where aos req X would send ("Find where requests are accepted" in aos-spec/base/cmd/req). -> its name, or None."""
    r = aos_req.find(x)
    if r is None:
        return None
    kind, p = r
    return p if kind == 'sock' else '%sin and %sout' % (p, p)


def sides(x, words, env):
    """From the files: (what the exec side rests on, what the req side rests on), each None when that side does not answer."""
    e = exec_side(x, words, env)[0]
    return (os.path.abspath(e) if e else None), req_side(x)


def lost(x, words, env):
    """X shut in a namespace: the path (X/<first word>, or X itself) that by its name has a program of the install, asked when that program
    cannot be used, or None. The agent in there can move the folder away: the words must not become a request because of it. A folder the
    caller stands in has its new name by now: the shell's PWD still has the old one. A link of the caller's own is followed once by hand."""
    hit = aos_box.place(x)
    if not hit or hit[2]:      # hit[2]: nothing is connected to for it
        return None
    at = [hit[0], os.path.abspath(x)]
    if env.get('PWD', '').startswith('/'):
        at.append(os.path.normpath(os.path.join(env['PWD'], x)))      # an absolute x: x once more
    at += [os.path.normpath(os.path.join(p, '..', os.readlink(p))) for p in at if os.path.islink(p)]
    if words and '/' not in words[0]:
        at += [os.path.join(p, words[0]) for p in at]
    return next((p for p in at if aos_box.named(p)), None)


def lost_line(p):
    return one_line('%s is in an instance shut in a namespace and is not the folder the install made there (moved away?): '
                    'its program cannot be run; nothing sent' % p)


def choose(x, words, env):
    """Chooses, sends and runs nothing -> {'side': 'exec' | 'req' | 'both' | 'none' | 'lost', 'exec': what the exec side rests
    on or None, 'req': the same, 'lost': lost() when that is the side}, from the files (sides()). A program attached under X wins over requests: it passes
    every other word on as a request ("Words that need the caller's side" in aos-spec/base/call), so nothing is guessed."""
    e, r = sides(x, words, env)
    side = 'both' if e and r and not exec_side(x, words, env)[1] else 'exec' if e else 'req' if r else 'none'
    gone = lost(x, words, env) if side == 'req' else None
    return {'side': 'lost' if gone else side, 'exec': e or None, 'req': r or None, 'lost': gone}


def both_line(x, words, e, r):
    """The line for both sides answering: what each rests on, and the two calls to type instead."""
    c = shlex.join([x] + list(words))
    return one_line('%s answers both ways (exec: %s; req: %s); nothing done, aos call does not choose: '
                    'type aos exec %s or aos req %s' % (x, e, r, c, c))


def main(args, env, say, do_req):
    """aos call X [WORDS...]: chooses once, before anything is sent or run. Only the exec side (or an attached program): aos exec; only the req
    side: aos req (do_req); both (X's own program): one line, exit 2, nothing sent or run; the program of a shut-in X lost (lost()): 126; neither: a folder is 126 (with the aspect
    hint), anything else aos exec. Never the other side after a failure."""
    x, words = aos_srv.found(args[0]), args[1:]      # a fixed link: the nearest holder, for both sides
    args = [x] + words
    c = choose(x, words, env)
    if c['side'] == 'both':
        say(both_line(x, words, c['exec'], c['req']))
        return 2
    if c['side'] == 'lost':
        say(lost_line(c['lost']))
        return 126
    if c['side'] == 'req':
        return do_req(args)
    if c['side'] == 'none' and os.path.isdir(x) and not aos_mt.shut_why(x, words, env):
        say('%s takes no requests now and has no exec metatable: it is not running, and there is nothing to run' % x)
        h = aos_aspect.hint('call', x, words)
        if h:
            say(h)
        return 126
    return aos_ops.main('exec', args, env)      # back here only when aos itself could not run it
