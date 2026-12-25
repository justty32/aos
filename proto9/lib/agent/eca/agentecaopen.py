# agentecaopen.py: what eca open starts: the llm line it opens on, the conversation and its marks, the CLI in the screen's tmux session; a mixin of agent.Agent.
# "open" in aos-spec/agent/eca/main-screen: the CLI in a tmux session of its own server (ecascreen.py), on the same
# conversation as the llm path ("Same conversation" in aos-spec/agent/eca, X/eca/session.json); with eca-a2a its
# settings let eca-llm put a round's words into it. Every refusal comes before anything is changed. eca open itself
# (already open, the wait for a model call) is agenteca.eca_open, or agentyield.eca_open_yield.
import os
import shlex

import ecaa2a as A2A
import ecaargv as EA
import ecaclaude as C
import ecaclaudellm as CL
import ecaclaudemerge as MS
import ecalib as E
import ecaguardstart as G
import ecascreen as S
import kernlib
from agentbase import effective_system, log, reply
from ecallmslot import limited

# what the screen's CLI gets from this agent's env, not from the tmux server's (ours)
SCREEN_ENV = ('AOS_HOME', 'PATH', 'CLAUDE_CONFIG_DIR', 'CODEX_HOME', 'TMPDIR')


def no_cli(sub):
    return (f'eca {sub}: this agent declares eca, but its llm is not eca-llm, so there is no CLI to '
            f'{"open" if sub == "open" else "ask"} (agent llm set <eca-llm> claude|codex|pi [flags]); nothing done')


