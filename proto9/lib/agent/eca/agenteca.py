# agenteca.py: "X eca open [-a] [--wait [S]] | close | watch | peek <command>" on an agent that declared eca; a mixin of agent.Agent.
# An eca is one by its own declaration: X's ext list names eca ("Which agent is an eca" in aos-spec/agent/eca/as-eca); the
# llm is not looked at for that, only where a call needs the CLI (open, peek): with another llm those fail, they do not
# crash; the llm as run now ($AOS_... words replaced: agentclaude.llm_seen). The screen is the CLI in a tmux session
# on the same conversation as the llm path (ecalib.py); with eca-a2a,
# eca-llm puts the round's words into it. No screen opens while a model call runs without it (eca open --wait). Closing
# the screen, closing it when the agent stops, and rerunning the rounds it stopped are in agentscreen.py.
import os
import shlex
import time

import aoslib as L
import ecaa2a as A2A
import ecaargv as EA
import ecaclaude as C
import ecaclaudellm as CL
import ecalib as E
import ecaguardstart as G
import kernlib
from agentbase import log, reply
from agentscreen import ScreenMixin, tmux

PEEKABLE = ('status', 'usage')
# what the screen's CLI gets from this agent's env, not from the tmux server's (ours)
SCREEN_ENV = ('AOS_HOME', 'PATH', 'CLAUDE_CONFIG_DIR', 'CODEX_HOME')
USAGE = 'usage: eca open [-a] [--wait [S]] | close | watch | peek <command>   (peek: ' + ', '.join(PEEKABLE) + ')'
OPEN_WAIT = 600        # "No open while running outside the screen" in aos-spec/agent/eca: eca open --wait with no number waits at most 600 s for the model call to end


def no_cli(sub):
    return (f'eca {sub}: this agent declares eca, but its llm is not eca-llm, so there is no CLI to '
            f'{"open" if sub == "open" else "ask"} (agent llm set <eca-llm> claude|codex|pi [flags]); nothing done')


def open_args(rest):
    """eca open's words -> (-a given, seconds to --wait or None); ValueError when they are not [-a] [--wait [S]]."""
    att, wait, i = False, None, 0
    while i < len(rest):
        w = rest[i]
        if w in ('-a', '--attach') and not att:
            att = True
        elif w == '--wait' and wait is None:
            wait = float(OPEN_WAIT)
            if i + 1 < len(rest) and rest[i + 1] not in ('-a', '--attach'):
                wait = float(rest[i + 1])
                i += 1
                if not 0 < wait < float('inf'):
                    raise ValueError(rest[i])
        else:
            raise ValueError(w)
        i += 1
    return att, wait


