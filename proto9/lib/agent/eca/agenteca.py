# agenteca.py: "X eca open [-a] [--wait [S]] | close | watch | peek <command>" on an agent that declared eca; the eca plug and its words.
# An eca is one by its own declaration: X's ext list names eca ("Which agent is an eca" in aos-spec/agent/eca/as-eca); the
# llm is not looked at for that, only where a call needs the CLI (open, peek): with another llm those fail, they do not
# crash; the llm as run now ($AOS_... words replaced: agentclaude.llm_seen). The screen is the CLI in a tmux session
# on the same conversation as the llm path (ecalib.py); with eca-a2a, eca-llm puts the round's words into it. Its
# mixins of agent.Agent, by job: the words and eca open (here), what open starts (agentecaopen.py), no screen while a
# model call runs without it (agentecacall.py), watch and peek (agentecapeek.py), sentences joining a running turn off
# screen (agentinterject.py); the CLI that stays after its round (agentkept.py); closing the screen, closing it when the agent stops, and rerunning the rounds it stopped
# (agentscreen.py); a person's open that makes a running round give way (agentyield.py), the screen relayed to a caller's terminal (agentecatty.py), /usage read for aos-eca-usage (claude/ecaquota.py);
# the screen's slot at the eca kernel, when the eca's llm line names an eca kernel (--eca-kernel, agentecaslot.py).
import os
import time

import aos_lib as L
import ecainterject as I
import ecalib as E
import ecascreen as S
from agentbase import reply
from agentclaude import ClaudeLineMixin
from agentecacall import OPEN_WAIT, CallMixin
from agentecaopen import OpenMixin, no_cli
from agentecapeek import PEEKABLE, PeekMixin
from agentecaslot import SlotMixin
from agentecatty import TtyMixin
from agentinterject import InterjectMixin
from agentkept import KeptMixin
from agentscreen import ScreenMixin
from agentyield import YieldMixin
from ecaquota import QuotaMixin
from eca_claude_compact import ClaudeCompactMixin
from eca_ext import EcaExtMixin

