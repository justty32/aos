# agentecaslot.py: an eca's slot at the eca kernel as the agent holds and sees it: eca open takes the screen's slot and hands it to the pane's aos-eca-run; peek's slot line.
# "eca-run" (the screen's steps 1-4) in the eca-kernel plan's detail (thinking 2026-12-19, until spec/agent/eca/kernel
# is written). Only when the agent's env has AOS_ECA_KERNEL (K): eca open, after its own refusals and before tmux
# starts, asks K "take <cli> --how screen --from X" itself (--nowait, or with --wait waiting in K's line until the one
# deadline of that --wait); K unreachable is refused at once (no 30 s of retrying here). Given: the pane runs
# `aos-eca-run --adopt <number> <key> --how screen <cli> -- <the CLI>` and the agent keeps its connection until K ends
# it with 0 (adopted); not adopted within ADOPT_WAIT s, the connection is closed (the slot returned) and the screen
# closed. From then the slot is the pane's eca-run's: whatever ends the CLI (eca close, the agent stopping, the CLI
# quit, the tmux server ended) ends eca-run and returns it; nothing here tells K. A mixin of agent.Agent.
import json
import os
import select
import time

import aosreq
from aoskill import proc_alive
from ecakbase import DOMAIN, ENV
from ecakconn import Conn, Unreachable
from ecallmslot import RUN

ADOPT_WAIT = 10        # ours: seconds the pane's aos-eca-run has to take the slot over once tmux has started it
QUEUE_WAIT = 5         # ours: seconds to read K's queue, for who holds the slots
HOLDERS = 3            # ours: at most so many holders named in a refusal


class Late(Exception):
    """K did not answer before the deadline, or the agent is stopping."""


class Timed(Conn):
    """ecakconn.Conn whose every read gives up (Late) at end (None: never) or once stop() is true."""

    def __init__(self, K, end, stop):
        super().__init__(K)
        self.end, self.stop = end, stop

    def read(self):
        while True:
            left = None if self.end is None else self.end - time.time()
            if select.select([self.c], [], [], 0.5 if left is None else max(0.0, min(0.5, left)))[0]:
                return super().read()
            if self.stop() or (left is not None and left <= 0.5):
                raise Late()


def holders(K, head):
    """'; <queue's first line>' (head) and '; held by <who> (<cli>, <how>, <s> s), ...' from K's queue, kept short; ''
    when the queue cannot be read."""
    rc, text = aosreq.capture(K, [DOMAIN, 'queue'], timeout=QUEUE_WAIT)
    lines = text.splitlines() if rc == 0 else []
    if not lines:
        return ''
    rows = [r.split('\t') for r in lines[1:]]
    hs = [f'{r[5]} ({r[3]}, {r[4]}, {r[2]} s)' for r in rows if len(r) > 5 and r[1] in ('held', 'orphan')]
    more = f' and {len(hs) - HOLDERS} more' if len(hs) > HOLDERS else ''
    return (f'; {lines[0]}' if head else '') + ('; held by ' + ', '.join(hs[:HOLDERS]) + more if hs else '')


def slot_line(root):
    """peek status's line, only when this agent's env names an eca kernel: X/eca/slot as eca-run keeps it
    (ecakslotfile); a file whose eca-run is gone counts as none."""
    if not os.environ.get(ENV):
        return ''
    try:
        with open(os.path.join(root, 'eca', 'slot')) as fh:
            d = json.loads(fh.read())
        live = d['state'] in ('waiting', 'held') and proc_alive((int(d['pid']), d['start']))
        n = f' {d["number"]}' if d['state'] == 'held' else ''
        line = f'slot: {d["state"]}{n} {max(0, int(time.time() - float(d["since"])))} s ({d["cli"]}, {d["how"]})\n'
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        live = False
    return line if live else 'slot: none\n'


class SlotMixin:
    """The screen's slot while eca open opens it (self.screen_slot: (connection, number, key, K) or None)."""

    def slot_take(self, cli, wait, end):
        """Before tmux starts. wait None: refused at once when no slot is free; else waited for until end (time.time()).
        -> None (given, or no eca kernel), or why not (English, one sentence)."""
        self.screen_slot = None
        K = os.environ.get(ENV, '')
        if not K:
            return None
        c = Timed(K, end, lambda: self.stopping)
        frm = ['--from', self.proc] if not any(ch.isspace() for ch in self.proc) else []
        try:
            got = c.ask(['take', cli, '--how', 'screen'] + frm + (['--nowait'] if wait is None else []))
        except Unreachable as e:
            return f'eca open: the eca kernel cannot be reached ({e}); nothing opened'
        except Late:
            c.close()
            if self.stopping:
                return 'eca open: the agent is stopping; nothing opened'
            return (f'eca open --wait: waited {wait:g} s and no eca slot came for the screen ({K}{holders(K, True)}); '
                    f'nothing opened. Wait longer: eca open --wait <seconds>')
        if got[0] != 'slot':
            more = '; eca open --wait [S] waits in its line' if wait is None and 'stopping' not in got[2] else ''
            return f'eca open: no eca slot for the screen ({got[2]}{holders(K, False)}); nothing opened{more}'
        self.screen_slot = (c, got[1], got[2], K)
        return None

    def slot_argv(self, kind, argv):
        """The pane's command: the CLI's argv behind aos-eca-run --adopt when the screen holds a slot."""
        s = getattr(self, 'screen_slot', None)
        return [RUN, '--adopt', str(s[1]), s[2], '--how', 'screen', kind, '--'] + argv if s else argv

    def slot_env(self):
        """The names handed to the pane for its aos-eca-run: AOS_ECA_KERNEL, only when the screen holds a slot."""
        s = getattr(self, 'screen_slot', None)
        return {ENV: s[3]} if s else {}

    def slot_handed(self):
        """tmux has started the pane: wait (ADOPT_WAIT s at most) for K to end this connection with 0, the pane's
        eca-run having adopted the slot. -> None (handed over, or no slot), or why not: then the connection is closed
        (the slot returned) and the screen too."""
        s, self.screen_slot = getattr(self, 'screen_slot', None), None
        if s is None:
            return None
        c = s[0]
        c.end = time.time() + ADOPT_WAIT
        try:
            rc = c.gone()
        except Late:
            rc = None
        c.close()
        if rc == 0:
            return None
        why = self.screen_shut()[1]
        return (f"eca open: the screen's aos-eca-run did not take slot {s[1]} over within {ADOPT_WAIT} s (its command "
                f"could not start, or the pane ended); the slot is returned and the screen closed"
                f"{' (' + why + ')' if why else ''}; nothing opened")

    def slot_drop(self):
        """eca open ends without handing the slot over (refused after the take, tmux failed): the slot is returned."""
        s, self.screen_slot = getattr(self, 'screen_slot', None), None
        if s is not None:
            s[0].close()
