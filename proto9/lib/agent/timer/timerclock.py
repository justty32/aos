# timerclock.py: the clock of the timer proc: which timers are due, calling them, the log line, and the failure event.
# "Due", "Missed", "Failed" in aos-spec/agent/timer. TimerClock is a mixin of timerproc's Timers (self.cv, self.timers, self.running,
# self.calls, self.cwd, self.quit, self.X, self.used, self.asked, self.unsaved, self.save, self.send).
import base64, os, threading, time

import aos_lib as L
import aos_later
from timercmds import local, next_on_grid

LATE = 5                # ours (no spec): a running timer that comes to its time more than 5 s late counts as missed ("Missed" in aos-spec/agent/timer)
TICK = 1.0              # it looks at the clock at least once a second ("Due" in aos-spec/agent/timer: at most 1 s late; and a clock set forward is seen)
IDLE = 60               # ours: nothing to time for 60 s, and the agent is told so ("No timers, no timer proc" in aos-spec/agent/timer)
TAIL = 5                # timer_failed "output": the last 5 lines
KEEP = 65536            # 64 KiB of a target's output held while it runs: as much as a sender reads of a mail door's answer (aos-spec/agent/mail)


def log(msg):
    L.logline('timer', msg)


class TimerClock:
    """The clock and the calls of the timer proc (a mixin of timerproc's Timers)."""
    def due(self, startup=False):
        """Every timer whose time has come: call it, skip it (one still running), or count it missed (startup: its
        time passed while the timer proc was not running; else: more than LATE s late -- asleep, clock set forward)."""
        now = time.time()
        fire = []
        with self.cv:
            for name, t in list(self.timers.items()):
                if t['next'] > now:
                    continue
                late = now - t['next']
                missed = startup or late > LATE
                if t['period'] is None:      # called once: called now however late ("Missed"), then off the list
                    del self.timers[name]
                    if missed:
                        log(f'{name} missed its time ({local(t["next"])}); calling it now (it is called once)')
                    fire.append(t)
                    continue
                if missed:
                    k = int(late // t['period']) + 1
                    t['next'] = next_on_grid(t['anchor'], t['period'], now)
                    if t['missed'] == 'once':
                        log(f'{name} missed {k} time(s); calling it once now (--missed once)')
                        if id(t) in self.running:
                            log(f'{name} skipped: its last call has not ended')
                        else:
                            fire.append(t)
                    else:
                        log(f'{name} missed {k} time(s); not calling it (--missed skip)')
                    continue
                t['next'] = next_on_grid(t['anchor'], t['period'], max(now, t['next']))
                if id(t) in self.running:      # "Due": the last call has not ended -> skip this time
                    log(f'{name} skipped: its last call has not ended')
                    continue
                fire.append(t)
            for t in fire:
                self.running.add(id(t))
        if fire or startup:
            self.save_log()
        self.calls = [c for c in self.calls if c.is_alive()]
        for t in fire:
            th = threading.Thread(target=self.call, args=(t,), daemon=True)
            self.calls.append(th)
            th.start()

    def save_log(self):
        """Save the list; a failure (disk full, folder not writable) is one log line, and the timers go on."""
        try:
            self.save()
        except Exception as e:
            log(f'cannot save the timer list: {type(e).__name__}: {L.one_line(str(e), 200)}')

    def call(self, t):
        name = t['name']
        env = dict(os.environ, AOS_AGENT_SELF=self.X, AOS_TIMER=name)
        for v in ('AOS_HOOK_EVENT', 'AOS_PROC_SELF'):
            env.pop(v, None)
        with self.cv:
            cwd = self.cwd
        argv = [t['target']] + list(t['argv'])
        ns = {}      # could not be started: why (ours, not the target's output, so it may go in the log: "timer's log")
        try:      # "Words with $" in aos-spec/base/req: replaced now from our own env (not AOS_AGENT_SELF, AOS_TIMER)
            words = aos_later.replace(argv)
        except aos_later.CannotCall as e:
            ns['why'] = str(e)
        else:
            rc, out = L.run_capture(words[0], words[1:], base64.b64decode(t['stdin']), timeout=t['timeout'], cancel=self.quit,
                                    env=env, cwd=cwd if os.path.isdir(cwd) else None, nostart=ns, keep=KEEP)
        if ns.get('why'):      # "Failed" in aos-spec/agent/timer: cannot be called -> "exit" null, the English in "output"
            rc, out = None, L.err_text(f'cannot be called: {ns["why"]}')
        with self.cv:
            self.running.discard(id(t))
            t.update(last=rc, cannot_call=bool(ns.get('why')))      # "exit" null alone would read as not yet called in ls: kept apart
        if self.quit.is_set() and rc == 130:      # the timer proc is stopping: the call was ended ("timer when agent stops and starts")
            return
        self.save_log()
        if rc != 0:      # "Failure" in aos-spec/agent/timer: not tried again; the event timer_failed through emit, a line in the log
            why = (f'timed out after {t["timeout"]:g} s' if rc == 124 else
                   f'could not be called: {L.one_line(ns["why"], 300)}' if ns.get('why') else f'exit {rc}')
            log(f'{name} failed ({why}): {aos_later.text(argv)}')
            lines = out.rstrip('\n').splitlines()[-TAIL:]
            self.send({'emit': 'timer_failed', 'data': {'agent': self.X, 'name': name, 'target': aos_later.text(argv),
                                                        'exit': rc, 'output': '\n'.join(lines)}})

    def idle(self):
        """Tell the agent when there was nothing to do for IDLE s: no timer, no call, no unsaved list, no request but ls. With the number
        of requests answered: the agent ends us only when it handed over no more than those, so no add is lost in between."""
        with self.cv:
            if self.timers or self.running or self.unsaved or any(c.is_alive() for c in self.calls):
                self.used = time.monotonic()
            if time.monotonic() - self.used < IDLE:
                return
            self.used, asked = time.monotonic(), self.asked
        self.send({'idle': asked})

    def clock(self):
        try:
            self.clock1()
        except Exception as e:      # a bug must not end in a traceback at exit; one log line, then the timers stop
            log(f'BUG in the clock: {type(e).__name__}')
            self.quit.set()

    def clock1(self):
        try:
            self.due(startup=True)
        except Exception as e:
            log(f'BUG in the clock at start: {type(e).__name__}: {L.one_line(str(e), 200)}')
        while not self.quit.is_set():
            with self.cv:
                nxt = min((t['next'] for t in self.timers.values()), default=None)
                left = TICK if nxt is None else min(max(nxt - time.time(), 0), TICK)
                if left > 0:
                    self.cv.wait(left)
            if self.quit.is_set():
                break
            try:
                self.due()
                self.idle()
            except Exception as e:      # one bad timer or one failed step must not stop the clock: log, wait a tick, go on
                log(f'BUG in the clock: {type(e).__name__}: {L.one_line(str(e), 200)}')
                self.quit.wait(TICK)
