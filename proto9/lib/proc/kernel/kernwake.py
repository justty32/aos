# kernwake.py: waking the procs a kernel put to sleep when it starts again, and trying again for a while those whose ns lists cannot be applied yet.
# "When the kernel stops and starts again" in aos-spec/proc/kernel. In a tree each kernel wakes its own procs, side by side: a list may name
# a path that another kernel's proc only makes some moments later (the sock of a service, a link to it).
import signal
import threading
import time

import aos_lib as L
import kernreg
from kernfacts import ended, sock_mark

WAKE_WAITS = (0.5, 1, 2, 4, 8, 15)     # seconds between two tries, the last one repeated
WAKE_FOR = 600                         # seconds after the first try that trying ends: then it stays sleeping until "wake", "start" or the next start
WAKING = 3                             # seconds: one that a waking kernel started and that failed within them, before it had a sock, did not wake
TOLD = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)     # ended by one of these: someone stopped it, it did not fail


class WakeMixin:
    """Waking: a mixin of kernlib.Kernel. A proc's entry e has "late" (why its lists could not be applied, set by launch) only while such a wake stands failed;
    "unwoken" is why its last start failed, whatever the reason; "waking" is when this kernel started it by itself and which sock was left at
    P/.sock then, until it has its own (both memory only; "unwoken" is in "ls -j")."""

    wakes = 0      # how often wake_all ran: a wait begun before the last one (its kernel was taken off and back on) ends

    def wake_all(self, stop=None):
        """The procs put to sleep when the kernel last stopped wake up when it starts again; so do the ones
        it was running when it was cut off that load() did not take back ("When the kernel stops and starts again" in aos-spec/proc/kernel).
        By "exec --boot-behavior" one is left sleeping (stay), or started though it was stopped (always: it counts as sleeping from here on).
        Each is tried once before this returns. stop: an Event set when a stop is asked; the rest are then left sleeping."""
        with self.lock:
            self.wakes += 1
            for e in self.procs.values():      # busy: a call is starting it right now
                if e['kind'] == 'exec' and e['status'] == 'stopped' and e.get('boot_behavior') == 'always' and not (e.get('staging') or e.get('busy')):
                    e['status'] = 'sleeping'
                    kernreg.stamp(e)
            ids = [i for i, e in self.procs.items() if e['status'] == 'sleeping' and e.get('boot_behavior') != 'stay']
        late = []
        for i in ids:
            if self.closed or (stop is not None and stop.is_set()):      # "Once it starts stopping, it accepts no new calls" in aos-spec/proc/main: the rest stay sleeping
                return
            late.append(self.wake_one(i))
        self.wake_later([e for e in late if e], stop)

    def wake_one(self, i):
        """Start the proc i if it is still sleeping, and say in the log how that went. -> its entry when its lists could not be applied, else None."""
        e = self.hold(i, 'sleeping')      # still there under this id, still sleeping (a kernel rename may have come first)
        if not e:
            return None
        was = e.get('late')
        try:
            rc, msg = self.launch(i, ('sleeping',), by='kernel')
        except OSError as x:      # only this one: the others are still tried
            e['unwoken'] = str(x)
            self.log(f'{i} did not wake: {x}')
            return None
        finally:
            self.release(e)
        late = e.get('late') if rc else None
        if rc == 0:
            self.log(f'{i} woken')
        elif not late or late != was:      # the same reason again is not said again
            self.log(f'{i} did not wake: {L.one_line(msg)}' + (f' It is tried again for {WAKE_FOR} s.' if late and not was else ''))
        return e if late else None

    def not_up(self, e, p, said, sp):
        """A run of the entry e ended, not with exit 0: -> why it counts as not woken (it stays sleeping, "When the kernel stops and
        starts again" in aos-spec/proc/kernel), or '' for one that had started. said: what it left in its state; sp: P/.sock, not cleaned up yet."""
        at, was = e.pop('waking', None) or (None, None)
        if at is None or -p.returncode in TOLD or sock_mark(sp) not in (None, was) or not said and time.monotonic() - at > WAKING:
            return ''
        return f'it ended at once ({ended(p.returncode)})' + (f': {said}' if said else '')

    def wake_later(self, late, stop=None):
        """Try the entries late again, in a thread of its own, until each is woken or someone else changed it, or WAKE_FOR is over."""
        if late:
            with self.lock:
                left = [(e, e.get('since')) for e in late]
            threading.Thread(target=self._wake_later, args=(left, self.wakes, stop), daemon=True).start()

    def _wake_later(self, left, turn, stop):
        def over():
            return self.closed or self.wakes != turn or (stop is not None and stop.is_set())
        end, n = time.monotonic() + WAKE_FOR, 0
        while left and time.monotonic() < end:
            time.sleep(WAKE_WAITS[min(n, len(WAKE_WAITS) - 1)])
            n += 1
            for e, since in list(left):
                if over():
                    return
                with self.lock:      # by the entry, not the id: a rename may have come; since: it ran in between (then put to sleep by someone)
                    i = next((i for i, x in self.procs.items() if x is e), None)
                    if e['status'] != 'sleeping' or e.get('since') != since or e.get('boot_behavior') == 'stay':
                        i = None
                if i is None or not self.wake_one(i):
                    left.remove((e, since))
        for e, _ in left:
            with self.lock:
                i = next((i for i, x in self.procs.items() if x is e), None)
            if i is not None and not over():
                e.pop('again', None)      # kernend.py handed it over: no start is planned any more
                self.log(f'{i} did not wake in {WAKE_FOR} s: it stays sleeping ("kernel wake {i}" tries again)')
