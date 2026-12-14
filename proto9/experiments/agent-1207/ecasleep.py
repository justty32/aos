# ecasleep.py: the shared part of eca-sleep, the sleep an eca agent gets on its PATH (line p9-sleep-1214, plan section 2 and review) -- the two thresholds, X from the path it was called by, GNU sleep's arguments, the "pending:" line of X/agent/status, the wait that ends early, and the English lines on stderr.
import math
import os
import re
import shlex
import time

SHORT_S = 30          # up to this: the real sleep (deaf for at most 30 s, like eca-a2a's T)
LONG_S = 600          # over this (or infinity): not slept at all (Claude Code's foreground cap, eca open --wait's default)
EARLY = 75            # the exit code of a sleep that did not sleep its whole time
REAL = '/usr/bin/sleep'
MISSES = 3            # X/agent/status unreadable this many times in a row: the agent is gone, end the wait
PREFIX = 'sleep: aos: '
UNITS = {'': 1, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}
NUM = re.compile(r'^(\d+\.?\d*|\.\d+)([smhd]?)$')
INF = re.compile(r'^(inf|infinity)([smhd]?)$', re.I)
IDS = re.compile(r'^m\d+( m\d+)*$')


def root_of(argv0):
    """-> X when this was called by the path X/eca/bin/sleep (the link eca puts in each agent; the path as called, not
    where it leads), else None."""
    p = os.path.abspath(argv0)
    b = os.path.dirname(p)
    e = os.path.dirname(b)
    if os.path.basename(p) != 'sleep' or os.path.basename(b) != 'bin' or os.path.basename(e) != 'eca':
        return None
    return os.path.dirname(e)


def parse(args):
    """GNU sleep's operands -> seconds (a float, math.inf for infinity), summed; None for anything else (no operand,
    --help, --version, an option, a bad number: the real sleep gets those and says what it says). A leading -- is
    taken, as GNU takes it."""
    if args[:1] == ['--']:
        args = args[1:]
    if not args:
        return None
    total = 0.0
    for a in args:
        m = NUM.match(a)
        if m:
            total += float(m.group(1)) * UNITS[m.group(2)]
            continue
        if INF.match(a):
            total = math.inf
            continue
        return None
    return total


def read_status(x):
    """-> the text of X/agent/status, or None when it cannot be read."""
    try:
        with open(os.path.join(x, 'agent', 'status'), encoding='utf-8', errors='replace') as f:
            return f.read()
    except OSError:
        return None


def pending_of(text):
    """-> what follows "pending:" on its line of the status text (stripped), or None when there is no such line."""
    for line in (text or '').splitlines():
        if line.startswith('pending:'):
            return line[len('pending:'):].strip() or '?'
    return None


def other_self(x, env):
    """True when AOS_AGENT_SELF or AOS_PROC_SELF is set and is not X (another agent's tool, a scratch tree)."""
    rx = os.path.realpath(x)
    for k in ('AOS_AGENT_SELF', 'AOS_PROC_SELF'):
        v = env.get(k)
        if v and os.path.realpath(v) != rx:
            return True
    return False


def wait(x, n, short=SHORT_S, tick=1.0):
    """Sleep n seconds (SHORT_S < n <= LONG_S), reading X/agent/status every tick. -> (exit code, seconds slept, why):
    (0, n, None) slept it all; (EARLY, s, 'pending: ...') a pending: line showed up; (EARLY, s, None) the status
    could not be read MISSES times in a row. A pending: line there from the start: sleep min(n, short), then EARLY
    (review, must-fix 2: a loop of sleeps does not spin)."""
    t0 = time.monotonic()
    first = pending_of(read_status(x))
    if first is not None:
        time.sleep(min(n, short))
        return EARLY, time.monotonic() - t0, first
    misses = 0
    while True:
        left = n - (time.monotonic() - t0)
        if left <= 0:
            return 0, n, None
        time.sleep(min(tick, left))
        text = read_status(x)
        if text is None:
            misses += 1
            if misses >= MISSES:
                return EARLY, time.monotonic() - t0, None
            continue
        misses = 0
        p = pending_of(text)
        if p is not None:
            return EARLY, time.monotonic() - t0, p


def aos_path(here):
    """-> the aos command for the timer line: bin/aos of the installed tree, two folders over lib/agent-1207 (where
    eca-sleep is), not from AOS_HOME (unset in a worker's Bash); 'aos' when there is none there."""
    p = os.path.normpath(os.path.join(here, '..', '..', 'bin', 'aos'))
    return p if os.path.isfile(p) and os.access(p, os.X_OK) else 'aos'


def secs(n):
    """6000 -> '6000', 45.5 -> '45.5'."""
    return ('%.3f' % n).rstrip('0').rstrip('.')


def said(pending):
    """'m41 m42; eca open asked 15:20:01; ctl pause (...)' -> '2 messages (m41 m42); eca open asked ...': the ids
    before the first ';' counted, the other parts as they are."""
    parts = [s.strip() for s in pending.split(';')]
    if IDS.match(parts[0]):
        k = len(parts[0].split())
        parts[0] = f'{k} message{"" if k == 1 else "s"} ({parts[0]})'
    return '; '.join(p for p in parts if p)


def lines(x, aos, n, slept, pending, started):
    """The English lines for stderr, each starting PREFIX. slept None: not slept at all (over LONG_S or infinity);
    pending None with slept given: the status could no longer be read."""
    q = shlex.quote
    if slept is None:
        what = 'infinity' if math.isinf(n) else f'{secs(n)} s'
        out = [f'did not sleep (exit {EARLY}): {what} is over the {LONG_S} s one sleep may take under an aos agent.',
               'what follows this sleep on the same command line runs now, early.']
        left = None if math.isinf(n) else max(1, math.ceil(n))
    elif pending is None:
        return [PREFIX + f'ended after {int(slept)} of {secs(n)} s (exit {EARLY}): this agent\'s status '
                f'({os.path.join(x, "agent", "status")}) can no longer be read; the agent may have stopped.']
    else:
        left = max(1, math.ceil(n - slept))
        out = [f'ended after {int(slept)} of {secs(n)} s (exit {EARLY}): something waits for this agent: '
               f'{said(pending)}.',
               'it reaches the agent when this turn ends. What follows this sleep on the same command line runs '
               'now, early.']
    if left is not None:
        span = f'{secs(n)} s are' if slept is None else f'{left} s left are'
        note = f'timer: the {secs(n)} s wait from {time.strftime("%H:%M:%S", time.localtime(started))} is over'
        out += [f'to come back when the {span} over, add a timer, then end the turn:',
                f'  {q(aos)} req {q(x)} agent timer add --after {left} -- {q(aos)} req {q(x)} agent say --from '
                f'{q(x)} {q(note)}',
                'a subagent: put this in your report instead.']
    else:
        out.append('a process that only has to stay alive: tail -f /dev/null')
    return [PREFIX + s for s in out]
