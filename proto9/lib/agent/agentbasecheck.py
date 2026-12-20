# agentbasecheck.py: the checks of what a caller gives the agent: event ids, emit, absolute paths, --from, a range.
import re

import aoslib as L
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


def parse_range(spec, n):
    """N, A-B or A- (1-based) -> list of 0-based indexes; raises UsageError."""
    m = re.fullmatch(r'(\d+)(?:(-)(\d*))?', spec or '')
    if not m:
        raise L.UsageError(f'bad range "{spec}": use N, A-B or A-')
    a = int(m.group(1))
    b = a if not m.group(2) else (int(m.group(3)) if m.group(3) else n)
    if a < 1 or b > n or a > b:
        raise L.UsageError(f'range "{spec}" is outside 1-{n}')
    return list(range(a - 1, b))
