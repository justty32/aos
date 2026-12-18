# llmknote.py: the line's notices as one object for whoever carries L: the events it is told, a tick every second, "llm quiet", the words for "llm queue".
# Notifier glues the pure watcher (llmkwatch) to the settings files (llmknconf), quiet (llmkquiet) and the sender
# (llmktell). Event calls are cheap and thread-safe (no I/O but the log); saying and mailing happen in tick(), outside
# the lock, so a call made by X's own agent in a round (#42) never waits on its own notice; so is the host's busy(),
# asked only when a notice is waiting and quiet is off. A tick of the thread that finds stop() begun once busy() is back
# takes nothing (stop()'s own last tick does); one that took something first is waited for by stop(), so all it took is
# said, mailed or kept in outbox.json before stop() returns; the sender has a lock of its own (no letter mailed twice).
import os
import threading
import time

from llmknconf import files
from llmkquiet import Quiet
from llmktell import Sender
from llmkwatch import Watcher

TICK = 1.0      # seconds between two ticks


class Notifier:
    """llm_dir: X/llm/. x: X's root. host: None or an llmkhost.Host: has_agent, say(text) -> bool, mail(to, status,
    title, text) -> True | False | None, busy() -> bool (X's agent is not free to be told now). log(msg): one line in X's log. snapshot() -> {"waiting",
    "head" (s the first waiting call has waited), "running", "limit"} or None. clock: time.time (tests give a fake)."""

    def __init__(self, llm_dir, x, host, log, snapshot=None, clock=time.time):
        self.out, self.host, self.snapshot, self.clock = log, host, snapshot, clock
        self.lock = threading.RLock()
        self.watch = Watcher(x)
        self.nconf, self.wconf = files(llm_dir, self.log)
        self.sender = Sender(host, os.path.join(llm_dir, 'outbox.json'), self.log)
        self.watch.worker = self.sender.can_say()
        self.quiet = Quiet(self.log, x)
        self.stop_ev, self.th = threading.Event(), None
        self.ticking = threading.Lock()     # held by the thread's tick from what it takes until it is said, mailed or kept
        with self.lock:
            self.settings(self.clock())

    def settings(self, now):
        """(with self.lock) notify.json and window.json read again when they changed. -> window.json's settings."""
        th, nwhy = self.nconf.get()
        win, wwhy = self.wconf.get()
        self.watch.settings(now, th, win, nwhy, wwhy)
        return win

    def log(self, msg):
        self.out('notify: ' + msg)

    # ----- events (any thread) -----
    def _ev(self, name, *a):
        with self.lock:
            getattr(self.watch, name)(self.clock(), *a)

    def call_ended(self, model, outcome, cls=None, call=None):
        """A call ended. outcome: ok | unreachable | failed (cls: 'too fast', 'HTTP <status>', 'other') | timeout | cut."""
        self._ev('call_ended', model, outcome, cls, call)

    def hook(self, name, outcome, call=None, blockable=None):
        """A hook ran or was removed. outcome: passed | blocked | crashed | timeout | missing | removed."""
        self._ev('hook', name, outcome, call, blockable)

    def limits(self, ok):
        """The limit table was read (ok) or found broken (not ok)."""
        self._ev('limits', ok)

    def ledger(self, ok):
        """A ledger line was written (ok) or could not be (not ok)."""
        self._ev('ledger', ok)

    def started(self, skipped=(), hold=None):
        """L is up: the names of the model list entries skipped, the hold read from hold.json (or None)."""
        self._ev('started', list(skipped), hold)

    def hold_pressed(self, h, replaced=False):
        """h: {"who", "since", "until" (None: no end), "reason"}; times as epoch seconds. replaced: it was held already
        (who, until and reason replaced, since kept)."""
        self._ev('hold_pressed', h, replaced)

    def hold_released(self, by, how='go'):
        """how: 'go' or 'expired'."""
        self._ev('hold_released', by, how)

    def content_hook(self, by, name, event, target):
        """A hook given the calls' content (--content) was added."""
        self._ev('content_hook', by, name, event, target)

    # ----- llm quiet and llm queue -----
    def quiet_call(self, words, frm, out):
        """"llm quiet ..." with --from taken off (raises aoslib.UsageError on bad words: the caller answers 2)."""
        with self.lock:
            return self.quiet.call(words, frm, out, self.clock())

    def queue_words(self):
        """'' or 'quiet until 14:30Z' / 'quiet': to add to the first line of "llm queue"."""
        with self.lock:
            return self.quiet.line(self.clock())

    # ----- time -----
    def tick(self, last=False):
        """One tick. last: stop()'s own last one (the thread's ticks are not)."""
        now = self.clock()
        with self.lock:
            win = self.settings(now)
            snap = self.snapshot() if self.snapshot else None
            if snap is not None:
                self.watch.queue(now, snap.get('waiting', 0), snap.get('head', 0), snap.get('running', 0),
                                 snap.get('limit', '-'))
            self.watch.tick(now)    # busy() is asked only when there is something to tell and quiet is off
            ask = bool(self.watch.untold) and self.sender.can_say() and not self.quiet.active(now)
        free = ask and not self._busy()     # outside the lock: the events and the buttons never wait on it
        held = False
        try:
            with self.lock:
                if self.stop_ev.is_set() and not last:
                    return      # stop() has begun (busy() may have kept this tick long): its last tick says and sends
                if not last:
                    held = self.ticking.acquire()       # stop() waits for it
                letters, logs = self.watch.drain()
                note, t = None, self.clock()
                if self.watch.untold and (not self.sender.can_say() or (free and not self.quiet.active(t))):
                    note = self.watch.take(t, bool(win.get('window')))      # None when nothing is left to tell
            self._hand_on(win, now, note, letters, logs)
        finally:
            if held:
                self.ticking.release()

    def _hand_on(self, win, now, note, letters, logs):
        """What one tick took: logged, said, mailed (or kept in outbox.json)."""
        for m in logs:
            self.log(m)
        if note is not None and not self.sender.say(note[0]):
            with self.lock:
                self.watch.put_back(note[1])
        for x in letters:
            self.sender.letter(win.get('window'), x['title'], x['text'], now)
        self.sender.flush(now)

    def _busy(self):
        f = getattr(self.host, 'busy', None)
        try:
            return bool(f()) if callable(f) else False
        except Exception:
            return False

    def start(self):
        """A thread that ticks every second until stop()."""
        def run():
            while not self.stop_ev.wait(TICK):
                try:
                    self.tick()
                except Exception as e:      # one bad tick must not end the notices, nor the line
                    self.log(f'tick failed: {type(e).__name__}: {e}')
        self.th = threading.Thread(target=run, daemon=True)
        self.th.start()

    def stop(self):
        """The thread ends; one last tick sends (or keeps in outbox.json) what is waiting. A tick of the thread still in
        busy() is not waited for (it takes nothing then); one that took something is: its log, say and mail last no
        longer than the last tick's own."""
        self.stop_ev.set()
        if self.th is not None:
            self.th.join(TICK + 1)
        with self.lock:         # a tick past its check holds self.ticking already; any later one finds stop() begun
            pass
        with self.ticking:      # what that tick took is said, mailed or kept first
            pass
        try:
            self.tick(last=True)
        except Exception as e:
            self.log(f'last tick failed: {type(e).__name__}: {e}')