USAGE = 'usage: eca open [-a] [--wait [S]] | close | watch | peek <command>   (peek: ' + ', '.join(PEEKABLE) + ')'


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

    def eca_forget(self):
        """"clear on an eca" in aos-spec/agent/eca: forget the CLI conversation, so the next round starts a new one: X/eca/session.json,
        a fork's recap not given yet, and, for claude, X/eca/claude/recap.json (else the new one gets a recap of entries that are gone). A file that is not
        there is fine. Not X/eca/claude/said.json and lost.json: they are keyed by the old session id, which is never used again."""
        for name in (('eca', 'session.json'), (E.FORK_RECAP,), ('eca', 'claude', 'recap.json')):
            try:
                os.remove(os.path.join(self.proc, *name))
            except OSError:
                pass

    def eca_clear(self):
        """agent clear (PLUG 'at' clear): an eca forgets its CLI conversation (eca_forget)."""
        if self.ext_here('eca') and self.proc:
            self.eca_forget()
            for f in I.own_files(self.proc):      # words of the CLI's own turns not taken in yet go with the history
                I.remove(f)

    def screen_name(self):
        return E.screen_name(self.root())     # eca-llm finds the same name from AOS_AGENT_SELF ("Blocked while the screen is open" in aos-spec/agent/eca)

    def screen_up(self):
        return S.up(self.root())

    def h_eca(self, argv, stdin, out):
        if argv[:1] == ['claude'] and self.ext_here('eca'):      # X eca claude ext (aos-spec/agent/eca/claude)
            import ecaclaude      # help first; not carried (claude_on): its own "does not carry claude", 2
            on, ext = self.claude_on(), argv[1:2] == ['ext']
            if ext or not on:
                why = ecaclaude.compact_why(*(E.split_llm(self.llm_seen()) or (None, []))) if on else ''
                return ecaclaude.ext_call(self.proc, self.src, argv[2:] if ext else [], out, on, why)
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
            return reply(out, 2, f'open -a attaches only from a terminal: run "{E.attach_cmd(self.root())}" on one '
                                 f'(the caller attaches, not the agent); nothing opened')
        if sub == 'tty':      # before the CLI check: "tty" alone says only that this agent relays ("open -a" in aos-spec/agent/eca)
            return self.eca_tty(rest, stdin, out)
        if sub == 'quota':
            return self.eca_quota(cli, rest, stdin, out)
        if sub in ('open', 'peek') and cli is None:     # declared, but its llm is not a CLI adapter: a plain failure
            return reply(out, 1, no_cli(sub))
        if sub == 'open' and rest == ['--yield']:      # X/eca/.exec's word for a person's open -a ("Which open gives way" in impl/yield)
            return self.eca_open_yield(out)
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
        seconds) waited for; while it opens, no model call starts (llm_begin), so none can start without it either.
        With an eca kernel, the screen's slot is taken before tmux starts (agentecaslot), --wait's one deadline for both."""
        name = self.screen_name()
        attach = f'attach: {E.attach_cmd(self.root())}\n'     # ours: how to see it; the last line is the name ("open")
        if self.screen_up():
            out.write(attach + name + '\n')
            return 0
        line, refused = self.open_line()      # what cannot open is refused at once, not after a wait
        if refused:
            return reply(out, *refused)
        why = self.open_check(line[0], line[1], line[3], line[2], recap=False)      # before --wait and the slot; the recap: a first round may be giving it now
        if why:
            return reply(out, 1, why)
        end = None if wait is None else time.time() + wait
        refused = self.kept_claim(wait, end)      # no model call in flight and no CLI staying, one deadline
        if refused:
            return reply(out, 1, refused)
        try:
            if self.screen_up():      # another eca open got there while this one waited
                out.write(attach + name + '\n')
                return 0
            line, refused = self.open_line()      # read again: agent llm set may have changed it while this waited
            if refused:
                return reply(out, *refused)
            refused = self.slot_take(line[0], wait, end, (line[2] or {}).get('kernel', ''))      # no K in the line: None at once
            if refused:
                return reply(out, 1, refused)
            self.yield_end_panes(self.yield_old_panes())      # a screen just gone: its CLI may still be ending (agentyield)
            rc = self.screen_make(*line, name, attach, out)
            if rc == 0:
                self.screen_note()
            return rc
        finally:
            self.slot_drop()      # a slot not handed to the pane is returned
            self.screen_release()


HELP_ROW = ('eca', 'the CLI screen of this eca: open, close, watch, peek')
HELP_ROWS = [('open [--wait [S]]', 'open the screen; the last line is its name (aos call X eca open -a also attaches)'),
             ('close', 'close the screen, keeping the conversation'),
             ('watch', 'follow what it does until this round is answered'),
             ('peek status|usage', 'the answer at once, not queued'),
             ('tty [<rows> <cols> <TERM> [<key>]]', 'used by a program: open -a relays the screen through it'),
             ('quota [-t S]', 'used by a program: aos-eca-usage reads /usage with it'),
             ('ext ls | add <name> | rm <name>', 'what the eca level carries'),
             ('claude', 'what Claude Code as this eca is handed: claude ext ls | add <name> | rm <name>')]
HELP_CLAUDE_ROWS = [('ext ls | add <name> | rm <name>', 'the items at the claude level (memory, compact); compact is on '
                    'unless taken off')]
PLUG = {'name': 'eca', 'mixins': (EcaMixin, OpenMixin, CallMixin, PeekMixin, InterjectMixin,
                                    KeptMixin, ScreenMixin, YieldMixin, SlotMixin, ClaudeCompactMixin, ClaudeLineMixin, EcaExtMixin,
                                    TtyMixin, QuotaMixin),     # this extension's plug (agent_plug.py)
        'calls': {('eca',): 'h_eca'},
        'help': {'rows': {(): ('agent', [HELP_ROW]), ('eca',): (None, HELP_ROWS), ('eca', 'claude'): (None, HELP_CLAUDE_ROWS)},
                 'here': {('eca',): ('ext_here', 'eca'), ('eca', 'claude'): ('claude_on',)}},
        'at': {'llm_begin': 'llm_begin', 'llm_end': 'llm_end', 'llm_after': 'screen_after', 'round_end': 'screen_watch',
               'stopping': 'screen_stop_start', 'clear': 'eca_clear', 'status_lines': 'eca_status_lines', 'screen_open': 'screen_open_at',
               'llm_blocked': 'llm_blocked', 'hold_go': 'hold_go', 'dropped': 'screen_dropped', 'reply': 'screen_answered',
               'cli_stays': 'kept_refusal', 'call_procs': 'kept_procs',
               'compact_by_cli': 'cli_compact_way', 'compact_cli_start': 'cli_compact_start', 'compact_cli_end': 'cli_compact_end',
               'llm_argv': 'eca_flags', 'llm_shown': 'eca_shown', 'llm_selfless': 'eca_selfless', 'ext_loaded': 'eca_loaded'},
        'ext': {'names': {'X': ('kernel', ('eca',)), 'eca': (None, ('eca-a2a', 'claude'))},
                'switch': {('X', 'eca'): {'add': 'eca_take_on', 'note': 'note_eca_off'},
                           ('agent', 'llm-self'): {'note': 'eca_note_llm_self'}},
                'defaults': {'eca': 'claude_default'}}}
