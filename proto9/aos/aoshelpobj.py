# aoshelpobj.py: `aos help X [WORDS...]` -- look at X once, ask both sides (the request "help", the exec metatable run with "help"), print each answer under its header.
# The plan: thinking/2026-12/16/help-plan-1216 (user's ruling 12-16); the spec branch is base/cmd ("aos help"), "help"
# in base/call. Order: the request side first, then the exec side; what is attached under X sorted by name. Runs at
# most one request and one program, each for at most WAIT seconds; a tool (a folder with tooldef.json) is never run,
# its tooldef.json is read; a file is never run; nothing is started (no kernel, no start, no wake).
import json
import os
import shlex
import signal
import subprocess

import aosmt
import aosreq

WAIT = 2.0                  # seconds each side may take ("Cheap, and stirs nothing" in the plan: about 2 s)
OK, NOTHING, WRONG = 0, 1, 2      # at least one answer; X is there but nothing answered; a wrong call or word
TIMED_OUT = 124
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
    says how to ask it."""
    out = []
    try:
        names = sorted(os.listdir(x))
    except OSError:
        return ''
    for n in names:
        d = os.path.join(x, n)
        if n.startswith('.') or not os.path.isdir(d) or not aosmt.find_mt(d, 'exec', env):
            continue
        if is_tool(d):
            out.append('%s\t%s (a tool)\n' % (n, tool_desc(d)))
        else:
            out.append('%s\ta program attached here; ask: aos help %s\n' % (n, shlex.join([x, n])))
    return ''.join(out)


def run_help(f, obj, words, env):
    """Run f (the exec metatable of obj) with "help" and words, stdin empty, as aos exec would -> (exit code, its stdout).
    Taking longer than WAIT: its process group is ended, TIMED_OUT."""
    try:
        p = subprocess.Popen([f, 'help'] + list(words), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             env=aosmt.exec_env(env, obj), start_new_session=True)
    except OSError as e:
        return 126, 'cannot run %s: %s' % (f, e.strerror)
    try:
        b, _ = p.communicate(timeout=WAIT)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        p.communicate()
        return TIMED_OUT, ''
    return p.returncode, b.decode('utf-8', 'replace')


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


def why_line(side, x, rc, text):
    if rc == TIMED_OUT:
        return '%s %s: no answer to help within %g s' % (side, x, WAIT)
    lines = [l for l in text.splitlines() if l.strip()]
    tail = ': ' + lines[-1].removeprefix('error: ') if lines else ''
    return '%s %s: help gave exit code %d%s' % (side, x, rc, tail)


def main(x, words, env, say):
    """aos help X [WORDS...] -> exit code. Groups on stdout; aos's own sentences through say (stderr)."""
    if not os.path.lexists(x):
        say('%s: no such file or folder' % x)
        return WRONG
    groups, wrong, notes = [], [], []
    if aosreq.find(x) is not None:      # the request side ("Find where requests are accepted")
        rc, text = aosreq.capture(x, ['help'] + list(words), timeout=WAIT)
        if rc == OK:
            groups.append(header('req', x, words) + text)
        elif rc == WRONG:
            wrong.append(text)
        elif rc in (126, 127):
            notes.append(text.strip().removeprefix('error: '))      # "... is not running (cannot connect: ...)"
        else:
            notes.append(why_line('aos req', x, rc, text))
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
    if kind == 'attached' and groups:      # a running X: what is attached is one more group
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
