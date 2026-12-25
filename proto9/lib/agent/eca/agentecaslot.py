# agentecaslot.py: an eca's slot at the eca kernel as the agent holds and sees it: eca open takes the screen's slot and hands it to the pane's aos-eca-run; peek's slot line.
# "eca-run" and "X/eca/slot" in aos-spec/agent/eca/kernel/impl/run, "adopt" in aos-spec/agent/eca/kernel.
# Only when the eca's llm line names an eca kernel K (eca-llm --eca-kernel K; none: not counted):
# eca open, after its own refusals and before tmux starts, asks K "take <cli> --how screen --from X" itself (--nowait, or with --wait waiting in K's line until the one
# deadline of that --wait); K unreachable is refused at once (no 30 s of retrying here). Given: the pane runs
# `aos-eca-run --eca-kernel K --adopt <number> <key> --how screen <cli> -- <the CLI>` and the agent keeps its connection until K ends
# it with 0 (adopted); not adopted within ADOPT_WAIT s, the connection is closed (the slot returned) and the screen
# closed. From then the slot is the pane's eca-run's: whatever ends the CLI (eca close, the agent stopping, the CLI
# quit, the tmux server ended) ends eca-run and returns it; nothing here tells K. A mixin of agent.Agent.
import json
import os
import select
import time

import aos_req
from aos_kill import proc_alive
from agentbase import log
from ecakbase import DOMAIN, unnamed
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
    rc, text = aos_req.capture(K, [DOMAIN, 'queue'], timeout=QUEUE_WAIT)
    lines = text.splitlines() if rc == 0 else []
    if not lines:
        return ''
    rows = [r.split('\t') for r in lines[1:]]
    hs = [f'{r[5]} ({r[3]}, {r[4]}, {r[2]} s)' for r in rows if len(r) > 5 and r[1] in ('held', 'orphan')]
    more = f' and {len(hs) - HOLDERS} more' if len(hs) > HOLDERS else ''
    return (f'; {lines[0]}' if head else '') + ('; held by ' + ', '.join(hs[:HOLDERS]) + more if hs else '')


def unreachable_why(K, e):
    """Why the eca kernel K cannot be reached (e: what Unreachable said): a fixed link (kernel/links.json of a kernel above,
    made by aos-link) that is not there, or leads to nothing, is said as such."""
    link = os.path.islink(K)
    if os.path.lexists(K) and (not link or os.path.exists(K)):
        return str(e)
    conf, x = '', os.path.dirname(os.path.abspath(K))
    while x != os.path.dirname(x):
        if os.path.isdir(os.path.join(x, 'kernel')):
            if not os.path.relpath(os.path.abspath(K), x).startswith('kernel/procs/'):      # no link of the file is in there
                conf = os.path.join(x, 'kernel', 'links.json')
            break
        x = os.path.dirname(x)
    if link:
        named = f'; {conf} is the file that names it' if conf else ''
        return f'the link {K} leads to nothing: its target {os.readlink(K)} is not there{named}'
    return f'the fixed link {K} is not there; {conf} is the file that names it, and aos-link makes it' if conf else str(e)


def slot_line(root, K):
    """peek status's line, only when the llm line names an eca kernel K: X/eca/slot as eca-run keeps it
    (ecakslotfile); a file whose eca-run is gone counts as none."""
    if not K:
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


def slot_held(root, cli, K):
    """-> (number, key) of the slot of K that X/eca/slot says a live aos-eca-run holds for this cli, or None."""
    try:
        with open(os.path.join(root, 'eca', 'slot')) as fh:
            d = json.loads(fh.read())
        if d['state'] == 'held' and d['cli'] == cli and d['kernel'] == K and isinstance(d['key'], str) and proc_alive((int(d['pid']), d['start'])):
            return int(d['number']), d['key']
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


class SlotMixin:
    """The screen's slot while eca open opens it (self.screen_slot: (connection, number, key, K) or None)."""

    def slot_take(self, cli, wait, end, K):
        """Before tmux starts. wait None: refused at once when no slot is free; else waited for until end (time.time()).
        -> None (given, or K '': no eca kernel), or why not (English, one sentence)."""
        self.screen_slot = None
        if not K:
            return None
        c = Timed(K, end, lambda: self.stopping)
        why = unnamed(self.proc)
        if why:
            log(f'eca: warning: {why}')
        frm = [] if why else ['--from', self.proc]
        try:
            got = c.ask(['take', cli, '--how', 'screen'] + frm + (['--nowait'] if wait is None else []))
        except Unreachable as e:
            return f'eca open: the eca kernel cannot be reached ({unreachable_why(K, e)}); nothing opened'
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

    def slot_yield(self, cli, K):
        """The yielding open's slot, before anything is stopped: a free one, else the one the call's (or the staying CLI's)
        aos-eca-run holds, passed on as a screen's (adopt --how screen). -> None, or why not: nothing was cut."""
        why = self.slot_take(cli, None, None, K)
        if why is None:
            return None
        held = slot_held(self.proc, cli, K)
        if held is None:
            return why
        c = Timed(K, time.time() + ADOPT_WAIT, lambda: self.stopping)
        try:
            got = c.ask(['adopt', str(held[0]), held[1], '--how', 'screen'])
        except (Unreachable, Late):
            c.close()
            return why
        if got[0] == 'slot':
            self.screen_slot = (c, got[1], got[2], K)
            return None
        c.close()
        if self.slot_take(cli, None, None, K) is None:      # it was gone meanwhile: its place is free
            return None
        return f'eca open: no eca slot for the screen ({got[2]}{holders(K, False)}); nothing opened'

    def slot_argv(self, kind, argv):
        """The pane's command: the CLI's argv behind aos-eca-run --adopt when the screen holds a slot."""
        s = getattr(self, 'screen_slot', None)
        return [RUN, '--eca-kernel', s[3], '--adopt', str(s[1]), s[2], '--how', 'screen', kind, '--'] + argv if s else argv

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
