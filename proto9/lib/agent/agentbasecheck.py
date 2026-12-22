# agentbasecheck.py: the checks of what a caller gives the agent: event ids, emit, absolute paths, --from, a range.
import re

import aos_lib as L
from agentbaseconst import BEFORE_EVENTS, EVENTS, EVENT_RE


def not_absolute(what, path):
    """llm set, tools add, hook add (as kernel exec/add): only absolute paths; one that does not start
    with "/" and has "://" is not a unix path ("How absolute paths are recognized" in aos-spec/proc), and what the agent calls is a root, a unix path.
    -> (exit code, English stdout) or None."""
    return L.path_check(what, path, 'the agent calls roots, which are unix paths (give an absolute one)')


def check_event(ev):
    """The rules for an event id ("Events" in aos-spec/proc/hook); any valid id can take hooks, not only the eight in EVENTS."""
    if not EVENT_RE.match(ev or ''):
        return f'bad event id "{ev}": only letters, digits, _ and -'
    if ev in ('ls', 'help'):      # "List the events" in aos-spec/proc/hook: ls and help are words of the hook level
        return f'an event cannot be called "{ev}"'
    return None


def check_hook_event(ev):
    """"before_ is reserved for built-ins" in aos-spec/agent/hook: before_ names are kept for the built-in ones: a hook on a before_ event that does not exist is refused."""
    if ev.startswith('before_') and ev not in BEFORE_EVENTS:
        return (f'"{ev}" is not a built-in before_ event; before_ names are kept for the agent\'s own, and the ones there '
                f'are: {" ".join(BEFORE_EVENTS)}')
    return None


def check_emit(ev):
    """"emit" in aos-spec/agent/hook: what `agent emit` may not send -> (exit code, reason) or None."""
    bad = check_event(ev)
    if bad:
        return 2, bad
    if ev in EVENTS:
        return 1, f'cannot emit "{ev}": the {len(EVENTS)} built-in events ({" ".join(EVENTS)}) are the agent\'s own'
    if ev.startswith('before_'):
        return 1, f'cannot emit "{ev}": before_ events cannot be emitted'
    return None


def from_check(frm):
    """"--from" in aos-spec/agent/from: --from <root> takes absolute paths only ("How absolute paths are recognized" in aos-spec/proc) -> (exit code, English) or None."""
    return L.path_check('--from', frm, 'a --from is the root of who said it (give an absolute path)')


RANGE_RE = re.compile(r'(-?\d+)(?:(-)(-?\d+)?)?')
RANGE_HELP = 'a negative number counts from the end (-1 is the last entry)'


def parse_range(spec, n, single=False):
    """"Ranges" in aos-spec/agent/detail: N, A-B, A- (1-based; a negative number counts from the end: -1 the last, -3- the last
    three, 2--2 from 2 to the one before the last) -> list of 0-based indexes; raises UsageError. Strict, nothing is cut to fit:
    the checks in this order: the syntax, the history empty, each end inside 1-n, the end not before the start. single: one
    entry number only (history set), a separator is a syntax error."""
    m = RANGE_RE.fullmatch(spec or '')
    if not m or (single and m.group(2)):
        what = 'bad entry number' if single else 'bad range'
        use = 'use one number N' if single else 'use N, A-B or A-'
        raise L.UsageError(f'{what} "{spec}": {use}; {RANGE_HELP}')
    if n < 1:
        raise L.UsageError(f'range "{spec}": the history is empty')
    ends = [int(m.group(1)), int(m.group(3)) if m.group(3) else n if m.group(2) else int(m.group(1))]
    a, b = [k + n + 1 if k < 0 else k for k in ends]
    if not (1 <= a <= n and 1 <= b <= n):
        raise L.UsageError(f'range "{spec}" is outside 1-{n}')
    if a > b:
        raise L.UsageError(f'range "{spec}" ends before it starts ({a}-{b})')
    return list(range(a - 1, b))


def pull_range(rest, parser):
    """"Ranges" in aos-spec/agent/detail: a word that starts with "-" and a digit is a range, never a flag (no flag starts with a
    digit), and after "--" every word is a range word. -> (the range word or None, the other words for the flag parser).
    parser: the argparse parser of the word, or the set of its flags that take a value (a word after one is its value, not a
    range). More than one range is a usage error; -n (ls) takes a count, so a word starting with "-" after it is refused with
    the way to ask for the last ones."""
    vals = set(parser) if isinstance(parser, (set, frozenset, list, tuple)) else {
        s for a in parser._actions if a.option_strings and a.nargs != 0 for s in a.option_strings}
    out, got, i = [], [], 0
    while i < len(rest):
        w = rest[i]
        if w == '--':
            got += rest[i + 1:]
            break
        if w in vals:
            out.append(w)
            if i + 1 < len(rest):
                if w == '-n' and rest[i + 1].startswith('-'):
                    raise count_error(rest[i + 1])
                out.append(rest[i + 1])
                i += 1
        elif re.match(r'-\d', w):
            got.append(w)
        else:
            out.append(w)
        i += 1
    if len(got) > 1:
        raise L.UsageError('give one range, not ' + ' and '.join(f'"{g}"' for g in got))
    return (got[0] if got else None), out


def count_error(word):
    """The usage error of "-n" given something that is not a count: the number in that word (3 when none) is the one asked for."""
    k = re.search(r'\d+', word or '')
    k = k.group() if k else '3'
    return L.UsageError(f'-n takes a count; for the last {k} use "-n {k}" or the range "-{k}-"')
