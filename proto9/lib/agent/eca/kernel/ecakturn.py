# ecakturn.py: the eca kernel's queue -- its entries and whose turn it is (dispatch: the limit table, first come first given).
# "When no slot is free" in aos-spec/agent/eca/kernel and "When the eca kernel judges" in aos-spec/agent/eca/kernel/impl: the waiting are given slots in order; one waiting on a limit keeps those
# behind it that the same limit counts waiting too (first come, first given), while a caller no waiting limit counts
# (another kind of CLI) goes by. A mixin of ecakpart.EcaPart (self.cv, self.q, self.limits, self.log, self.fail_text).
# An entry: {n, state waiting|held|orphan, t (came), got (given; None), cli, how, frm, key, owner (the connection that
# holds it: an object; None once it left), scope, measured, mem, peak, usage (the slot's cpu, microseconds), base (the
# scope's cpu before the slot: 0; None for take --again until its first reading), cpu, prev, end, wait_on, warned}.
import secrets, time

from ecaklimit import Broken
from ecakjudge import blocks, judge
from ecakbase import NOT_NOW, BLOCKED


def entry(n, cli, how, frm, owner):
    return {'n': n, 'state': 'waiting', 't': time.time(), 'got': None, 'cli': cli, 'how': how, 'frm': frm, 'key': None,
            'owner': owner, 'scope': None, 'measured': False, 'mem': None, 'peak': None, 'usage': None, 'base': 0, 'cpu': None,
            'prev': None, 'end': None, 'wait_on': '', 'warned': set()}


class TurnMixin:
    """Whose turn (a mixin of ecakpart.EcaPart)."""

    def held(self):
        """(under self.cv) The slots held now: held and orphan ones (an orphan's CLI still runs)."""
        return [x for x in self.q if x['state'] != 'waiting']

    def waiting(self):
        """(under self.cv) The callers waiting, in queue order, not ended yet."""
        return [x for x in self.q if x['state'] == 'waiting' and x['end'] is None]

    def give(self, e):
        """(under self.cv) e holds a slot from now on; its key is for adopt."""
        e['state'], e['got'], e['key'] = 'held', time.time(), secrets.token_hex(8)
        self.cv.notify_all()

    def dispatch(self):
        """(under self.cv) Judge the waiting ones again, in order, on one reading of the table: a broken table ends
        each with 1; a refusing limit with 5; a waiting limit keeps it (and those behind it that limit counts); else
        it is given its slot. Called whenever that may change: a caller came or left, a slot was returned, the table
        was set, the queue moved, new readings came."""
        rows = self.limits.snapshot()
        held, blocked = self.held(), []
        for e in self.waiting():
            if self.stopping:      # "On ctl stop" in aos-spec/agent/eca/kernel: nobody is given a slot while K stops
                e['end'] = (NOT_NOW, self.fail_text('stopping'))
                continue
            if isinstance(rows, Broken):
                e['end'] = (NOT_NOW, self.fail_text(f'limit table broken, nothing passes until it is fixed: {rows}'))
                continue
            first = next(((r, e0) for r, e0 in blocked if blocks(r, e0, e)), None)
            if first is not None:
                e['wait_on'] = f'take {first[1]["n"]} waits before it on the same limit'
                continue
            v = judge(rows, e, held)
            for k, line in v.warns.items():
                if k not in e['warned']:
                    e['warned'].add(k)
                    self.log(line)
            if v.action == 'refuse':
                e['end'] = (BLOCKED, self.fail_text(v.line))
                self.log(f'refused take {e["n"]} (from {e["frm"]}, cli {e["cli"]}, {e["how"]}): {v.line}')
            elif v.action == 'wait':
                blocked += [(r, e) for _, r in v.waits]
                e['wait_on'] = v.wait_text
            else:
                self.give(e)
                held.append(e)
        self.cv.notify_all()

    def how_why(self, e, how):
        """(under self.cv) The held slot e judged as a caller of that how, itself not counted among those held (adopt
        --how). -> '' (it passes), or why not in the limit's words, as take says them."""
        rows = self.limits.snapshot()
        if isinstance(rows, Broken):
            return f'limit table broken, nothing passes until it is fixed: {rows}'
        v = judge(rows, dict(e, how=how), [x for x in self.held() if x is not e])
        for k, line in v.warns.items():
            if k not in e['warned']:
                e['warned'].add(k)
                self.log(line)
        if v.action == 'wait':
            return f'no slot now (--how {how}): {v.wait_text}'
        return v.line      # '' when it passes

    def find(self, n, what):
        """(under self.cv) -> (the entry numbered n, '') while it is in the queue and not ending, else (None, why not)."""
        e = next((x for x in self.q if x['n'] == n), None)
        if e is not None and e['end'] is None:
            return e, ''
        if e is not None:
            return None, f'{what}: {n} is leaving the queue already; nothing done'
        if n > self.n:
            return None, f'{what}: there is no {n} (the last number given is {self.n}); nothing done'
        return None, f'{what}: {n} is not in the queue any more (it ended); nothing done'
