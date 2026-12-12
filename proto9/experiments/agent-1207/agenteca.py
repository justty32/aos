# agenteca.py: the eca's screen (eca rules 1-4, 6; round 16: the screen of eca-a2a, and the rounds it stopped run again when it goes, hole 180; user 12-09 paragraph 294: the screen closes when the eca stops, screen_stop_start): "X eca open [-a] | close | watch | peek <command>" for an agent whose llm is eca-llm (its CLI in a tmux session on the same conversation as the llm path, ecalib.py); a mixin of agent.Agent.
import hashlib
import os
import shlex
import signal
import subprocess
import threading
import time

import aoslib as L
import ecaa2a as A2A
import ecalib as E
import kernlib
from agentbase import log, reply

PEEKABLE = ('status', 'usage')
SCREEN_POLL = 1.0      # hole 180: how often a round the screen stopped looks whether the screen is still there
# what the screen's CLI gets from this agent's env, not from the tmux server's (ours; hole 170)
SCREEN_ENV = ('AOS_HOME', 'PATH', 'CLAUDE_CONFIG_DIR', 'CODEX_HOME')
USAGE = 'usage: eca open [-a] | close | watch | peek <command>   (peek: ' + ', '.join(PEEKABLE) + ')'


def tmux(root, *argv):
    """tmux on the screen's own server (ecalib.tmux_argv: tmux -L <screen name>, never the user's default server)."""
    try:
        p = subprocess.run(E.tmux_argv(root) + list(argv), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)
    return p.returncode, p.stdout.decode('utf-8', 'replace')


