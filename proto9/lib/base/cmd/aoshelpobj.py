# aoshelpobj.py: `aos help X [WORDS...]` -- look at X once, ask both sides (the request "help", the exec metatable run with "help"), print each answer under its header.
# "aos help" in aos-spec/base/cmd/help, "help" in aos-spec/base/call. Order: the request side first, then the exec side; what is attached under X sorted by name. Runs at
# most one request and one program, each for at most WAIT seconds; a tool (a folder with tooldef.json) is never run,
# its tooldef.json is read; a file is never run; nothing is started (no kernel, no start, no wake). X taking no
# requests now and having a .decl: the request side's lines come from the declaration (aosdecl), under a header saying so.
import json
import os
import shlex

import aosaspect
import aosdecl
import aosmt
import aosreq
from aosquick import TIMED_OUT, WAIT, run_quick

OK, NOTHING, WRONG = 0, 1, 2      # at least one answer; X is there but nothing answered; a wrong call or word
TOOLDEF = 'tooldef.json'


def header(verb, x, words):
    """The line a group starts with: the call typed, with help put back as req or exec."""
    return '# aos %s %s\n' % (verb, shlex.join([x] + list(words)))


def first_sentence(s):
    s = ' '.join(str(s).split())
    i = s.find('. ')
    return s[:i + 1] if i >= 0 else s


def tool_desc(d):
    """The first sentence of a tool's description, from its tooldef.json (it is not run: a tool takes no words, "What
    is not called with words" in base/call)."""
    try:
        with open(os.path.join(d, TOOLDEF), 'rb') as fh:
            return first_sentence(json.loads(fh.read(aosmt.META_MAX).decode('utf-8')).get('description', ''))
    except (OSError, ValueError, AttributeError):
        return '(its tooldef.json cannot be read)'


def tool_row(d):
    return '(no words; JSON on stdin)', '%s (a tool; all of it: aos read %s)' % (tool_desc(d), os.path.join(d, TOOLDEF))


def is_tool(d):
    return os.path.isfile(os.path.join(d, TOOLDEF))


def attached_lines(x, env):
    """One line for each X/<name> that has an exec metatable, sorted by name: a tool says its description, another program
    says how to ask it. The names: listing X, and the names in X/meta.json's "ext" list (a mount does not list its
    aspect folders, but finds them by name)."""
    out = []
    try:
        names = os.listdir(x)
    except OSError:
        return ''
    names = sorted(set(names) | set(aosaspect.ext_names(x)))
    for n in names:
        d = os.path.join(x, n)
        if not n or n.startswith('.') or '/' in n or not os.path.isdir(d) or not aosmt.find_mt(d, 'exec', env):
            continue
        if is_tool(d):
            out.append('%s\t%s (a tool)\n' % (n, tool_desc(d)))
        else:
            out.append('%s\ta program attached here; ask: aos help %s\n' % (n, shlex.join([x, n])))
    return ''.join(out)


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
    d = aosdecl.load(x, env)
    if d is None or aosdecl.find(x, env) is None:      # a tool folder's tooldef.json declares no request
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
