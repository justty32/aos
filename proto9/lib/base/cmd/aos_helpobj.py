# aos_helpobj.py: `aos help X [WORDS...]` -- look at X once, ask both sides (the request "help", the exec metatable run with "help"), print each answer under its header.
# "aos help" in aos-spec/base/cmd/help, "help" in aos-spec/base/call. Order: the request side first, then the exec side; what is attached under X sorted by name. Runs at
# most one request and one program, each for at most WAIT seconds; a tool (a folder with tooldef.json) is never run,
# its tooldef.json is read; a file is never run; nothing is started (no kernel, no start, no wake). X taking no
# requests now has no request side group: nothing is read in its place; what is said of tools and attached programs: aos_helpatt.
import os
import shlex
import sys

import aos_mt
import aos_req
from aos_helpatt import attached_lines, is_tool, tool_row
from aos_plain import plain
from aos_quick import TIMED_OUT, WAIT, run_quick

OK, NOTHING, WRONG = 0, 1, 2      # at least one answer; X is there but nothing answered; a wrong call or word


def header(verb, x, words):
    """The line a group starts with: the call typed, with help put back as req or exec."""
    return '# aos %s %s\n' % (verb, shlex.join([x] + list(words)))


def run_help(f, obj, words, env):
    """Run f (the exec metatable of obj) with "help" and words, as aos exec would (aos_quick) -> (exit code, its stdout)."""
    return run_quick([f, 'help'] + list(words), aos_mt.exec_env(env, obj))


def exec_side(x, words, env):
    """-> (header, kind, payload) or None: kind 'run' (payload (file, obj, words)), 'text' (lines to print as they are),
    'attached' (X cannot be called itself; the lines of what is attached), 'file' (a sentence: files are never run)."""
    if not os.path.isdir(x):
        if not os.path.isfile(x) or aos_req.is_sock(x):      # a sock is asked on the request side only
            return None
        if os.access(x, os.X_OK):
            return None, 'file', '%s is a file: run it with aos exec %s; what it takes is its own contract' % (x, x)
        return None, 'file', '%s is a file: read it with aos read %s' % (x, x)
    got = aos_mt.pick(x, words, env)
    if got and len(got[2]) == len(words):      # X's own program
        if is_tool(x):
            return header('exec', x, []), 'text', '%s\t%s\n' % tool_row(x) if not words else ''
        return header('exec', x, words), 'run', got
    if not words:
        return header('exec', x, []), 'attached', attached_lines(x, env)
    if got is None:
        why = aos_mt.shut_why(x, words, env)
        return (None, 'file', why) if why else None
    if is_tool(got[1]):
        return header('exec', x, words[:1]), 'text', '%s\t%s\n' % tool_row(got[1]) if not words[1:] else ''
    return header('exec', x, words), 'run', got


def why_line(side, x, rc, text):      # rc TIMED_OUT: no answer in time (a code X gave itself, 124 too, is said as a code)
    if rc is TIMED_OUT:
        return '%s %s: no answer to help within %g s' % (side, x, WAIT)
    lines = [l for l in text.splitlines() if l.strip()]
    tail = ': ' + lines[-1].removeprefix('error: ') if lines else ''
    return '%s %s: help gave exit code %d%s' % (side, x, rc, tail)


def silent_line(x, words):
    """X takes no requests and nothing is attached as X/<first word>: what X is and what to type next."""
    if not os.path.isdir(x):
        return '%s takes no requests now and is neither a folder nor a plain file: nothing to call (aos ls %s shows it)' % (x, x)
    word = words[0] if words else ''
    at = os.path.join(x, word.lstrip('/'))
    tail = ('; %s is a file: aos help %s' % (at, at) if word and '/' not in word and os.path.isfile(at)
            else ' (to look inside: aos ls %s)' % x)
    return '%s takes no requests now and has no exec metatable: not running, or a plain folder; no program is attached as %s%s' % (x, at, tail)


def main(x, words, env, say):
    """aos help X [WORDS...] -> exit code. Groups on stdout; aos's own sentences through say (stderr)."""
    if not os.path.lexists(x):
        msg = '%s: no such file or folder' % x
        if '/' not in x:
            msg += ('; a word such as agent, kernel or mail goes after the root of what takes it: aos help <root> %s'
                    % shlex.join([x] + list(words)))
        say(msg)
        return WRONG
    groups, wrong, notes = [], [], []
    t = aos_req.find(x)
    asked = t is not None
    if asked:      # the request side ("Find where requests are accepted")
        x_said = []
        rc, text = aos_req.capture(x, ['help'] + list(words), timeout=WAIT, answered=x_said)
        box = aos_req.shut_in(x, t)      # its words are not trusted: plain on a terminal ("aos help" in aos-spec/base/cmd/help)
        shown = plain(text) if box and sys.stdout.isatty() else text
        text = plain(text) if box and sys.stderr.isatty() else text      # from here on: for the notes (stderr)
        if rc == OK:
            groups.append(header('req', x, words) + shown)
        elif rc == WRONG:
            wrong.append(shown)
        elif rc in (126, 127) and not x_said:      # not reached (X itself answering 126 / 127 is said as any other code)
            notes.append(text.strip().removeprefix('error: '))      # "... is not running (cannot connect: ...)"
        else:      # 124 not from X: capture gave up waiting
            notes.append(why_line('aos req', x, TIMED_OUT if rc == 124 and not x_said else rc, text))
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
    if not (groups or wrong or notes):      # nothing under X answers these words: never end without saying so
        say(silent_line(x, words))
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
