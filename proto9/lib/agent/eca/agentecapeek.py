# agentecapeek.py: "X eca watch" and "X eca peek status|usage" ("watch", "peek" in aos-spec/agent/eca/main-screen); a mixin of agent.Agent.
import time

import aos_lib as L
import ecaa2a as A2A
import ecalib as E
import ecascreen as S
from agentbase import reply
from agentecaslot import slot_line

PEEKABLE = ('status', 'usage')


class PeekMixin:
    """watch and peek: answered at once, not in the conversation."""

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
            up = self.screen_up()
            scr = (f'open ({E.attach_cmd(self.root())})' if up else 'closed')
            # an open screen still runs the line it was opened with (llm set may have come since); the lines below are about the next call
            line = (up and S.kept_line(self.root())) or E.mask_env([kind] + flags)      # nothing kept: a screen of an older version
            sid = E.read_session(self.proc, line[0])
            a2a = self.eca_a2a(self.llm_seen())
            run, why = self.llm_run_argv()    # takes self.cv itself, so not under it; a line that cannot run now must not say "on"
            if run and not L.runnable(run[0]):      # the target gone since llm set (as llm set tests it): llm_run_argv only replaces words
                why = f'{run[0]} is not there or not runnable'
            more = ''
            if kind in A2A.HAS_INBOX:      # "The eca-a2a switch" in aos-spec/agent/eca/eca-a2a: on by default; a fifth line either way (codex, pi: none, as before)
                if why:
                    more = f'a2a: off (the llm line cannot be called now: {L.one_line(why, 200)})\n'
                else:
                    more = f'a2a: on, wait {a2a["wait"]:g} s\n' if a2a.get('a2a') else f'a2a: off ({a2a.get("off")})\n'
            more += E.line_lines(self.proc, kind, a2a, flags)      # eca-llm's --env, --merge-settings, the eca guard (ecalib)
            more += slot_line(self.proc, (a2a or {}).get('kernel', ''))      # only with --eca-kernel in the llm line: waiting, held or none (agentecaslot)
            out.write(f'{st}\ncli: {" ".join(line)}\nsession: {sid or "none yet"}\nscreen: {scr}\n{more}')
            return 0
        return self.h_agent(['tokens'], b'', out)       # usage: what agent tokens says ("tokens" in aos-spec/agent/tokens)

