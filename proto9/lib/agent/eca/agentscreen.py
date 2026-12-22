# agentscreen.py: the life of an eca's screen after it is open: close it, close it when the agent stops, rerun what it stopped.
# A mixin of agent.Agent beside agenteca.py. The screen has a tmux server of its own (ecalib.tmux_argv), so ending it
# touches nothing of the user's. "close" and "When the screen is gone" are in aos-spec/agent/eca/main-screen, "When eca
# is stopped" in aos-spec/agent/eca/as-eca; a round the screen stopped runs again once the screen is gone. After a
# round's model call, its turn in the screen gets one Escape (cancelled, timed out) or the round is dropped (a person's
# Escape): aos-spec/agent/eca/eca-a2a/interrupt.
import os
import signal
import stat
import subprocess
import threading
import time

import aos_lib as L
import ecalib as E
from agentbase import log, reply

SCREEN_POLL = 1.0      # seconds: how often a round the screen stopped looks whether the screen is still there


def tmux(root, *argv):
    """tmux on the screen's own server (ecalib.tmux_argv: tmux -L <screen name>, never the user's default server); the
    server it starts keeps no Claude Code session's names in its env (E.FOREIGN_ENV)."""
    try:
        p = subprocess.run(E.tmux_argv(root) + list(argv), env=E.cli_env(), stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)
    return p.returncode, p.stdout.decode('utf-8', 'replace')


def drop_socket(root):
    """After the screen's tmux server was ended: its socket file ($TMUX_TMPDIR or /tmp, tmux-<uid>/<screen name>) when
    tmux left it there -- only a socket, ours, with no server answering on it. Nothing else is touched; an error is
    left as it is (the next eca open makes a new server all the same)."""
    p = os.path.join(os.environ.get('TMUX_TMPDIR') or '/tmp', f'tmux-{os.getuid()}', E.screen_name(root))
    try:
        st = os.lstat(p)
        if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid():
            return
        if tmux(root, 'list-sessions')[0] == 0:      # a server answers there again: not ours to take away
            return
        os.remove(p)
    except OSError:
        pass


def end_cli(panes, below, waits=(5.0, 3.0, 2.0)):
    """panes: [(pid, start time)] of the CLIs in the panes, taken when the server was listed, so a pid that ended and
    was given out again is never signalled. The CLI gets SIGHUP from tmux but may take seconds to end (Claude Code
    does): wait up to waits[0] s, then SIGTERM (waits[1] s), then SIGKILL with what is below it then (waits[2] s), so
    close returns with the CLI (and the aos-mcp it started) gone (ours). below ({pid: start time}) gets what was below
    the CLIs all along (looked at every 0.1 s while waiting): once a CLI ends, what it left running (a shell command in
    a session of its own) goes to init and can no longer be found below it."""
    def look():
        below.update(L.procs_below(*[x[0] for x in panes if L.proc_alive(x)]))
    for sig, wait in zip((None, signal.SIGTERM, signal.SIGKILL), waits):
        left = [x for x in panes if L.proc_alive(x)]
        if not left:
            return
        look()
        if sig == signal.SIGKILL:
            L.stop_kill(left)
        elif sig is not None:
            L.kill_procs(left, sig)
        end = time.time() + wait
        while time.time() < end and any(L.proc_alive(x) for x in left):
            time.sleep(0.1)
            look()


class ScreenMixin:
    """Closing the screen and what waits on it going (eca close, the agent stopping and starting again)."""

    def eca_close(self, out):
        """"close" in aos-spec/agent/eca/main-screen: close the screen, the conversation kept; refused while it answers."""
        if not self.screen_up():
            out.write('no screen open\n')
            return 0
        with self.cv:
            busy = self.state == 'busy'
        if busy:
            return reply(out, 1, 'eca close: it is answering (agent status: busy); close it after this round')
        rc, msg = self.screen_shut()
        if rc != 0:
            return reply(out, 1, f'eca close: {msg}')
        log(f'eca: screen closed: {self.screen_name()}')
        self.retry_screen_blocked('closed by eca close')
        return 0

    def screen_shut(self, waits=(5.0, 3.0, 2.0)):
        """Close the screen, the conversation kept (eca close, and the eca stopping): its tmux server ended whole (the
        server is the screen's own), then the CLI in it waited for (end_cli), then the socket file tmux left taken away
        (drop_socket). What the CLI had started and left running (a shell command in a session of its own) goes with
        it: what was below it while it ran down, stopped and looked at again (stop_kill: what those started meanwhile
        too). The server already gone (the CLI quit by itself just now): the same, without the error. (0, '') or (rc,
        what went wrong: the server is still there, or tmux could not be run to tell)."""
        rc, out = tmux(self.root(), 'list-panes', '-a', '-F', '#{pane_pid}')
        panes = [x for x in (L.proc_id(int(w)) for w in out.split() if w.isdigit()) if x] if rc == 0 else []
        below = dict(L.procs_below(*[x[0] for x in panes]))     # looked up while the CLI is still their parent
        rc, msg = tmux(self.root(), 'kill-server')
        # gone only when tmux itself says no server (list-sessions fails); 127 = tmux not run or no answer: not known
        if rc != 0 and tmux(self.root(), 'list-sessions')[0] in (0, 127):
            return rc, f'tmux kill-server exited {rc}: {msg.strip()[:300]}'
        end_cli(panes, below, waits)
        L.stop_kill(below.items())
        drop_socket(self.root())
        return 0, ''

    # ----- "When eca is stopped" in aos-spec/agent/eca/as-eca: the screen is part of the eca, it closes with it -----
    def screen_stop_start(self):
        """stop() (ctl stop; SIGTERM: kernel kill, the kernel stopping): close the open screen in a thread, busy or not (the
        stop cuts a round in hand as always); inside the kernel's 5 s before SIGKILL (1.5 + 1.5 + 0.5 s)."""
        if not self.proc or self.oneshot:
            return

        def shut():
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
        stopped" in aos-spec/agent/eca/as-eca), or is watched as before when a screen was left open (the agent cut off with kill -9 could not close it)."""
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
        drops the round as ctl cancel does, and no Escape goes out. Else, when the call was cancelled or timed out, one
        Escape to the turn still running on its words, and a line in the agent's log (ecaa2aesc.interrupt); not when
        stopping (the screen closes with the agent): only the waiting mark eca-llm left is taken away. Any agent calls
        it; only a declared eca with a root does anything."""
        if not self.proc or not self.ext_here('eca'):
            return False
        import ecaa2aesc
        if ecaa2aesc.stopped(self.proc, r['ids'], since) and not self.stopping:      # stopping: kept, as at a ctl cancel
            log(f'eca: round {" ".join(r["ids"])} dropped, as by agent ctl cancel: a person stopped its turn in the screen '
                '(Escape)')
            return True
        why = 'cancelled' if r['cancel'].is_set() else 'timed out' if timed_out else None
        if why or self.stopping:
            said = ecaa2aesc.interrupt(self.proc, send=bool(why) and not self.stopping)
            if said:
                log(f'eca: round {" ".join(r["ids"])} {why} while {said}')
        return False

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
