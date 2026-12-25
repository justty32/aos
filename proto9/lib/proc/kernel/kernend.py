# kernend.py: what the kernel does when a proc it started ends by itself: with --end-behavior it starts it again, a few times at most in a while.
# "exec --end-behavior" in aos-spec/proc/kernel/end-behavior. How often, in how long and how soon: K/kernel/conf.json, read anew each time.
# A proc stopped on purpose (kill, sleep, rm, the kernel stopping) never comes here: kernlib's watch() asks only about one that ended by itself.
# Until its next start such a proc is recorded sleeping, so a kernel stopped or cut off in between wakes it when it starts again.
# Also here: a kernel told to stop by SIGTERM counts what that signal ended as put to sleep by the stop.
import json
import os
import stat
import threading
import time

import aos_lib as L
import kernreg

TRIES, WINDOW, WAITS = 3, 600, (2, 10, 60)     # the defaults of "restart_tries", "restart_window", "restart_waits" (seconds)
BUSY_WAIT = 0.5                                # seconds to look again when a call on it has not answered yet
SAME_STOP = 1                                  # seconds: one SIGTERM ended this long before the kernel got its own was ended by the same stop


def _seconds(v):
    return type(v) in (int, float) and 0 <= v <= 86400


def limits(conf):
    """-> (tries, window, waits, a note for the kernel's log or ''). waits: seconds before the first, second ... try, the last
    one repeated. No file or key: the default, silently; a value that does not fit: the default, and the note says so."""
    try:
        with open(conf, encoding='utf-8', opener=lambda p, fl: os.open(p, fl | os.O_NONBLOCK)) as fh:
            d = json.load(fh) if stat.S_ISREG(os.fstat(fh.fileno()).st_mode) else {}
    except FileNotFoundError:
        return TRIES, WINDOW, WAITS, ''
    except (OSError, ValueError, RecursionError) as x:
        return TRIES, WINDOW, WAITS, f'{conf} cannot be read ({x}): starting again keeps the default limits'
    d = d if isinstance(d, dict) else {}
    out, bad = [], []
    for key, default, fits in (('restart_tries', TRIES, lambda v: type(v) is int and v >= 0),
                               ('restart_window', WINDOW, lambda v: _seconds(v) and v > 0),
                               ('restart_waits', WAITS, lambda v: isinstance(v, list) and v and all(map(_seconds, v)))):
        v = d.get(key, default)
        if v is not default and not fits(v):
            bad.append(f'"{key}" is {json.dumps(v)}')
            v = default
        out.append(v)
    return (*out, f'{conf}: {", ".join(bad)}: the default is used' if bad else '')


def wanted(e, failed):
    """Whether --end-behavior asks for another start of the proc of entry e after a run that ended by itself. failed: not exit 0."""
    b = e.get('end_behavior')
    return b == 'always' or (b == 'on-failure' and failed)


def recent(e, window):
    return [t for t in e.get('restarts', ()) if time.monotonic() - t < window]


def facts(e, lim):
    """What ls -j shows of it: {} without an --end-behavior (stay). lim: what limits() gave."""
    if e.get('end_behavior') in (None, 'stay'):
        return {}
    d = {'end_behavior': e['end_behavior'], 'restarts': len(recent(e, lim[1])), 'restart_tries': lim[0], 'restart_window': lim[1]}
    if pending(e):
        d['restarting'] = True
    if e.get('gave_up') is not None:
        d['gave_up'] = e['gave_up']
    return d


def column(e, lim):
    """The same in words, the fourth column of ls -l; '' when there is nothing to say."""
    d = facts(e, lim)
    if not d:
        return ''
    b = d['end_behavior']
    if 'gave_up' in d:
        return f'{b}: gave up after {d["gave_up"]} restarts'
    return (f'{b}: {d["restarts"]} of {d["restart_tries"]} restarts in {d["restart_window"]:g} s' +
            (', starting again soon' if d.get('restarting') else ''))


def pending(e):
    """It ended by itself and its next start is still to come: nobody has started, killed or put it to sleep since."""
    return e['status'] == 'sleeping' and e.get('again') is not None and e['again'] == e.get('since')


