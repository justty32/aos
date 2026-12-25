# timercmds.py: the commands of the timer proc, "X agent timer add|rm|ls", their usage lines, and the times they print.
# "timer add", "timer rm and ls" in aos-spec/agent/timer. TimerCmds is a mixin of timerproc's Timers (self.cv, self.timers,
# self.n, self.save); the times printed: local time with the zone (local), the next time on a grid; D and T are read by
# timerwhen. The usage lines are timerusage's.
import base64, datetime, json, math, re, time

import aos_lib as L
import aos_later
from timerusage import USAGE
from timerwhen import NO_TIME, dur, when

NAME_RE = re.compile(r'[A-Za-z0-9_-]+')       # for fullmatch: an event id ("Events" in aos-spec/proc/hook)
DEFAULT_T = 60          # "timer add" in aos-spec/agent/timer: -t S, 60 by default
CANNOT_CALL = 'cannot-be-called'      # "timer rm and ls" in aos-spec/agent/timer: ls's exit code column when the last call never started ("Failure")


def usage(word=None):
    """"usage: agent timer ...": word's usage, or the words of the level."""
    return 'usage: agent timer ' + (USAGE.get(word, word) if word else '|'.join(USAGE) + ' ...')


def back(name):
    """How to get a removed timer of the source back ("Timers from the source" in aos-spec/agent/timer)."""
    return f'to get it back: agent timer add --name {name} ... (any definition), then the next start puts the source\'s in its place'


def local(t):
    """Times in local time ("timer rm and ls" in aos-spec/agent/timer) with the zone; one of NO_TIME when t cannot be printed."""
    return datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds')


def shown(t):
    """local(t), or None for a time that cannot be printed: add takes none, but a list kept from before may hold one."""
    try:
        return local(t)
    except NO_TIME:
        return None