class EcaMixin:
    """The screen calls of an eca (main-screen and as-eca in aos-spec/agent/eca); the llm itself is ./eca-llm."""

    def eca_cli(self):
        """(the CLI, its flags) when the llm (as run now: agentclaude.llm_seen) is eca-llm, else None. Not whether it is
        an eca (ext_here('eca') says that)."""
        return E.split_llm(self.llm_seen())

    def eca_a2a(self, llm):
        """eca-llm's own options ({'a2a', 'wait'}) on that llm line (llm_seen), {} when none."""
        # eca-a2a off when the source does not list it; a hand-written --a2a-unlisted counts for nothing, as for eca-llm
        return self.ext_a2a(E.a2a_of(E.agent_free(llm))) or {}

    def screen_name(self):
        return E.screen_name(self.root())     # eca-llm finds the same name from AOS_AGENT_SELF ("Blocked while the screen is open" in aos-spec/agent/eca)

    def screen_up(self):
        return tmux(self.root(), 'has-session', '-t', '=' + self.screen_name())[0] == 0

    def h_eca(self, argv, stdin, out):
        if not self.ext_here('eca'):      # not declared: non-zero even when its llm is eca-llm
            return reply(out, 2, 'eca: this agent has not declared eca ("X ext ls" has no eca; "X ext add eca" declares it); '
                                 'nothing done')
        cli = self.eca_cli()
        if not self.proc:
            return reply(out, 2, 'eca: a one-shot agent has no screen')
        if not argv:
            raise L.UsageError(USAGE)
        sub, rest = argv[0], argv[1:]
        if sub == 'open' and ('-a' in rest or '--attach' in rest):      # "open -a" in aos-spec/agent/eca: exit 2 before all else
            return reply(out, 2, f'open -a attaches only from a terminal: run "aos exec {self.root()} eca open -a" on one '
                                 f'(the caller attaches, not the agent); nothing opened. Open it '
                                 f'with "eca open", then run "{E.attach_cmd(self.root())}"')
        if sub in ('open', 'peek') and cli is None:     # declared, but its llm is not a CLI adapter: a plain failure
            return reply(out, 1, no_cli(sub))
        if sub == 'open':
            try:
                att, wait = open_args(rest)      # -a was refused above
            except ValueError:
                raise L.UsageError(USAGE)
            return self.eca_open(out, wait)
        if sub == 'close' and not rest:
            return self.eca_close(out)
        if sub == 'watch' and not rest:
            return self.eca_watch(out)
        if sub == 'peek' and len(rest) == 1:
            return self.eca_peek(cli, rest[0], out)
        raise L.UsageError(USAGE)

    def eca_open(self, out, wait=None):
        """"open" in aos-spec/agent/eca: open the screen (not again when it is open); the last line is its name, the line before it the
        command that attaches to it (the screen has a tmux server of its own, tmux -L <name>).
        Not while a model call runs without the screen ("No open while running outside the screen"): refused, or with --wait (wait =
        seconds) waited for; while it opens, no model call starts (llm_begin), so none can start without it either."""
        name = self.screen_name()
        attach = f'attach: {E.attach_cmd(self.root())}\n'     # ours: how to see it; the last line is the name ("open")
        if self.screen_up():
            out.write(attach + name + '\n')
            return 0
        refused = self.open_line()[1]      # what cannot open is refused at once, not after a wait
        if refused:
            return reply(out, *refused)
        refused = self.screen_claim(wait)
        if refused:
            return reply(out, 1, refused)
        try:
            if self.screen_up():      # another eca open got there while this one waited
                out.write(attach + name + '\n')
                return 0
            line, refused = self.open_line()      # read again: agent llm set may have changed it while this waited
            if refused:
                return reply(out, *refused)
            return self.screen_make(*line, name, attach, out)
        finally:
            with self.cv:
                self.screen_opening = False
                self.cv.notify_all()

    # ----- "No open while running outside the screen" in aos-spec/agent/eca: a screen and a model call without it never run together -----
    # What counts: a model call in flight (llm_begin .. llm_end) while the screen is not open. It is a round's call
    # (agentround) or compact's summary (agentcompact: eca-llm runs the same CLI conversation for it). Not counted:
    # messages waiting in the inbox with no round running, and a round between two calls (its before_llm hooks, paused,
    # its tools: an eca's CLI calls its tools itself, inside the call, so for an eca a tool running is a call in flight):
    # eca-llm looks at the screen when it starts, so a call started after the screen opened goes into the screen
    # (eca-a2a) or is blocked ("Blocked while the screen is open"), never a second CLI. A call that started while the screen was open (into the
    # screen) and is still waiting when the screen went ("close") counts too: refused the same (ours, rare).
    def llm_begin(self, what):
        """Before the llm is run (what: 'round' | 'compact'): wait while eca open is opening the screen (seconds at most),
        then mark the call in flight. Every agent does this; only an eca's open looks at it."""
        with self.cv:
            while getattr(self, 'screen_opening', False) and not self.stopping:
                self.cv.wait(0.5)
            self.llm_call = {'what': what, 'since': time.time()}

    def llm_end(self):
        with self.cv:
            self.llm_call = None
            self.cv.notify_all()

    def screen_claim(self, wait):
        """(not with self.cv held) None = the screen may open now (no model call is in flight; none starts until it is
        open: screen_opening), else why not (English). wait: None = refuse at once; S = wait at most S s (cv.wait gives
        the lock up while it waits)."""
        end = None if wait is None else time.time() + wait
        with self.cv:
            while True:
                c = getattr(self, 'llm_call', None)
                if c is None and not getattr(self, 'screen_opening', False):
                    self.screen_opening = True
                    return None
                if self.stopping:
                    return 'eca open: the agent is stopping; nothing opened'
                if c is not None:
                    what = 'round' if c['what'] == 'round' else 'compact (its summary)'
                    since = time.strftime('%H:%M:%S', time.localtime(c['since']))
                    if end is None:
                        return (f'eca open: a {what} is running without the screen (since {since}); open it when the '
                                f'{what.split()[0]} is done, or: eca open --wait [S] (waits for it, at most S s, '
                                f'{OPEN_WAIT} by default). Nothing opened: the screen and that model call would work on '
                                f'the same conversation at once')
                    if time.time() >= end:
                        return (f'eca open --wait: waited {wait:g} s and the {what} is still running without the screen '
                                f'(since {since}; its model call may take up to {self.llm_limit():g} s); nothing opened. '
                                f'Wait longer: eca open --wait <seconds>')
                self.cv.wait(0.5 if end is None else max(0.01, min(0.5, end - time.time())))

    def open_line(self):
        """What eca open decides from: ONE reading of the llm line (under the agent's lock: agent llm set waits) ->
        ((kind, flags, eca-llm's own options, carries claude), None), or (None, (rc, why)) when no screen can open on it."""
        with self.cv:
            llm = self.llm_seen()
            cli = E.split_llm(llm)
            if cli is None:
                return None, (1, no_cli('open'))
            a2a, cl = self.eca_a2a(llm), cli[0] == 'claude' and self.claude_on()      # aos-spec/agent/eca/claude: session.md, memory.md details
        kind = cli[0]
        if kind in E.NO_SCREEN:      # "open" in aos-spec/agent/eca: a CLI with no screen (agy, eca impl) is refused, before PATH is looked at
            return None, (1, f"eca open: this agent's llm ({kind}) has no screen (its interactive mode cannot take the "
                             f'aos tools); talk to it by mail or "aos req {self.root()} agent say"; nothing opened')
        if not E.found('tmux'):
            return None, (1, 'eca open: tmux is not on PATH')
        if not E.found(kind):
            return None, (1, f'eca open: {kind} is not on PATH')
        return (kind, cli[1], a2a, cl), None

    def screen_make(self, kind, flags, a2a, cl, name, attach, out):
        """"open" in aos-spec/agent/eca: start the CLI in a new screen (the conversation kept in X/eca/session.json).
        Every refusal comes before anything is changed (the conversation, its marks, the settings files)."""
        with self.cv:
            system = self.system
        try:
            if kind == 'claude' and G.own_settings(flags):      # theirs only: the guard cannot go in ("When the guard cannot be attached")
                why = G.unattached(self.proc, 'eca open')
                if why:
                    return reply(out, 1, f'eca open: {why}; nothing opened')
            elif cl:      # hooks.json unreadable: Blocked now, before anything is written
                C.source_hooks(C.source_of(self.proc))
            sid = E.read_session(self.proc, kind)
            if cl:
                sid, more = CL.screen_session(self.proc, sid, system)
                flags = flags + more
            return self.screen_start(kind, flags, sid, system, a2a, name, attach, out, cl)
        except C.Blocked as e:      # hooks.json unreadable: the CLI is not started (aos-spec/agent/eca/claude/hook)
            return reply(out, 1, f'eca open: {e}; nothing opened')

    def screen_start(self, kind, flags, sid, system, a2a, name, attach, out, cl=False):
        if a2a.get('a2a') and kind in A2A.HAS_INBOX:
            # eca-a2a (aos-spec/agent/eca/eca-a2a): the screen's Claude Code takes messages from outside (crossSessionInbound accept) and
            # its hooks tell us the inbox, the receipts and the answers; only through --settings <a file of this agent>,
            # nothing of the user's own settings is written
            A2A.reset(self.proc)
            flags = flags + ['--settings', A2A.write_settings(self.proc, cl)]      # cl: with claude's (ecaclaude.screen_merge)
        elif kind == 'claude' and not G.own_settings(flags):
            # no eca-a2a: still the one hook that keeps the session id (a /clear in the screen starts another one);
            # not when the CLI's flags have their own --settings (theirs is neither merged nor overridden; the guard: screen_make)
            flags = flags + ['--settings', A2A.write_session_settings(self.proc, cl)]
        argv, keep = EA.screen_argv(kind, flags, self.proc, sid, system)
        if keep:
            E.write_session(self.proc, kind, keep)     # "Same conversation" in aos-spec/agent/eca: the llm path goes on with this conversation
            if cl:      # a new conversation: what it is given is what it records ("system is appended" in claude/impl.md)
                CL.snapshot(self.proc, keep, system, True)
        # the pane's env is the tmux server's, not ours (a server someone else started keeps its own): the names that
        # pick the CLI's account and the aos tree go over as ours, set or unset; AOS_KERNEL as the
        # tools get it ("env when calling the llm" in aos-spec/agent/llm-self), not ours
        env = {v: os.environ.get(v) for v in SCREEN_ENV}
        env[kernlib.KERNEL_ENV] = self.kernel_env().get(kernlib.KERNEL_ENV)
        envs = [a for v, val in env.items() if val is not None for a in ('-e', f'{v}={val}')]
        # and never a Claude Code session's own names (E.FOREIGN_ENV): taken away on the CLI's own command line, the
        # layer that holds whoever started the tmux server
        unset = [a for v, val in env.items() if val is None for a in ('-u', v)] + \
                [a for v in E.FOREIGN_ENV for a in ('-u', v)]
        cmd = ' '.join(shlex.quote(a) for a in ['env'] + unset + argv)
        rc, msg = tmux(self.root(), 'new-session', '-d', '-s', name, '-x', '200', '-y', '50', '-c', self.cwd or self.proc,
                       '-e', f'{E.SELF_ENV}={self.proc}', *envs, cmd)
        if rc != 0:
            return reply(out, 1, f'eca open: tmux new-session exited {rc}: {msg.strip()[:300]}')
        # the server is this screen's own: its prefix is Ctrl-], not the Ctrl-b of the user's own tmux, so a nested attach
        # does not clash; the status line says how to detach, also when attached by hand
        rc2, msg2 = tmux(self.root(), *E.SCREEN_KEYS)
        if rc2 != 0:
            log(f'eca: warning: could not set the screen\'s keys (tmux exited {rc2}: {msg2.strip()[:200]})')
        log(f'eca: screen open: {name} ({kind}; attach: {E.attach_cmd(self.root())})')
        out.write(attach + f'{name}\n')
        return 0

    def eca_watch(self, out):
        """"watch" in aos-spec/agent/eca: follow what it does, until this round is answered (ours: the history lines added, one a line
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
        """"peek" in aos-spec/agent/eca: answered at once, not queued, not in the conversation; only status and usage."""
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
            a2a = self.eca_a2a(self.llm_seen())
            more = ''
            if kind in A2A.HAS_INBOX:      # "The eca-a2a switch" in aos-spec/agent/eca/eca-a2a: on by default; a fifth line either way (codex, pi: none, as before)
                more = (f'a2a: on, wait {a2a["wait"]:g} s\n' if a2a.get('a2a') else f'a2a: off ({a2a.get("off")})\n')
            out.write(f'{st}\ncli: {" ".join([kind] + flags)}\nsession: {sid or "none yet"}\nscreen: {scr}\n{more}')
            return 0
        return self.h_agent(['tokens'], b'', out)       # usage: what agent tokens says ("tokens" in aos-spec/agent/tokens)


PLUG = {'name': 'eca', 'mixins': (EcaMixin, ScreenMixin)}     # this extension's plug (agent_plug.py)
