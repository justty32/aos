# agentyield.py: "Giving way to a person" in aos-spec/agent/eca: a person's open stops the running call, keeps the round, holds the loop; a mixin of agent.Agent.
# The words between the two programs, the signals, the quiet time and the lines shown are in aos-spec/agent/eca/impl/yield.
# The hold is self.held (the body's field: no round starts while it is set), ours when it has "by": "eca":
#   {"since", "ran" (s the cut call had run, or None), "escaped" (no quiet release: a person stopped the yielded round's
#    turn, or it could not be put in; kept with the group), "go" (ctl retry asked), "last" (the last time the screen was
#    seen busy), "a2a", "panes" [(pid, start)], "quiet" (the quiet time in s as last read, None: never)}
# The kept round itself is the body's (retryq, kind "yielded"; r["yield"] on a running one tells it to give way).
# Nothing here waits on a process, a file, tmux or a socket with self.cv held.
import io
import signal
import threading
import time

import aos_kill as K
import aos_lib as L
import aos_time
import ecaa2a as A2A
import ecainterject as I
import ecalib as E
import ecaquiet as Q
import ecascreen as S
from agentbase import log, reply
from agentround import GAVE_WAY

YIELD_QUIET_S = 600       # seconds with no turn in the screen and nothing typed there, then the hold ends
YIELD_GRACE_S = 3.0       # seconds the stopped call has to end after the stop began, then its whole process tree is killed
STOP_CAP = 30.0           # seconds in all for the call to end, else open refuses
LEFT_WAIT = 5.0           # seconds what was below the stopped CLI has to be gone once the call is, then it is killed
TERM_WAIT = 8.0           # seconds in all a CLI left by a screen that is gone has: SIGTERM at LEFT_WAIT, SIGKILL at this
STOP_POLL = 0.02          # seconds between two looks while the call is stopped
WALK_EVERY = 0.1          # seconds between two walks of /proc for what is below the CLI, after the first second
WATCH_POLL = 1.0          # seconds between two looks of the hold's watcher
STOPPED = 'eca open: the agent is stopping; nothing opened'
NO_GO = 'nothing to retry now: a person has the screen; the kept messages run after it is left'


def waits(n):
    """", N messages wait" of a line shown; '' with none."""
    return f', {n} message waits' if n == 1 else f', {n} messages wait' if n else ''


def they(ids, n):
    """'it runs' when one thing waits (the yielded round alone, or one message), else 'they run'."""
    return 'it runs' if bool(ids) + n == 1 else 'they run'


def cut_round(g):
    """Is the stopped group g the round that gave way? One of kind "yielded" can also be only messages that waited (kept that
    way at a stop, so they run by themselves after a start): those carry no reminder data and another reason."""
    return g.get('kind') == 'yielded' and bool(g.get('yielded') or g.get('escaped') or g.get('reason') == GAVE_WAY)


