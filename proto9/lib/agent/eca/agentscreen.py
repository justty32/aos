# agentscreen.py: the life of an eca's screen after it is open: close it, close it when the agent stops, rerun what it stopped.
# A mixin of agent.Agent beside agenteca.py. The screen has a tmux server of its own (ecascreen.py), so ending it
# touches nothing of the user's. "close" and "When the screen is gone" are in aos-spec/agent/eca/main-screen, "When eca
# is stopped" in aos-spec/agent/eca/as-eca; a round the screen stopped runs again once the screen is gone. After a
# round's model call, its turn in the screen gets one Escape (cancelled, timed out) or the round is dropped (a person's
# Escape): aos-spec/agent/eca/eca-a2a/interrupt.
import os
import threading
import time

import aos_kill as K
import ecalib as E
import ecascreen as S
from agentbase import log, reply

SCREEN_POLL = 1.0      # seconds: how often a round the screen stopped looks whether the screen is still there


class ScreenMixin:
    """Closing the screen and what waits on it going (eca close, the agent stopping and starting again)."""

    def eca_close(self, out):
        """"close" in aos-spec/agent/eca/main-screen: close the screen, the conversation kept; refused while it answers. No
        screen: a CLI that stays is ended (agentkept)."""
        if not self.screen_up():
            return self.kept_close(out)
        with self.cv:
            busy = self.state == 'busy'
        if busy:
            return reply(out, 1, 'eca close: it is answering (agent status: busy); close it after this round')
        rc, msg = self.screen_shut()
        if rc != 0:
            return reply(out, 1, f'eca close: {msg}')
        log(f'eca: screen closed: {self.screen_name()}')
        self.yield_close()      # a hold ends with it (agentyield)
        self.retry_screen_blocked('closed by eca close')
        return 0

    def screen_shut(self, waits=(5.0, 3.0, 2.0)):
        """Close the screen, the conversation kept (eca close, and the eca stopping): its tmux server ended whole (the
        server is the screen's own), then the CLI in it waited for (end_cli), then the socket file tmux left taken away
        (drop_socket). What the CLI had started and left running (a shell command in a session of its own) goes with
        it: what was below it while it ran down, stopped and looked at again (stop_kill: what those started meanwhile
        too). The server already gone (the CLI quit by itself just now): the same, without the error. (0, '') or (rc,
        what went wrong: the server is still there, or tmux could not be run to tell)."""
        return S.close(self.root(), waits)

    # ----- "When eca is stopped" in aos-spec/agent/eca/as-eca: the screen is part of the eca, it closes with it -----
    def screen_stop_start(self):
        """stop() (ctl stop; SIGTERM: kernel kill, the kernel stopping): close the open screen in a thread, busy or not (the
        stop cuts a round in hand as always); inside the kernel's 5 s before SIGKILL (1.5 + 1.5 + 0.5 s)."""
        if not self.proc or self.oneshot:
            return

        def shut():
            end = time.monotonic() + 1.5
            with self.cv:      # an open under way (agentyield, agenteca) looks at stopping itself; its screen, if it got that far, is closed here
                while getattr(self, 'screen_opening', False) and time.monotonic() < end:
                    self.cv.wait(0.1)
            if not getattr(self, 'llm_call', None):      # a call in flight is cancelled by the stop; llm_after sees to its CLI
                self.kept_end('the agent is stopping', 1.5)
            if not self.screen_up():
                return
            rc, msg = self.screen_shut((1.5, 1.5, 0.5))
            log(f'eca: screen closed with the agent stopping: {self.screen_name()}' if rc == 0 else
                f'eca: warning: could not close the screen as it stopped: {msg}')
        self.screen_stopper = threading.Thread(target=shut, daemon=True)
        self.screen_stopper.start()

    def screen_stop_wait(self, timeout):     # run() before it ends
        t = getattr(self, 'screen_stopper', None)
        if t is not None:
            t.join(timeout)

    def screen_after_start(self):
        """Started again: no screen is opened (eca open does). A round its screen stopped runs again now ("When eca is
        stopped" in aos-spec/agent/eca/as-eca), or is watched as before when a screen was left open (the agent cut off with kill -9 could not close it).
        Rounds that gave way (agentyield) hold the loop until here."""
        if self.proc:
            self.kept_start()      # first: a CLI left by an earlier run is ended before a kept round may start
        if self.proc and self.ext_here('eca') and self.screen_up():      # left open by an agent that was killed
            self.screen_note()
        self.yield_start()
        if not self.proc:
            return
        with self.cv:
            ids = self.screen_blocked()
            reason = self.stalled.get('reason') if ids else ''
        if not ids:
            return
        if self.screen_up():
            self.screen_watch(reason)
        else:
            self.retry_screen_blocked('not open when it started again')

    # ----- "When the screen is gone" in aos-spec/agent/eca/main-screen: the rounds the screen stopped run again -----
    def screen_note(self):
        """(self.cv not held) The screen is open: keep which processes run in it (pid, start time), for screen_old_end."""
        self.screen_panes = S.panes(self.root()) or getattr(self, 'screen_panes', [])
        return self.screen_panes

    def screen_old_end(self):
        """(self.cv not held) Before a model call: a screen that went by itself (its tmux killed) may have left its CLI
        ending: waited for ("Two CLIs never work on one conversation" in aos-spec/agent/eca/background)."""
        self.yield_end_panes(getattr(self, 'screen_panes', []))

    def screen_blocked(self):
        """(with self.cv held) the ids of the stopped round when the screen stopped it (its reason has
        ecalib.SCREEN_MARK: eca-llm blocked it while the screen was open, eca-a2a could not put it in, or the screen went
        before the CLI answered it); else []."""
        st = self.stalled
        return list(st['ids']) if st and E.SCREEN_MARK in (st.get('reason') or '') else []

    def retry_screen_blocked(self, why):
        """The screen is gone: what it stopped runs again (as agent ctl retry); a round stopped for another reason waits."""
        with self.cv:
            ids = self.screen_blocked()
        if not ids:
            return
        rc, _ = self.ctl('retry', mid=ids[0])
        if rc == 0:
            log(f'eca: screen {why}: the round it stopped runs again ({len(ids)} sentences)')

    def screen_after(self, r, since, timed_out):
        """After a round's model call (agentround; "A cancelled round stops its turn" and "A person stops the turn" in
        aos-spec/agent/eca/eca-a2a/interrupt). True when a person stopped, in the screen, the turn that took this
        round's words in (eca-llm's mark X/eca/a2a/stopped names its ids; since: when the call started): the caller
        drops the round as ctl cancel does (a yielded round is held again instead: False), and no Escape goes out. Else, when the call was cancelled or timed out, one
        Escape to the turn still running on its words, and a line in the agent's log (ecaa2aesc.interrupt); not when
        stopping (the screen closes with the agent): only the waiting mark eca-llm left is taken away. Any agent calls
        it; only a declared eca with a root does anything."""
        if not self.proc or not self.ext_here('eca'):
            return False
        import ecaa2aesc
        if ecaa2aesc.stopped(self.proc, r['ids'], since) and not self.stopping:      # stopping: kept, as at a ctl cancel
            if r.get('kind') == 'yielded' and not r['cancel'].is_set():      # "The yielded round goes first" in aos-spec/agent/eca/yield
                self.yield_escaped(r)
                return False
            log(f'eca: round {" ".join(r["ids"])} dropped, as by agent ctl cancel: a person stopped its turn in the screen '
                '(Escape)')
            return True
        why = 'cancelled' if r['cancel'].is_set() else 'timed out' if timed_out else None
        if why:      # a CLI the call ran in goes with it, also one its killtree does not reach
            self.kept_end(f'round {" ".join(r["ids"])} {why}')
        if why or self.stopping:
            said = ecaa2aesc.interrupt(self.proc, send=bool(why) and not self.stopping, cancelled=why == 'cancelled')
            if said:
                log(f'eca: round {" ".join(r["ids"])} {why} while {said}')
        return False

    def screen_dropped(self, ids):
        """(PLUG 'at' dropped: agent ctl cancel took these messages out of a stopped round; self.cv not held) The screen's CLI
        may have them still: "A cancelled round stops its turn" in aos-spec/agent/eca/eca-a2a/interrupt."""
        if not self.proc or not self.ext_here('eca'):
            return
        import ecaa2aesc
        said = ecaa2aesc.dropped(self.proc, set(ids))
        if said:
            log(f'eca: {" ".join(ids)} cancelled while {said}')

    def screen_answered(self, _reply):
        """(PLUG 'at' reply) This round's messages are answered: X/eca/a2a/put lets go of them before the next model call
        (screen_let_go), when the answer is saved: an agent killed before that finds the answer again, not the work."""
        with self.cv:
            r = self.round
            self.put_done = list(r['ids']) if r is not None else []

    def screen_let_go(self):
        """(self.cv not held) before a model call: screen_answered's messages."""
        ids, self.put_done = getattr(self, 'put_done', None), []
        if ids and self.proc:
            import ecaa2aesc
            ecaa2aesc.forget(self.proc, set(ids))

    def screen_started(self):
        """(self.cv not held) Does a round wait only because the CLI had told no inbox yet (it stood on a question of its
        start: "The CLI has not started yet" in aos-spec/agent/eca/eca-a2a/interrupt), and it has told one now? True once a round and screen."""
        with self.cv:
            ids = self.screen_blocked()
            if not ids or E.INBOX_MARK not in self.stalled['reason']:
                return False
        import ecaa2a as A
        import ecaa2arun as R
        if {e.get('id') for e in A.put_list(self.proc)} & set(ids) or not R.inbox_of(A.rows(os.path.join(A.a2a_dir(self.proc), A.EVENTS))):
            return False
        this = (tuple(ids), S.created(self.root()))
        if getattr(self, 'screen_ran', None) == this:
            return False
        self.screen_ran = this
        return True

    def screen_watch(self, reason):
        """A round just stopped. When the screen stopped it, watch (a thread of this agent, polling tmux every
        SCREEN_POLL s, only while such a round waits) for the screen to go some other way than eca close (tmux killed,
        the CLI quit), then run it again."""
        if E.SCREEN_MARK not in (reason or '') or not self.proc:
            return
        with self.cv:
            if getattr(self, 'screen_watching', False):
                return
            self.screen_watching = True

        def watch():
            try:
                while True:
                    with self.cv:
                        if self.stopping or not self.screen_blocked():
                            return
                    if not self.screen_up():
                        self.retry_screen_blocked('gone (not by eca close)')
                        return
                    if self.screen_started():
                        self.retry_screen_blocked('ready (its CLI has started)')
                    time.sleep(SCREEN_POLL)
            finally:
                with self.cv:
                    self.screen_watching = False
        threading.Thread(target=watch, daemon=True).start()

    def screen_open_at(self, root):
        """(PLUG 'at' screen_open) the eca screen of the agent at root is still there (ecalib.screen_open: its own tmux server); True when
        that cannot be asked (the busy mark then counts until mailgatefree.BUSY_MAX_S)."""
        try:
            import ecalib
            return ecalib.screen_open(root)
        except Exception:      # noqa: BLE001 -- a check that cannot run must not stop the llm part
            return True
