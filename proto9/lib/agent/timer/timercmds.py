# timercmds.py: the commands of the timer proc, "X agent timer add|rm|ls", and the times they read and print.
# "timer add", "timer rm and ls" in aos-spec/agent/timer. TimerCmds is a mixin of timerproc's Timers (self.cv, self.timers,
# self.n, self.save); the times: D (dur), T (when), local time with the zone (local), the next time on a grid.
import base64, datetime, json, re, time

import aoslib as L
import aoslater

NAME_RE = re.compile(r'^[A-Za-z0-9_-]+$')       # an event id ("Events" in aos-spec/proc/hook)
DUR_RE = re.compile(r'^([1-9][0-9]*)([smhd]?)$')
UNIT = {'': 1, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}
DEFAULT_T = 60          # "timer add" in aos-spec/agent/timer: -t S, 60 by default
CANNOT_CALL = 'cannot-be-called'      # "timer rm and ls" in aos-spec/agent/timer: ls's exit code column when the last call never started ("Failure")


def dur(s):
    """D ("timer add" in aos-spec/agent/timer) = a positive whole number of seconds, or with s, m, h, d; at least 1 s. -> seconds or None."""
    m = DUR_RE.match(s or '')
    return int(m.group(1)) * UNIT[m.group(2)] if m else None


def when(s, now):
    """T ("timer add" in aos-spec/agent/timer) = 09:00 (the next 09:00) or ISO 8601 with no blanks (no zone = local time). -> epoch or None."""
    if not s or any(c.isspace() for c in s):
        return None
    m = re.fullmatch(r'(\d{1,2}):(\d{2})(?::(\d{2}))?', s)
    if m:
        h, mi, se = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
        if h > 23 or mi > 59 or se > 59:
            return None
        base = datetime.datetime.fromtimestamp(now).astimezone()
        t = base.replace(hour=h, minute=mi, second=se, microsecond=0)
        if t.timestamp() <= now:
            t = (base + datetime.timedelta(days=1)).replace(hour=h, minute=mi, second=se, microsecond=0)
        return t.timestamp()
    try:
        t = datetime.datetime.fromisoformat(s)
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.astimezone()      # no zone: local time
    return t.timestamp()


def local(t):
    """Times in local time ("timer rm and ls" in aos-spec/agent/timer) with the zone."""
    return datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds')


def next_on_grid(anchor, period, after):
    """The first anchor + k*period that is later than after (k >= 0)."""
    if anchor > after:
        return anchor
    k = int((after - anchor) // period) + 1
    return anchor + k * period


class TimerCmds:
    """agent timer add|rm|ls on the timer proc's list (a mixin of timerproc's Timers)."""

    # ----- the commands -----
    def cmd(self, argv, stdin):
        if not argv:
            return 2, L.err_text('usage: agent timer add|rm|ls ...')
        sub, rest = argv[0], argv[1:]
        try:
            if sub == 'add':
                return self.add(rest, stdin)
            if sub == 'rm':
                if len(rest) != 1:
                    raise L.UsageError('usage: agent timer rm <name>')
                with self.cv:
                    if rest[0] not in self.timers:
                        return 1, L.err_text(f'agent timer rm: no timer named "{rest[0]}" (agent timer ls lists them)')
                    del self.timers[rest[0]]      # a call running now is not stopped ("timer rm and ls")
                    self.cv.notify_all()
                self.save()
                return 0, ''
            if sub == 'ls':
                p = L.AP('agent timer ls')
                p.add_argument('-j', '--json', action='store_true')
                a = p.parse_args(rest)
                return 0, self.ls(a.json)
        except L.UsageError as e:
            return 2, L.err_text(str(e))
        return 2, L.err_text(f'agent timer: unknown command "{sub}" (nothing done); usage: agent timer add|rm|ls ...')

    def add(self, argv, stdin):
        if '--' not in argv:
            raise L.UsageError('usage: agent timer add [--name N] [-t S] [--missed once|skip] (--every D | --after D | '
                               '--at T [--every D]) -- <target> [argv...]   ("--" before the target is a must here)')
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
        if a.timeout <= 0:
            raise L.UsageError('agent timer add: -t must be more than 0 seconds')
        if bool(a.after) + bool(a.every or a.at) != 1 or (a.after and (a.every or a.at)):
            raise L.UsageError('agent timer add: give one of --every D, --after D, --at T (--at T may take --every D too)')
        tgt, bad = L.later_words('agent timer add', tgt, 'a timer calls a root, a unix path (give an absolute one)')
        if bad:      # "timer add": <target> an absolute path or a replaced word ($AOS_..., kept as written; "Registered
            return bad[0], L.err_text(bad[1])      # by a request" in aos-spec/base/req); not checked to be there
        now = time.time()
        t = {'missed': a.missed, 'timeout': a.timeout, 'target': tgt[0], 'argv': tgt[1:],
             'stdin': base64.b64encode(stdin).decode(), 'last': None}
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
                    return 1, L.err_text(f'agent timer add: {a.at} ({local(at)}) is past already; a timer that is called '
                                         'once needs a time to come (add --every D to call it from then on, on that grid)')
                t.update(period=None, anchor=at, next=at, sched=f'at {local(at)}')
        else:
            d = dur(a.every)
            t.update(period=d, anchor=now + d, next=now + d, sched=f'every {a.every}')
        with self.cv:
            if a.name is not None:
                if not NAME_RE.match(a.name):
                    raise L.UsageError(f'agent timer add: bad name "{a.name}": only letters, digits, _ and - (as an event '
                                       'id, "Events" in aos-spec/proc/hook)')
                if a.name in self.timers:
                    return 1, L.err_text(f'agent timer add: the name "{a.name}" is taken (agent timer rm it first, or '
                                         'give another --name)')
                name = a.name
            else:
                n = self.n + 1
                while f't{n}' in self.timers:
                    n += 1
                self.n, name = n, f't{n}'
            t['name'] = name
            self.timers[name] = t
            self.cv.notify_all()
        self.save()
        return 0, name + '\n'

    def ls(self, as_json):
        with self.cv:
            ts = [dict(t) for t in self.timers.values()]
        out = ''
        for t in ts:
            tg = aoslater.text([t['target']] + list(t['argv']))     # unreplaced ("Words with $" in later-detail.md)
            cannot = bool(t.get('cannot_call'))      # its last time it could not be called: no exit code, yet not "-"
            last = CANNOT_CALL if cannot else '-' if t.get('last') is None else str(t['last'])
            if as_json:
                out += json.dumps({'name': t['name'], 'next': local(t['next']), 'schedule': t['sched'],
                                   'missed': t['missed'], 'last': t.get('last'), 'cannot_call': cannot,
                                   'target': t['target'], 'argv': t['argv'], 'timeout': t['timeout']}, ensure_ascii=False) + '\n'
            else:
                out += f'{t["name"]}\t{local(t["next"])}\t{t["sched"]}\t{t["missed"]}\t{last}\t{tg}\n'
        return out
