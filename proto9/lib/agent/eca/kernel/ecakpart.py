# ecakpart.py: the eca-kernel part -- K/eca-kernel/, its status, its tick, starting and stopping; the words are its mixins'.
# "What the eca kernel is", "K is a proc", "When the eca kernel stops" and "When the eca kernel starts again" in aos-spec/agent/eca/kernel:
# whoever carries it (eca-kernel, a stand-alone proc) owns K/.sock, K/state, the signals and the process; the part owns its domain folder. Mixins: ecakdom (the words), ecaktake (take,
# adopt, a slot's end), ecakturn (the queue, whose turn), ecakline (queue, drop, move_to, limit), ecakmeasure (the
# scopes), ecakledger (the ledger); the table is ecaklimit. Nothing is kept across a restart: numbers start at 1.
import os, threading, time

import aos_lib as L
import proclib as P
from ecakbase import DOMAIN, STOP_WAIT, TICK
from ecakdom import DomMixin
from ecakledger import LedgerMixin
from ecaklimit import Limits
from ecakline import LineMixin
from ecakmeasure import MeasureMixin
from ecaktake import TakeMixin
from ecaktotal import Total
from ecakturn import TurnMixin


class EcaPart(DomMixin, TakeMixin, TurnMixin, LineMixin, MeasureMixin, LedgerMixin):
    """The eca-kernel domain of K. Life: up() (status, the log line, the tick), dom() for every "eca-kernel ..." call;
    stop() (waiting and new callers answer stopping, held connections are closed), wait_done(), close()."""

    def __init__(self, root, carrier_stopping):
        self.root = root
        self.dir = os.path.join(root, DOMAIN)
        os.makedirs(self.dir, exist_ok=True)
        self.carrier_stopping = carrier_stopping
        self.cv = threading.Condition(threading.RLock())
        self.ledger_lock = threading.Lock()      # taken alone, never with self.cv held
        self.q, self.n, self.stopping = [], 0, False
        self.limits = Limits(self.dir)
        self.total = Total(root, self.limits, self.log)
        self.status_text = None
        self.end = threading.Event()

    def log(self, msg):
        L.logline(DOMAIN, msg)

    def fail_text(self, msg):
        return f'eca kernel {self.root}: {msg}'

    def up(self):
        self.update_state()
        self.log(f'up: {self.root} (limits {self.limits.path}; nothing kept from before: numbers start at 1)')
        threading.Thread(target=self.tick_loop, daemon=True).start()

    def tick_loop(self):
        self.total.sync()      # what the last K left on the slice may not be what the table says now
        while not self.end.wait(TICK):
            if self.carrier_stopping() and not self.stopping:
                self.stop()
            self.measure_tick(time.time())

    def status_now(self):
        with self.cv:
            return 'stopping' if self.stopping else 'busy' if self.q else 'idle'

    def update_state(self):
        """idle / busy / stopping in K/eca-kernel/status, written when it changes (K/state is the proc's)."""
        with self.cv:
            s = self.status_now()
            if s == self.status_text or self.status_text == 'ended':
                return
            self.status_text = s
            P.write_file(os.path.join(self.dir, 'status'), s + '\n')

    def stop(self):
        """ctl stop or SIGTERM: the waiting and new callers answer stopping (1); the held connections are closed by
        their handlers (ecaktake.hold), each slot booked; no CLI is touched."""
        with self.cv:
            self.stopping = True
            self.cv.notify_all()
        self.update_state()

    def wait_done(self):
        """Until every take and adopt handler has answered (at most STOP_WAIT s); orphans have none."""
        end = time.time() + STOP_WAIT
        with self.cv:
            while any(x['state'] != 'orphan' for x in self.q) and time.time() < end:
                self.cv.wait(0.1)

    def close(self):
        """Ended: the orphans are booked as they are (their CLIs run on, not counted any more); status goes."""
        with self.cv:
            left, self.q = list(self.q), []
            self.status_text = 'ended'
        for e in left:
            if e['state'] != 'waiting':
                self.read_last(e)
                self.book(e, None)
        self.end.set()
        self.total.close()
        try:
            os.unlink(os.path.join(self.dir, 'status'))
        except OSError:
            pass