class OpenMixin:
    """What eca open starts (agenteca.eca_open decides when)."""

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
        try:      # own flags eca-llm would refuse: no screen with them as the CLI's flags
            E.own_opts(E.agent_free(llm)[2:], kind)
        except ValueError as e:
            return None, (1, f'eca open: {e}; nothing opened')
        if kind in E.NO_SCREEN:      # "open" in aos-spec/agent/eca: a CLI with no screen (agy, eca impl) is refused, before PATH is looked at
            return None, (1, f"eca open: this agent's llm ({kind}) has no screen (its interactive mode cannot take the "
                             f'aos tools); talk to it by mail or "aos req {self.root()} agent say"; nothing opened')
        why = S.missing()
        if why:
            return None, (1, f'eca open: {why}')
        if not E.found(kind):
            return None, (1, f'eca open: {kind} is not on PATH')
        return (kind, cli[1], a2a, cl), None

    def open_check(self, kind, flags, cl, opts=None, recap=True):
        """The refusals of screen_make, looked at without writing anything (a yielding open stops nothing before them) ->
        the sentence, or None. opts: eca-llm's own flags on the llm line (read here when not given). recap: False where
        a forked agent's first round may still be running (screen_make looks again)."""
        if opts is None:
            opts = self.eca_a2a(self.llm_seen())
        own = kind == 'claude' and G.own_settings(flags)
        mode = G.mode(self.proc)
        blocked = mode == 'block'
        why = G.why_not(self.proc, kind, flags, sorted(opts.get('env') or {}), mode)
        if why and blocked:      # the guard cannot go in ("When the guard cannot be attached")
            return f"eca open: {G.unattached(self.proc, 'eca open', why, mode)}; nothing opened"
        if opts.get('merge') and kind == 'claude':      # their settings file, checked before anything is written
            try:
                MS.read(opts['merge'], blocked)
            except C.Blocked as e:
                return f'eca open: {e}; nothing opened'
        if cl and not own:      # hooks.json unreadable: Blocked now, before anything is written
            try:
                C.source_hooks(C.source_of(self.proc))
            except C.Blocked as e:
                return f'eca open: {e}; nothing opened'
        if recap and not E.read_session(self.proc, kind) and E.fork_recap(self.proc):      # a screen has no prompt of ours to put it before: it would never be given
            return ('eca open: this agent was forked and its recap has not been given to its CLI yet; that happens with its '
                    f'first round: aos req {self.root()} agent ask "...", then open; nothing opened')
        return None

    def screen_make(self, kind, flags, a2a, cl, name, attach, out):
        """"open" in aos-spec/agent/eca: start the CLI in a new screen (the conversation kept in X/eca/session.json).
        Every refusal comes before anything is changed (the conversation, its marks, the settings files)."""
        with self.cv:
            system = effective_system(self)
        why = self.open_check(kind, flags, cl, a2a)
        if why:
            return reply(out, 1, why)
        try:
            mode = G.mode(self.proc)      # one reading for this start; it may have gone to block since open_check
            why = G.why_not(self.proc, kind, flags, sorted(a2a.get('env') or {}), mode)
            refused = why and G.unattached(self.proc, 'eca open', why, mode)      # mode log: None, its one warning line
            if refused:
                return reply(out, 1, f'eca open: {refused}; nothing opened')
            theirs = None
            if a2a.get('merge') and kind == 'claude':
                theirs = MS.read(a2a['merge'], mode == 'block', self.proc, 'eca open')
            sid = E.read_session(self.proc, kind)
            shown = E.mask_env([kind] + flags)      # what peek says while the screen is open: the llm line's own flags, nothing of ours
            if cl:
                sid, more = CL.screen_session(self.proc, sid, system, a2a.get('env'))
                flags = flags + more
            return self.screen_start(kind, flags, sid, system, a2a, name, attach, out, shown, cl, theirs)
        except C.Blocked as e:      # hooks.json unreadable: the CLI is not started (aos-spec/agent/eca/claude/hook)
            return reply(out, 1, f'eca open: {e}; nothing opened')

    def screen_start(self, kind, flags, sid, system, a2a, name, attach, out, shown, cl=False, theirs=None):
        if a2a.get('a2a') and kind in A2A.HAS_INBOX:
            # eca-a2a (aos-spec/agent/eca/eca-a2a): the screen's Claude Code takes messages from outside (crossSessionInbound accept) and
            # its hooks tell us the inbox, the receipts and the answers; only through --settings <a file of this agent>,
            # nothing of the user's own settings is written
            A2A.reset(self.proc)
            flags = flags + ['--settings', A2A.write_settings(self.proc, cl, theirs)]      # cl: with claude's (ecaclaude.screen_merge)
        elif kind == 'claude' and not G.own_settings(flags):
            # no eca-a2a: still the one hook that keeps the session id (a /clear in the screen starts another one);
            # not when the CLI's flags have their own --settings (theirs is neither merged nor overridden; the guard: screen_make)
            flags = flags + ['--settings', A2A.write_session_settings(self.proc, cl, theirs)]
        argv, keep = EA.screen_argv(kind, flags, self.proc, sid, system, a2a.get('env'))
        if keep:
            E.write_session(self.proc, kind, keep)     # "Same conversation" in aos-spec/agent/eca: the llm path goes on with this conversation
            if cl:      # a new conversation: what it is given is what it records ("system is appended" in claude/impl.md)
                CL.snapshot(self.proc, keep, system, True)
        # the pane's env is the tmux server's, not ours (a server someone else started keeps its own): the names that
        # pick the CLI's account and the aos tree go over as ours, set or unset; AOS_KERNEL as the
        # tools get it ("env when calling the llm" in aos-spec/agent/llm-self), not ours
        env = {v: os.environ.get(v) for v in SCREEN_ENV}
        env[kernlib.KERNEL_ENV] = self.kernel_env().get(kernlib.KERNEL_ENV)
        env.update(E.start_env(self.proc, 'eca open', a2a.get('env')))      # the line's --env and its TMPDIR, before `unset` is worked out
        # and never a Claude Code session's own names (E.FOREIGN_ENV): taken away on the CLI's own command line, the
        # layer that holds whoever started the tmux server
        unset = [a for v, val in env.items() if val is None for a in ('-u', v)] + \
                [a for v in E.FOREIGN_ENV for a in ('-u', v)]
        argv = self.slot_argv(kind, argv) if self.screen_slot else limited(kind, argv, 'screen')      # behind aos-eca-run: K's slot, or only the memory limit
        cmd = ' '.join(shlex.quote(a) for a in ['env'] + unset + argv)
        rc, msg = S.start(self.root(), name, self.cwd or self.proc,
                          [(E.SELF_ENV, self.proc)] + [(v, val) for v, val in env.items() if val is not None], cmd)
        if rc != 0:
            return reply(out, 1, f'eca open: tmux new-session exited {rc}: {msg.strip()[:300]}')
        rc1, msg1 = S.keep_line(self.root(), shown)      # at once: peek may ask while the slot is handed over
        if rc1 != 0:
            log(f'eca: warning: could not keep the llm line on the screen (tmux exited {rc1}: {msg1.strip()[:200]})')
        why = self.slot_handed()      # the pane's aos-eca-run took the slot over, else the screen is closed again
        if why:
            return reply(out, 1, why)
        # the server is this screen's own: its prefix is Ctrl-], not the Ctrl-b of the user's own tmux, so a nested attach
        # does not clash; the status line says how to detach, also when attached by hand
        rc2, msg2 = S.set_keys(self.root())
        if rc2 != 0:
            log(f'eca: warning: could not set the screen\'s keys (tmux exited {rc2}: {msg2.strip()[:200]})')
        log(f'eca: screen open: {name} ({kind}; attach: {E.attach_cmd(self.root())})')
        out.write(attach + f'{name}\n')
        return 0