class EndMixin:
    """Starting again what ended by itself: a mixin of kernlib.Kernel. Kept in memory only, in a proc's entry e: "restarts" (when each
    try was made, time.monotonic()), "again" (the since of the end a next start is planned for). In the registry too: "gave_up"
    (how many tries were made before it was left stopped), until its next start."""

    told = None      # time.monotonic() when SIGTERM told this kernel to stop

    def told_stop(self):
        """Called from a signal handler: only assigns, no lock, no log."""
        if self.told is None:
            self.told = time.monotonic()

    def stop_ends(self, e, ending):
        """-> ending, or 'sleeping' for one that ends by itself once this kernel was told to stop (as put to sleep by that)."""
        if ending is None and self.told is not None:
            e['why'] = 'shutdown'
            return 'sleeping'
        return ending

    def same_signal(self):
        """A logout signals every process at once, in no set order: a proc that SIGTERM ended just before this kernel was told
        was put to sleep by this stop. One left stopped by gave_up stays so. Call under self.lock, in shutdown."""
        if self.told is None:
            return
        for e in self.procs.values():
            if (e.get('by') == 'self' and e.get('exit') == 'SIGTERM' and e.get('gave_up') is None and e['status'] != 'running'
                    and e.get('gone_at') is not None and self.told - e['gone_at'] <= SAME_STOP):
                e['status'], e['by'] = 'sleeping', 'shutdown'
                kernreg.stamp(e)      # a start planned by --end-behavior is off

    def end_wait(self, i, e):
        """The proc i needs another start: -> seconds to wait before it, or None when the tries are used up (said in the log and by ls).
        Call under self.lock."""
        tries, window, waits, note = limits(os.path.join(self.dir, kernreg.CONF))
        if note:
            self.log(note)
        made = e['restarts'] = recent(e, window)
        if len(made) >= tries:
            e['gave_up'] = len(made)
            self.log(f'{i} was started again {len(made)} times in {window:g} s and does not stay up: it is left stopped '
                     f'("kernel start {i}" starts it)')
            return None
        return waits[min(len(made), len(waits) - 1)]

    def start_again(self, i, e, wait):
        """Start the proc of entry e again in wait seconds, in a thread of its own. Call under self.lock, once its end is recorded."""
        e['again'] = e.get('since')
        self.log(f'{i} ended by itself: it is started again in {wait:g} s (--end-behavior {e.get("end_behavior")})')
        threading.Thread(target=self._start_again, args=(e, e['again'], wait), daemon=True).start()

    def _start_again(self, e, since, wait):
        while wait is not None:
            time.sleep(wait)
            with self.lock:      # by the entry, not the id: a rename may have come
                i = next((i for i, x in self.procs.items() if x is e), None)
                if i is None or not pending(e) or e['again'] != since:
                    return      # someone started, killed, put to sleep or deleted it; or set took the setting away
                if self.closed:      # the kernel stops: it stays sleeping and is woken at the next start as any other
                    e.pop('again')
                    return
                if e.get('busy'):
                    wait = BUSY_WAIT
                    continue
                e.setdefault('restarts', []).append(time.monotonic())
                self.hold(i)
            try:
                rc, msg = self.launch(i, ('sleeping',), expected=since, by='end')      # the same start as a wake: its lists, log, env as they are now
            except (OSError, KeyError) as x:      # e.g. its lists or log cannot be read; deleted this moment
                rc, msg = 1, f'{type(x).__name__}: {x}'
                e['unwoken'] = msg
            finally:
                self.release(e)
            if rc == 0:
                self.log(f'{i} started again')
            else:
                self.log(f'{i} was not started again: {L.one_line(msg)}')
            with self.lock:
                if not pending(e) or e['again'] != since:      # it ran (when it ended at once, watch() has judged that end), or someone was faster
                    return
                if e.get('late') and e.get('boot_behavior') != 'stay':      # its lists cannot be applied yet: tried again as a wake is
                    self.wake_later([e])
                    return
                if self.closed:
                    e.pop('again')
                    return
                wait = self.end_wait(i, e)
                if wait is None:
                    self._leave(i, e)

    def _leave(self, i, e):
        """No more starts: the proc i is stopped, no longer sleeping."""
        e['status'] = 'stopped'
        kernreg.stamp(e)
        kernreg.save_or_say(self, f'{i} is left stopped')