class YieldMixin:
    """The yielding open, the hold and what ends it."""

    # ----- "When open gives way" -----
    def eca_open_yield(self, out):
        """"eca open --yield" (X/eca/.exec sends it for a person's open -a without --wait). Refusals first, then the screen's
        slot, then the call is stopped and the round kept, then the screen opens. Another CLI than claude: as eca open."""
        name = self.screen_name()
        attach = f'attach: {E.attach_cmd(self.root())}\n'
        if self.screen_up():
            out.write(attach + name + '\n')
            return 0
        line, refused = self.open_line()
        if refused:
            return reply(out, *refused)
        if line[0] != 'claude':
            return self.eca_open(out, None)
        refused = self.yield_claim()
        if refused:
            return reply(out, 1, refused)
        try:
            return self.yield_open(out, name, attach)
        finally:
            self.slot_drop()      # a slot not handed to the pane is returned
            self.screen_release()

    def yield_claim(self):
        """(self.cv not held) Claim the screen with a call in flight or not (screen_claim waits for none): from here no model
        call starts. Another open has it: waited for. -> None, or why not."""
        with self.cv:
            while getattr(self, 'screen_opening', False) and not self.stopping:
                self.cv.wait(0.5)
            if self.stopping:
                return STOPPED
            self.screen_opening = True
        return None

    def yield_open(self, out, name, attach):
        """(the screen claimed) The rest of eca open --yield. Nothing is changed before the hold is set."""
        if self.screen_up():      # another open got there while this one waited
            out.write(attach + name + '\n')
            return 0
        line, refused = self.open_line()      # read again: agent llm set may have changed it
        if refused:
            return reply(out, *refused)
        if line[0] != 'claude':
            return reply(out, 1, 'eca open: the llm line changed while this waited; run it again; nothing opened')
        with self.cv:
            c = getattr(self, 'llm_call', None)
            if c and c.get('cli') not in (None, 'claude'):      # the llm line changed during another CLI's call: that one is not cut
                return reply(out, 1, self.busy_refusal(c))
        why = self.open_check(line[0], line[1], line[3], line[2]) or self.slot_yield(line[0], (line[2] or {}).get('kernel', ''))
        if why:
            return reply(out, 1, why)
        if self.stopping:
            return reply(out, 1, STOPPED)
        a2a = bool((line[2] or {}).get('a2a')) and line[0] in A2A.HAS_INBOX
        old = self.yield_old_panes()      # read before the new hold takes the old one's place
        r, c, h = self.yield_mark(a2a)
        watched = False
        try:
            why, jobs = self.yield_stop(r, c)
            ended = f'ended background work: {jobs}\n' if jobs else ''
            if not why:
                self.yield_end_panes(old)
                if h is not None and not self.yield_left():      # the answer came complete and nothing else waits
                    self.yield_end(h, 'nothing waits')
                    h = None
                why = STOPPED if self.stopping else None
            if why:
                out.write(ended)
                return reply(out, 1, why)
            buf = io.StringIO()      # the "gave way:" line goes before eca open's own two lines, which end with the name
            rc = self.screen_make(*line, name, attach, buf)
            if rc:
                out.write(ended + buf.getvalue())
                return rc
            self.screen_note()
            if self.stopping:      # it came while the screen was opening: none stays behind the agent
                self.screen_shut((1.5, 1.5, 0.5))
                out.write(ended)
                return reply(out, 1, STOPPED)
            gave = ''
            if h is not None:
                self.yield_watch(h)
                watched, gave = True, self.yield_reply(h) + '\n'
            out.write(gave + ended + buf.getvalue())
            return 0
        finally:
            if h is not None and not watched:      # no screen, or it cannot be watched: the yielded round runs again at once
                self.yield_end(h, 'the screen did not open')

    def yield_old_panes(self):
        """(self.cv not held) the processes of the last screen: noted when it opened, and by the hold there now."""
        with self.cv:
            h = self.held
            return list(set((h.get('panes') or [] if h else []) + getattr(self, 'screen_panes', [])))

    def yield_end_panes(self, panes):
        """(self.cv not held) A screen gone a moment ago may still have its CLI ending: waited for, then ended (SIGTERM,
        TERM_WAIT later SIGKILL), so two CLIs never work on one conversation. One line in X/log when it was not gone already.
        Nothing is done unless tmux itself says there is no screen (one that cannot be asked is no answer)."""
        start, how = time.monotonic(), 'ended by itself'
        if not any(K.proc_alive(x) for x in panes) or not S.gone(self.root()):
            return
        for wait, sig in (LEFT_WAIT, signal.SIGTERM), (TERM_WAIT, signal.SIGKILL):
            while any(K.proc_alive(x) for x in panes) and time.monotonic() < start + wait and not self.stopping:
                time.sleep(STOP_POLL)
            left = [x for x in panes if K.proc_alive(x)]
            if not left:
                break
            if self.stopping or sig == signal.SIGKILL:
                how = 'was killed'
                K.stop_kill(left)
                break
            how = 'was ended'
            K.kill_procs(left, sig)
        log(f'eca: the CLI of the screen that is gone {how} after {time.monotonic() - start:.1f} s; the next one starts only now')

    def yield_mark(self, a2a):
        """(self.cv not held) The point of no return: read the round and the call, tell the round to give way, hold the loop,
        save (a kill -9 from here on finds the round as yielded). -> (the round or None, the call or None, the hold or None)."""
        quiet = self.quiet_s()
        with self.cv:
            r, c, h = self.round, getattr(self, 'llm_call', None), None
            ran = time.time() - c['since'] if c and c['what'] == 'round' and r is not None else None
            if r is not None:
                r['yield'] = {'at': time.time(), 'ran': ran}
            if r is not None or self.retryq or self.inbox:
                if ran is None:      # a round kept before and not yet run again: what it was cut after
                    ran = next((g['yielded']['ran'] for g in self.retryq if g.get('yielded')), None)
                h = self.held = self.yield_new(ran, a2a, quiet)
        if h is not None:
            saved = False
            try:
                self.save()
                self.update_state()
                saved = True
            finally:
                if not saved:      # nothing was stopped yet: the round goes on as it was, and no hold stays
                    with self.cv:
                        if r is not None:
                            r.pop('yield', None)
                    self.yield_end(h, 'the agent failed while setting it')
        return r, c, h

    def yield_stop(self, r, c):
        """(self.cv not held) Stop the call c (None: none) and end a CLI that only stays. A round's call: SIGTERM to the CLI
        on record, once each CLI; after YIELD_GRACE_S the model call's process tree is killed. Not r['cancel']: that is ctl
        cancel. -> (why open refuses or None, the background work ended or '')."""
        seen = set()      # the keeper, the CLI and all that was below them: waited for, so two CLIs never work on one conversation

        walked = [0.0, 0.0]      # the first look's time, the last walk's

        def look():
            rec = I.record(self.proc) or {}
            now = time.monotonic()
            walked[0] = walked[0] or now
            tops = [x for x in rec.values() if x and K.proc_alive(x)]
            if any(x not in seen for x in tops) or now - walked[0] < 1 or now - walked[1] >= WALK_EVERY:
                walked[1] = now
                seen.update(tops)
                seen.update(K.procs_below(*[x[0] for x in tops]))
            return rec

        if c is not None:
            look()      # before any signal: once the CLI ends, what it left running is no longer below it
            if c['what'] != 'round':
                ev = getattr(self, 'compact_ev', None)
                if ev is not None:
                    ev.set()      # it ends as a failed compact
            start, told = time.monotonic(), set()
            while True:
                with self.cv:
                    live = self.llm_call is not None or (c['what'] == 'round' and r is not None and self.round is r
                                                          and not self.round_waits)
                rec = look()
                if not live:
                    break
                if self.stopping:
                    return STOPPED, ''
                took = time.monotonic() - start
                if took >= STOP_CAP:
                    return (f'eca open: the running call did not end within {STOP_CAP:g} s; nothing opened (the round is kept '
                            'and runs again)'), ''
                if c['what'] == 'round':
                    cli = rec.get('cli')
                    if took >= YIELD_GRACE_S:
                        for p, what in self.round_procs.copy().items():
                            if what == 'the model call':
                                L.killtree(p)
                    elif cli and cli not in told and K.proc_alive(cli):
                        K.kill_procs([cli], signal.SIGTERM)
                        told.add(cli)
                time.sleep(STOP_POLL)
        jobs = ''
        rec = look()
        if rec.get('cli') and K.proc_alive(rec['cli']):      # one that only stays (also: the call answered and left work)
            what = self.kept_end('a person opened the screen')
            jobs = '' if what in (None, 'nothing listed') else what
        end = time.monotonic() + LEFT_WAIT
        while any(K.proc_alive(x) for x in seen) and time.monotonic() < end and not self.stopping:
            time.sleep(STOP_POLL)
        K.stop_kill([x for x in seen if K.proc_alive(x)])
        return None, jobs

    # ----- "The hold" -----
    def quiet_s(self):
        """(self.cv not held: it reads a file) -> the quiet time of the hold in s, None: never (ecaquiet.read); one line in
        X/log for each new wrong content of the file."""
        q, bad = Q.read(self.root(), YIELD_QUIET_S)
        if bad and bad != getattr(self, 'quiet_bad', None):
            log(f'eca: warning: {bad[1]}')
        self.quiet_bad = bad
        return q

    def yield_new(self, ran, a2a, quiet, escaped=False):
        now = time.time()
        return {'by': 'eca', 'since': now, 'ran': ran, 'escaped': escaped, 'go': False, 'last': now, 'a2a': a2a, 'panes': [],
                'quiet': quiet}

    def yield_hold(self, ran, escaped=False, replacing=None):
        """(self.cv not held) A hold on a screen already open (a yielded round stopped there, or could not go in; a start:
        replacing = restore's hold, and nothing is done when another has taken its place). -> True: held."""
        llm = self.llm_seen()
        cli = E.split_llm(llm)
        a2a = bool(cli and cli[0] in A2A.HAS_INBOX and (self.eca_a2a(llm) or {}).get('a2a'))
        quiet = self.quiet_s()
        with self.cv:
            if replacing is not None and self.held is not replacing:
                return False
            h = self.held = self.yield_new(ran, a2a, quiet, escaped)
        watched = False
        try:
            self.yield_watch(h)
            watched = True
            self.update_state()
        finally:
            if not watched:
                self.yield_end(h, 'it cannot be watched')
        return True

    def yield_ids(self):
        """(with self.cv held) the ids of the rounds that gave way and wait."""
        ids = [i for g in self.retryq if cut_round(g) for i in g['ids']]
        r = self.round
        return ids + (list(r['ids']) if r is not None and r.get('yield') else [])

    def yield_count(self):
        """(with self.cv held) how many messages wait behind the yielded round."""
        return len(self.inbox) + sum(len(g['ids']) for g in self.retryq if not cut_round(g))

    def yield_left(self):
        """(self.cv not held) Does anything wait for the screen to be left: a kept round, a message, a round giving way?"""
        with self.cv:
            return bool(self.inbox or self.retryq or (self.round is not None and self.round.get('yield')))

    def yield_after(self, h):
        """What lets them in, after /exit: ' or N min quiet' where the quiet time counts."""
        return Q.or_words(h)

    def yield_reply(self, h):
        with self.cv:
            ids, n = self.yield_ids(), self.yield_count()
        cut = ('no round cut' if not ids else '1 round held between two model calls' if h['ran'] is None else
               f'1 round cut after {h["ran"]:.0f} s')
        return f'gave way: {cut}{waits(n)}; {they(ids, n)} after /exit{self.yield_after(h)}'

    def yield_short(self, h, ids, n):
        """The note on the screen's own status line."""
        cut = '0 cut' if not ids else '1 held' if h['ran'] is None else '1 cut'
        left = f', {n} wait{"s" if n == 1 else ""}' if n else ''
        return f' gave way: {cut}{left}; {they(ids, n).split()[1]} after /exit{self.yield_after(h)} '

    def yield_lines(self):
        """(with self.cv held) the "yielded:" line of agent status while a hold of ours lasts."""
        h = self.held
        if not h or h.get('by') != 'eca':
            return []
        ids, n = self.yield_ids(), self.yield_count()
        cut = f'; cut after {h["ran"]:.0f} s' if ids and h['ran'] is not None else ''
        return [f'yielded: {" ".join(ids) if ids else "no round"} since {aos_time.utc_iso(h["since"])} (a person has the screen{cut})'
                f'{waits(n)}; {they(ids, n)} after the screen is left{Q.or_words(h)}']

    def eca_status_lines(self):
        """(with self.cv held; PLUG 'at' status_lines) "background:" (agentinterject) and "yielded:"."""
        return self.interject_lines() + self.yield_lines()

    # ----- "When the hold ends" -----
    def yield_watch(self, h):
        """(self.cv not held) The screen is open: keep the pane's processes, then one thread watches while h is the hold."""
        root = self.root()
        h['panes'] = self.screen_note()
        h['last'] = time.time()

        def run():
            seen, said = [None], set()      # what the note shows now; the kinds of failure already logged
            while True:
                with self.cv:
                    if self.stopping or self.held is not h:      # stopping: the round stays saved, nothing to end
                        return
                try:
                    if self.yield_look(h, root, seen):
                        return
                except Exception as e:      # noqa: BLE001 -- the only thing that ends the hold: it goes on looking
                    if type(e) not in said:
                        said.add(type(e))
                        log(f'eca: warning: looking at the screen for the hold failed ({type(e).__name__}: {e}); it goes on looking')
                time.sleep(WATCH_POLL)
        threading.Thread(target=run, daemon=True).start()

    def yield_look(self, h, root, seen):
        """(self.cv not held) One look of the watcher of h. -> True: the hold was ended."""
        if not self.yield_left():      # all it held was dropped (ctl cancel)
            self.yield_end(h, 'nothing waits')
            return True
        if S.gone(root):
            if any(K.proc_alive(x) for x in h['panes']):      # the screen's CLI may take seconds to end
                return False
            self.yield_end(h, 'the screen is gone')
            return True
        h['panes'] = S.panes(root) or h['panes']      # a screen opened again meanwhile has others
        quiet = h['quiet'] = self.quiet_s()      # read at each look: a change counts at once
        if h['a2a']:
            g = (self.retryq or [{}])[0]
            if g.get('kind') == 'yielded' and self.screen_came(g):
                self.yield_end(h, 'the CLI took its words in')
                return True
            now = time.time()
            working = A2A.working(self.proc, now)
            typed = S.activity(root)      # keys typed, attach, detach; our own send-keys do not move it
            h['last'] = max(h['last'], now if working else 0, typed or 0)
            if not working and (h['go'] or not h['escaped'] and quiet is not None and now - h['last'] >= quiet):
                self.yield_end(h, 'ctl retry' if h['go'] else f'the screen was quiet for {quiet:g} s')
                return True
        with self.cv:
            ids, n = self.yield_ids(), self.yield_count()
        if (ids, n, quiet) != seen[0]:
            S.note(root, self.yield_short(h, ids, n))
            self.update_state()
            seen[0] = ids, n, quiet
        return False

    def yield_end(self, h, why):
        """(self.cv not held) End the hold h (not when another has taken its place): the yielded round runs first. While
        stopping nothing is done: what waits is saved as held (agentround.loop's end looks at self.held)."""
        with self.cv:
            if h is None or self.held is not h or self.stopping:
                return
            self.held = None
            r = self.round
            y = r.get('yield') if r is not None else None
            if y and y.get('ran') is None and not y.get('stays'):      # between two calls: it just goes on
                del r['yield']
            self.cv.notify_all()
        S.note(self.root(), '')
        log(f'eca: the hold for the screen ended: {why}')
        self.update_state()
        with self.cv:      # no round follows: line 1 never changes, so mail_gate would not hear that the agent is free now
            free = not (self.inbox or self.retryq or self.round is not None or self.stopping) and self.state == 'idle'
        if free:
            self.fire('status', {'from': 'idle', 'to': 'idle'})

    def yield_close(self):
        """(self.cv not held) eca close has shut the screen."""
        with self.cv:
            h = self.held
        if h and h.get('by') == 'eca':
            self.yield_end(h, 'closed by eca close')

    def yield_start(self):
        """(self.cv not held) The agent started with yielded rounds kept (restore holds the loop with {"start": True}): the
        hold goes on when a screen was left open, else they run at once. Always resolves it."""
        with self.cv:
            start = self.held
            if not (start and start.get('start')):
                return
            kept = [g for g in self.retryq if g.get('kind') == 'yielded']
        held = False
        try:
            if kept and self.proc and self.ext_here('eca') and self.screen_up():
                held = self.yield_hold(next((g['yielded']['ran'] for g in kept if g.get('yielded')), None),
                                       escaped=any(g.get('escaped') for g in kept), replacing=start)
        finally:
            if not held:
                with self.cv:
                    if self.held is start:      # an open meanwhile has set its own: left alone
                        self.held = None
                        self.cv.notify_all()
                self.update_state()

    def hold_go(self):
        """(PLUG 'at' hold_go: agent ctl retry; self.cv not held) The hold ends once no turn runs in the screen (the watcher
        sees it). -> None, or why it cannot: without eca-a2a nothing can go into a screen that is open."""
        with self.cv:
            h = self.held
        if not h or h.get('by') != 'eca':
            return None
        if not h['a2a'] and self.screen_up():
            return NO_GO
        with self.cv:
            h['go'] = True
        return None

    def llm_blocked(self, r, reason):
        """(PLUG 'at' llm_blocked) a yielded round the screen did not take: held until the screen is left. -> True then."""
        if self.stopping or not self.proc or r.get('kind') != 'yielded' or E.SCREEN_MARK not in (reason or '') \
                or not self.ext_here('eca'):
            return False
        log(f'eca: round {" ".join(r["ids"])} could not go into the screen: held again')
        return self.yield_again(r)

    def yield_escaped(self, r):
        """A person stopped, in the screen, the turn of a yielded round: not dropped, held again with no quiet release."""
        log(f'eca: round {" ".join(r["ids"])}: a person stopped its turn in the screen (Escape): held again')
        self.yield_again(r)

    def yield_again(self, r):
        """Hold the yielded round r again, on the screen still open, with no quiet release (putting it in again every
        quiet time would stop a person's work, or fail the same way). -> True: held."""
        with self.cv:      # stays: not taken off when the hold ends; escaped goes into its group (agentround.finish)
            r['yield'], r['escaped'] = {'at': time.time(), 'ran': None, 'stays': True}, True
        return self.yield_hold((r.get('yielded') or {}).get('ran'), escaped=True)