def alive(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:
        with open(f'/proc/{pid}/stat') as fh:
            return fh.read().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError:
        return False


def end_cli(pids, waits=(5.0, 3.0, 2.0)):
    """The CLI in the pane gets SIGHUP from tmux but may take seconds to end (Claude Code does): wait up to waits[0] s,
    then SIGTERM (waits[1] s), then SIGKILL (waits[2] s), so close returns with the CLI (and the aos-mcp it started) gone
    (ours)."""
    for sig, wait in zip((None, signal.SIGTERM, signal.SIGKILL), waits):
        left = [p for p in pids if alive(p)]
        if not left:
            return
        for p in left:
            if sig is not None:
                try:
                    os.kill(p, sig)
                except OSError:
                    pass
        end = time.time() + wait
        while time.time() < end and any(alive(p) for p in left):
            time.sleep(0.1)


class EcaMixin:
    """eca 0.2.0 rules 1-4 and 6 (the screen; since round 16 also eca-a2a's --settings and hole 180); rule 5 (the llm) is ./eca-llm. An agent is an eca when its llm is
    eca-llm (ours: no separate mark in the source)."""

    def eca_cli(self):
        with self.cv:
            return E.split_llm(list(self.llm))

    def eca_a2a(self):
        """eca-llm's own options ({'a2a', 'wait'}; round 16) or None."""
        with self.cv:
            return self.ext_a2a(E.a2a_of(list(self.llm)))     # eca-a2a off when the source does not list it

    def screen_name(self):
        return E.screen_name(self.root())     # eca-llm finds the same name from AOS_AGENT_SELF (eca 0.4.0 rule 6)

    def screen_up(self):
        return tmux(self.root(), 'has-session', '-t', '=' + self.screen_name())[0] == 0

    def h_eca(self, argv, stdin, out):
        cli = self.eca_cli()
        if cli is None:
            return reply(out, 2, 'this agent is no eca: its llm is not eca-llm (agent llm set <eca-llm> claude|codex|pi '
                                 '[flags])')
        if not self.proc:
            return reply(out, 2, 'eca: a one-shot agent has no screen')
        if not argv:
            raise L.UsageError(USAGE)
        sub, rest = argv[0], argv[1:]
        if sub == 'open':
            if rest in (['-a'], ['--attach']):     # eca rule 1: eca-attach (aos exec X/eca open -a) on a terminal attaches itself; this came from a caller that cannot
                return reply(out, 2, f'open -a attaches only from a terminal: run "aos exec <root>/eca open -a" on one '
                                     f'(the caller attaches, not the agent); nothing opened. Open it '
                                     f'with "eca open", then run "{E.attach_cmd(self.root())}"')
            if rest:
                raise L.UsageError(USAGE)
            return self.eca_open(cli, out)
        if sub == 'close' and not rest:
            return self.eca_close(out)
        if sub == 'watch' and not rest:
            return self.eca_watch(out)
        if sub == 'peek' and len(rest) == 1:
            return self.eca_peek(cli, rest[0], out)
        raise L.UsageError(USAGE)

    def eca_open(self, cli, out):
        """eca rule 1: open the screen (not again when it is open); the last line is its name, the line before it the
        command that attaches to it (the screen has a tmux server of its own, tmux -L <name>: user 12-09 paragraph 287)."""
        name = self.screen_name()
        attach = f'attach: {E.attach_cmd(self.root())}\n'     # ours: how to see it; the last line is the name (rule 1)
        if self.screen_up():
            out.write(attach + name + '\n')
            return 0
        kind, flags = cli
        if not E.found('tmux'):
            return reply(out, 1, 'eca open: tmux is not on PATH')
        if not E.found(kind):
            return reply(out, 1, f'eca open: {kind} is not on PATH')
        with self.cv:
            system = self.system
        sid = E.read_session(self.proc, kind)
        a2a = self.eca_a2a() or {}
        if a2a.get('a2a') and kind in A2A.HAS_INBOX:
            # eca-a2a (round 16): the screen's Claude Code takes messages from outside (crossSessionInbound accept) and
            # its hooks tell us the inbox, the receipts and the answers; only through --settings <a file of this agent>,
            # nothing of the user's own settings is written
            A2A.reset(self.proc)
            flags = flags + ['--settings', A2A.write_settings(self.proc)]
        elif kind == 'claude' and not any(f == '--settings' or f.startswith('--settings=') for f in flags):
            # no eca-a2a: still the one hook that keeps the session id (a /clear in the screen starts another one);
            # not when the CLI's flags have their own --settings (hole 197: theirs is neither merged nor overridden)
            flags = flags + ['--settings', A2A.write_session_settings(self.proc)]
        argv, keep = E.screen_argv(kind, flags, self.proc, sid, system)
        if keep:
            E.write_session(self.proc, kind, keep)     # eca rule 6: the llm path goes on with this conversation
        # the pane's env is the tmux server's, not ours (a server someone else started keeps its own): the names that
        # pick the CLI's account and the aos tree go over as ours, set or unset (step 6, hole 170); AOS_KERNEL as the
        # tools get it (llm-self 0.3.0 rule 1), not ours
        env = {v: os.environ.get(v) for v in SCREEN_ENV}
        env[kernlib.KERNEL_ENV] = self.kernel_env().get(kernlib.KERNEL_ENV)
        envs = [a for v, val in env.items() if val is not None for a in ('-e', f'{v}={val}')]
        unset = [a for v, val in env.items() if val is None for a in ('-u', v)]
        cmd = ' '.join(shlex.quote(a) for a in (['env'] + unset if unset else []) + argv)
        rc, msg = tmux(self.root(), 'new-session', '-d', '-s', name, '-x', '200', '-y', '50', '-c', self.cwd or self.proc,
                       '-e', f'{E.SELF_ENV}={self.proc}', *envs, cmd)
        if rc != 0:
            return reply(out, 1, f'eca open: tmux new-session exited {rc}: {msg.strip()[:300]}')
        # the server is this screen's own: its prefix is Ctrl-], not the Ctrl-b of the user's own tmux, so a nested attach
        # does not clash (user 12-09 paragraphs 288, 292); the status line says how to detach, also when attached by hand
        rc2, msg2 = tmux(self.root(), *E.SCREEN_KEYS)
        if rc2 != 0:
            log(f'eca: warning: could not set the screen\'s keys (tmux exited {rc2}: {msg2.strip()[:200]})')
        log(f'eca: screen open: {name} ({kind}; attach: {E.attach_cmd(self.root())})')
        out.write(attach + f'{name}\n')
        return 0

    def eca_close(self, out):
        """eca rule 2: close the screen, the conversation kept; refused while it answers."""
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
        server is the screen's own), then the CLI in it waited for (end_cli). (0, '') or (rc, what went wrong)."""
        rc, pids = tmux(self.root(), 'list-panes', '-a', '-F', '#{pane_pid}')
        pids = [int(x) for x in pids.split() if x.isdigit()] if rc == 0 else []
        rc, msg = tmux(self.root(), 'kill-server')
        if rc != 0:
            return rc, f'tmux kill-server exited {rc}: {msg.strip()[:300]}'
        end_cli(pids, waits)
        return 0, ''

    # ----- user 12-09 paragraph 294: the screen is part of the eca, it closes when the eca stops -----
    def screen_stop_start(self):
        """stop() (ctl stop; SIGTERM: kernel kill, the kernel stopping): close the open screen in a thread, busy or not (the
        stop cuts a round in hand as always, agent rule 26); inside the kernel's 5 s before SIGKILL (1.5 + 1.5 + 0.5 s)."""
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
        """Started again: no screen is opened (eca open does). A round its screen stopped runs again now (eca rule 2, hole
        180), or is watched as before when a screen was left open (the agent cut off with kill -9 could not close it)."""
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

    # ----- hole 180 (user 12-09 paragraph 259, choice a): the rounds the open screen stopped run again when it goes -----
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

    def screen_watch(self, reason):
        """A round just stopped. When the screen stopped it, watch (a thread of this agent, polling tmux every
        SCREEN_POLL s, only while such a round waits) for the screen to go some other way than eca close (tmux killed,
        the CLI quit), then run it again (hole 180)."""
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

    def eca_watch(self, out):
        """eca rule 3: follow what it does, until this round is answered (ours: the history lines added, one a line
        "<role>: <first line>"; no round running: one line saying so). Leaving does not touch it."""
        with self.cv:
            n0, busy = len(self.history), self.state == 'busy'
        if not busy:
            out.write(f'no round running (agent status: {self.state})\n')
            return 0
        n = n0
        while True:
            with self.cv:
                new, n, busy = self.history[n:], len(self.history), self.state == 'busy'
            for h in new:
                out.write(f'{h.get("role", "?")}: {L.one_line(str(h.get("text", "")), 300)}\n')
            out.flush()
            if not busy:
                return 0
            time.sleep(0.2)

    def eca_peek(self, cli, what, out):
        """eca rule 4: answered at once, not queued, not in the conversation; only status and usage."""
        w = what.lstrip('/')
        if w not in PEEKABLE:
            return reply(out, 2, f'cannot peek /{w}: it needs the live conversation or changes it; use "X agent say /{w}" '
                                 f'instead (it waits its turn). Can peek: {", ".join(PEEKABLE)}')
        kind, flags = cli
        if w == 'status':
            with self.cv:
                st = self.state
            sid = E.read_session(self.proc, kind)
            scr = (f'open ({E.attach_cmd(self.root())})' if self.screen_up() else 'closed')
            a2a = self.eca_a2a() or {}
            more = ''
            if kind in A2A.HAS_INBOX:      # round 17: on by default; a fifth line either way (codex, pi: none, as before)
                more = (f'a2a: on, wait {a2a["wait"]:g} s\n' if a2a.get('a2a') else f'a2a: off ({a2a.get("off")})\n')
            out.write(f'{st}\ncli: {" ".join([kind] + flags)}\nsession: {sid or "none yet"}\nscreen: {scr}\n{more}')
            return 0
        return self.h_agent(['tokens'], b'', out)       # usage: what agent tokens says (agent rule 40)
