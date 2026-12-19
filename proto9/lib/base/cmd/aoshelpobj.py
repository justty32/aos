# aoshelpobj.py: `aos help X [WORDS...]` -- look at X once, ask both sides (the request "help", the exec metatable run with "help"), print each answer under its header.
# "aos help" in aos-spec/base/cmd/help, "help" in aos-spec/base/call. Order: the request side first, then the exec side; what is attached under X sorted by name. Runs at
# most one request and one program, each for at most WAIT seconds; a tool (a folder with tooldef.json) is never run,
# its tooldef.json is read; a file is never run; nothing is started (no kernel, no start, no wake). X taking no
# requests now and having a .decl: the request side's lines come from the declaration (aosdeclload, aosdecl), under a header saying so;
# what is said of tools and attached programs: aoshelpatt.
import os
import shlex

import aosdecl
import aosdeclload
import aosmt
import aosreq
from aoshelpatt import attached_lines, is_tool, tool_row
from aosquick import TIMED_OUT, WAIT, run_quick

OK, NOTHING, WRONG = 0, 1, 2      # at least one answer; X is there but nothing answered; a wrong call or word


def header(verb, x, words):
    """The line a group starts with: the call typed, with help put back as req or exec."""
    return '# aos %s %s\n' % (verb, shlex.join([x] + list(words)))


def run_help(f, obj, words, env):
    """Run f (the exec metatable of obj) with "help" and words, as aos exec would (aosquick) -> (exit code, its stdout)."""
    return run_quick([f, 'help'] + list(words), aosmt.exec_env(env, obj))


def exec_side(x, words, env):
    """-> (header, kind, payload) or None: kind 'run' (payload (file, obj, words)), 'text' (lines to print as they are),
    'attached' (X cannot be called itself; the lines of what is attached), 'file' (a sentence: files are never run)."""
    if not os.path.isdir(x):
        if not os.path.isfile(x) or aosreq.is_sock(x):      # a sock is asked on the request side only
            return None
        if os.access(x, os.X_OK):
            return None, 'file', '%s is a file: run it with aos exec %s; what it takes is its own contract' % (x, x)
        return None, 'file', '%s is a file: read it with aos read %s' % (x, x)
    f = aosmt.find_mt(x, 'exec', env)
    if f:
        if is_tool(x):
            return header('exec', x, []), 'text', '%s\t%s\n' % tool_row(x) if not words else ''
        return header('exec', x, words), 'run', (f, os.path.abspath(x), words)
    if not words:
        return header('exec', x, []), 'attached', attached_lines(x, env)
    a = aosmt.attached(x, words, env)
    if a is None:
        return None
    if is_tool(a[1]):
        return header('exec', x, words[:1]), 'text', '%s\t%s\n' % tool_row(a[1]) if not words[1:] else ''
    return header('exec', x, words), 'run', (a[0], a[1], words[1:])


def decl_group(x, words, env, warn):
    """X takes no requests now: the request side's group from X's declaration ("aos help when X takes no requests"),
    its header saying so; '' when X declares nothing for the request side at these words."""
    d = aosdeclload.load(x, env)
    if d is None or aosdeclload.find(x, env) is None:      # a tool folder's tooldef.json declares no request
        return ''
    for p in d.problems:
        warn(p)
    ls = aosdecl.help_lines(d, 'req', list(words))
    if not ls:
        return ''
    head = header('req', x, words)[:-1] + ' (from the declaration %s, not from X: it takes no requests now)\n' % d.where
    return head + ''.join('%s\t%s\n' % (u, h if h is not None else '(declared without a sentence)') for u, h in ls)


def why_line(side, x, rc, text):      # rc TIMED_OUT: no answer in time (a code X gave itself, 124 too, is said as a code)
    if rc is TIMED_OUT:
        return '%s %s: no answer to help within %g s' % (side, x, WAIT)
    lines = [l for l in text.splitlines() if l.strip()]
    tail = ': ' + lines[-1].removeprefix('error: ') if lines else ''
    return '%s %s: help gave exit code %d%s' % (side, x, rc, tail)


def main(x, words, env, say, warn=None):
    """aos help X [WORDS...] -> exit code. Groups on stdout; aos's own sentences through say (stderr), what a
    declaration has written wrong through warn."""
    if not os.path.lexists(x):
        say('%s: no such file or folder' % x)
        return WRONG
    groups, wrong, notes = [], [], []
    asked = aosreq.find(x) is not None
    if asked:      # the request side ("Find where requests are accepted")
        x_said = []
        rc, text = aosreq.capture(x, ['help'] + list(words), timeout=WAIT, answered=x_said)
        if rc == OK:
            groups.append(header('req', x, words) + text)
        elif rc == WRONG:
            wrong.append(text)
        elif rc in (126, 127) and not x_said:      # not reached (X itself answering 126 / 127 is said as any other code)
            notes.append(text.strip().removeprefix('error: '))      # "... is not running (cannot connect: ...)"
            asked = False
        else:      # 124 not from X: capture gave up waiting
            notes.append(why_line('aos req', x, TIMED_OUT if rc == 124 and not x_said else rc, text))
    if not asked and os.path.isdir(x):      # it takes no requests now: its declaration, if any, stands in
        g = decl_group(x, words, env, warn or (lambda s: say('warning: ' + s)))
        groups += [g] if g else []
    head, kind, what = exec_side(x, words, env) or (None, None, None)
    if kind == 'run':
        rc, text = run_help(*what, env)
        if rc == OK:
            groups.append(head + text)
        elif rc == WRONG:
            wrong.append(text)
        else:
            notes.append(why_line('aos exec', x, rc, text))
    elif kind == 'text':      # a tool: its line, or nothing when words were given
        groups += [head + what] if what else []
        notes += [] if what else ['%s: a tool takes no words (its arguments are JSON on stdin)' % head[2:].strip()]
    elif kind == 'file':
        notes.append(what)
    listing = ''
    if kind == 'attached' and groups:      # a running X, or its declaration: what is attached is one more group
        groups += [head + what] if what else []
    elif kind == 'attached':      # X itself cannot be called: say what it is, list what is attached, exit 1
        what_is = 'has no exec metatable' if notes else 'takes no requests now and has no exec metatable: not running, or a plain folder'
        notes.append('%s %s%s (to look inside: aos ls %s)'
                     % (x, what_is, '; what is attached under it runs as aos exec %s <word>' % x if what else '', x))
        listing = head + what if what else ''
    for n in notes:
        say(n)
    if groups:
        print(''.join(g if g.endswith('\n') else g + '\n' for g in groups), end='')
        return OK
    if wrong:
        print(''.join(t if t.endswith('\n') else t + '\n' for t in wrong), end='')
        return WRONG
    print(listing, end='')
    return NOTHING