def next_on_grid(anchor, period, after):
    """The first anchor + k*period that is later than after (k >= 0). A whole number of days keeps the local wall-clock time of anchor (DST),
    as far as the calendar goes: past the year 9999 it is plain seconds, so that the clock always gets a next time."""
    if anchor > after:
        return anchor
    k = int((after - anchor) // period) + 1
    if period % 86400:
        return anchor + k * period
    n = period // 86400

    def at(i):
        a = datetime.datetime.fromtimestamp(anchor)
        return (a.replace(hour=12) + datetime.timedelta(days=n * i)).replace(hour=a.hour, minute=a.minute, second=a.second).timestamp()
    try:
        while at(k) <= after:
            k += 1
        while k > 1 and at(k - 1) > after:
            k -= 1
        return at(k)
    except NO_TIME:
        return anchor + k * period


class TimerCmds:
    """agent timer add|rm|ls on the timer proc's list (a mixin of timerproc's Timers)."""

    # ----- the commands -----
    def cmd(self, argv, stdin):
        if not argv:
            return 2, L.err_text(usage())
        sub, rest = argv[0], argv[1:]
        try:
            if sub == 'add':
                return self.add(rest, stdin)
            if sub == 'rm':
                rest = rest[1:] if rest[:1] == ['--'] else rest      # "put it ... after --" in aos-spec/base/call-help: a timer named help
                if len(rest) != 1:
                    raise L.UsageError(usage('rm'))
                name, said = rest[0], ''
                with self.cv:
                    if name not in self.timers:
                        why = f'it stays removed; {back(name)}' if name in self.removed else 'agent timer ls lists them'
                        return 1, L.err_text(f'agent timer rm: no timer named "{name}" ({why})')
                    if 'source' in self.timers.pop(name):      # a call running now is not stopped ("timer rm and ls")
                        self.removed.add(name)      # "Timers from the source": remembered, and said
                        said = f'"{name}" is from the source: it stays removed at later starts; {back(name)}\n'
                    self.cv.notify_all()
                self.save()
                return 0, said
            if sub == 'ls':
                p = L.AP('agent timer ls')
                p.add_argument('-j', '--json', action='store_true')
                a = p.parse_args(rest)
                return 0, self.ls(a.json)
        except L.UsageError as e:
            return 2, L.err_text(str(e))
        return 2, L.err_text(f'agent timer: unknown command "{sub}" (nothing done); ' + usage())

    def add(self, argv, stdin, keep=True):
        """keep: a timer that cannot be saved is not added; not so for the source's (timersrc), which every start adds again."""
        if '--' not in argv:
            raise L.UsageError(usage('add') + '   ("--" before the target is a must here)')
        i = argv.index('--')
        opts, tgt = argv[:i], argv[i + 1:]
        p = L.AP('agent timer add')
        p.add_argument('--name')
        p.add_argument('-t', '--timeout', type=float, default=DEFAULT_T)
        p.add_argument('--missed', choices=['once', 'skip'], default='once')
        p.add_argument('--every')
        p.add_argument('--after')
        p.add_argument('--at')
        a = p.parse_args(opts)
        if not tgt:
            raise L.UsageError('agent timer add: no target after "--"')
        if not 0 < a.timeout < math.inf:      # nan is refused too
            raise L.UsageError('agent timer add: -t must be a number of seconds above 0')
        if bool(a.after) + bool(a.every or a.at) != 1 or (a.after and (a.every or a.at)):
            raise L.UsageError('agent timer add: give one of --every D, --after D, --at T (--at T may take --every D too)')
        tgt, bad = L.later_words('agent timer add', tgt, 'a timer calls a root, a unix path (give an absolute one)')
        if bad:      # "timer add": <target> an absolute path or a replaced word ($AOS_..., kept as written; "Registered
            return bad[0], L.err_text(bad[1])      # by a request" in aos-spec/base/req); not checked to be there
        t = {'missed': a.missed, 'timeout': a.timeout, 'target': tgt[0], 'argv': tgt[1:],
             'stdin': base64.b64encode(stdin).decode(), 'last': None}
        try:
            past = self.schedule(t, a)
        except NO_TIME:
            said = ' '.join(f'--{k} {L.one_line(v, 60)}' for k, v in (('at', a.at), ('every', a.every), ('after', a.after)) if v)
            raise L.UsageError(f'agent timer add: {said}: out of range: its times must be in the years 1 to 9999') from None
        if past:
            return 1, L.err_text(past)
        with self.cv:
            if a.name is not None:
                if not NAME_RE.fullmatch(a.name):
                    raise L.UsageError(f'agent timer add: bad name "{a.name}": only letters, digits, _ and - (as an event '
                                       'id, "Events" in aos-spec/proc/hook)')
                if a.name in self.timers:
                    return 1, L.err_text(f'agent timer add: the name "{a.name}" is taken (agent timer rm it first, or '
                                         'give another --name)')
                name = a.name
            else:
                n = self.n + 1
                while f't{n}' in self.timers or f't{n}' in self.removed:
                    n += 1
                self.n, name = n, f't{n}'
            t['name'] = name
            self.timers[name] = t
            gone = name in self.removed
            self.removed.discard(name)      # added by hand: the rm of the source's one is forgotten ("Timers from the source")
            self.cv.notify_all()
        why = self.save()
        if why and keep:      # "timer is carried on" in aos-spec/agent/timer: exit 0 only for a timer that is kept, so it is out again
            with self.cv:
                out = self.timers.get(name) is t      # not: called once and off the list already
                if out:
                    del self.timers[name]
                    if gone:
                        self.removed.add(name)
            if out:
                return 1, L.err_text(f'agent timer add: not added: {self.path} cannot be written ({why}); add it again later')
        return 0, name + '\n'

    def schedule(self, t, a):
        """Fill in t's times (period, anchor, next, sched) from a's --every, --after, --at. -> None, or why not (exit 1: a
        one-time T that is past); UsageError for a bad D or T, one of NO_TIME for a time that cannot be printed."""
        now = time.time()
        if a.every is not None and dur(a.every) is None or a.after is not None and dur(a.after) is None:
            raise L.UsageError(f'agent timer add: bad D "{a.every or a.after}": a whole number of seconds (at least 1), '
                               'or with s, m, h, d (90, 10m, 1d)')
        if a.after:
            t.update(period=None, anchor=now + dur(a.after), next=now + dur(a.after), sched=f'after {a.after}')
        elif a.at:
            at = when(a.at, now)
            if at is None:
                raise L.UsageError(f'agent timer add: bad T "{a.at}": 09:00 (the next 09:00), or ISO 8601 with no blanks '
                                   '(2026-12-08T09:00, 2026-12-08T09:00:00+08:00)')
            if a.every:
                d = dur(a.every)
                t.update(period=d, anchor=at, next=next_on_grid(at, d, now) if at <= now else at,
                         sched=f'at {local(at)} every {a.every}')
            else:
                if at <= now:      # "timer add": a one-time T that is past
                    return (f'agent timer add: {a.at} ({local(at)}) is past already; a timer that is called '
                            'once needs a time to come (add --every D to call it from then on, on that grid)')
                t.update(period=None, anchor=at, next=at, sched=f'at {local(at)}')
        else:
            d = dur(a.every)
            t.update(period=d, anchor=now + d, next=now + d, sched=f'every {a.every}')
        for x in (t['next'], now + (t['period'] or 0)):      # D too: with --at the first time says nothing of the next one
            local(x)
        return None

    def ls(self, as_json):
        with self.cv:
            ts = [dict(t) for t in self.timers.values()]
        out = ''
        for t in ts:
            tg = aos_later.text([t['target']] + list(t['argv']))     # unreplaced ("Words with $" in later-detail.md)
            cannot = bool(t.get('cannot_call'))      # its last time it could not be called: no exit code, yet not "-"
            last = CANNOT_CALL if cannot else '-' if t.get('last') is None else str(t['last'])
            nxt = shown(t['next'])
            if as_json:
                out += json.dumps({'name': t['name'], 'next': nxt, 'schedule': t['sched'],
                                   'missed': t['missed'], 'last': t.get('last'), 'cannot_call': cannot,
                                   'target': t['target'], 'argv': t['argv'],
                                   'timeout': t['timeout'] if math.isfinite(t['timeout']) else None,      # kept from before: not JSON
                                   'source': bool(t.get('source'))}, ensure_ascii=False) + '\n'
            else:
                out += f'{t["name"]}\t{nxt or "-"}\t{t["sched"]}\t{t["missed"]}\t{last}\t{tg}\n'
        return out
