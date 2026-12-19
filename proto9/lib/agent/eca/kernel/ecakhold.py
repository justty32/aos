# ecakhold.py: eca-run's side of a slot -- getting it from K (retrying 30 s), keeping it, taking it again when K's connection drops.
# "eca-run", "When the eca kernel cannot be reached" and "When the eca kernel starts again" in aos-spec/agent/eca/kernel/impl/run: K's 1 before the slot is eca-run's 75 (not
# now), its 5 or 2 (and any refusal of adopt) eca-run's 125; K unreachable at the start is tried again for 30 s, then
# 125. Once the CLI runs, a dropped connection (K stopped or died) leaves the CLI alone: every AGAIN_EVERY s eca-run
# asks again with take --again, which K always grants, and tells the scope again.
import threading, time

from ecakbase import NOT_NOW, RUN_FAILED, RUN_NOT_NOW
from ecakconn import Conn, Unreachable

REACH_FOR = 30         # seconds K may stay unreachable before eca-run gives up (before the CLI starts)
RETRY_EVERY = 1        # ours: seconds between two tries meanwhile
AGAIN_EVERY = 3        # ours: seconds between two take --again after K's connection dropped under a running CLI


class Hold:
    """first() (on a thread) ends with done set and either number/key (given) or fail = (exit code, words).
    keep(scope) (on a thread, once the CLI runs) holds it until the process ends."""

    def __init__(self, K, cli, how, frm, adopt, slotfile):
        self.K, self.cli, self.how, self.frm, self.adopt, self.slotfile = K, cli, how, frm, adopt, slotfile
        self.done, self.lock = threading.Event(), threading.Lock()
        self.number = self.key = self.fail = self.conn = None
        self.scope, self.since = None, None

    def words(self, again=False):
        if self.adopt and not again:
            return ['adopt', str(self.adopt[0]), self.adopt[1]]
        w = ['take', self.cli, '--how', self.how] + (['--again'] if again else [])
        return w + (['--from', self.frm] if self.frm else [])

    def first(self, nowait):
        """Ask K until it answers (K unreachable: again every RETRY_EVERY s for REACH_FOR s, counted from the
        first failure in a row)."""
        argv, down = self.words() + (['--nowait'] if nowait and not self.adopt else []), None
        while True:
            c = Conn(self.K)
            try:
                got = c.ask(argv)
            except Unreachable as e:
                down = down or time.time()
                if time.time() - down >= REACH_FOR:
                    self.fail = (RUN_FAILED, f'eca kernel unreachable for {REACH_FOR} s: {e}; the CLI was not started')
                    break
                time.sleep(RETRY_EVERY)
                continue
            if got[0] == 'slot':
                self.conn, self.number, self.key, self.since = c, got[1], got[2], time.time()
                break
            c.close()
            rc = RUN_NOT_NOW if got[1] == NOT_NOW and not self.adopt else RUN_FAILED
            self.fail = (rc, f'no slot ({got[1]}): {got[2]}; the CLI was not started')
            break
        self.done.set()

    def keep(self, scope):
        """The CLI runs: tell K its scope, hold the connection; when K drops it, take --again until it is given again."""
        self.scope = scope
        c = self.conn
        while True:
            if c is not None:
                if scope:
                    c.send(f'scope {scope}\n')
                if c.gone() == 0:      # adopted away by another connection: the slot is that one's now
                    return
            time.sleep(AGAIN_EVERY)
            c = Conn(self.K)
            try:
                got = c.ask(self.words(again=True))
            except Unreachable:
                c = None
                continue
            if got[0] != 'slot':      # K stopping again: later
                c.close()
                c = None
                continue
            with self.lock:
                self.number, self.key = got[1], got[2]
            self.slotfile.write('held', self.number, self.since)
