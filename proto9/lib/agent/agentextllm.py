# agentextllm.py: the llm part on an agent -- X carries llm at its own level, beside agent: X llm ... and X/llm/.sock answered as a stand-alone llm kernel answers them.
# "as-llm" in aos-spec/llm/kernel. The part itself is lib/llm/kernel/llmkpart.LLMPart (the same one llm-kernel carries);
# what it needs of the agent is AgentHost. LLMExtMixin is the plug's switch (its PLUG 'ext': llm_take_on, _take_off,
# _open, _serve), the calls (h_llm, answered without the agent's lock or a save, so they are answered while a round
# runs, a call from X's own round too), and the stop (llm_kill on SIGTERM, llm_down in agent.run: after the timer,
# before the agent's own wrap-up).
import io, json, threading

import aos_lib as L
import agent_plug
from agentbase import log
from llmkhost import Host
from llmkpart import LLMPart
from mailgatefree import screen_busy
from prochook import Unreadable

NAME = 'llm'
SWITCH = threading.Lock()     # one ext add / ext rm llm at a time (one agent a process)
DRAIN_WAIT = 5      # ours: seconds an ext add llm waits for a part taken off to finish its calls in flight
FINISH = threading.Lock()    # one close a part: X stopping while an ext rm llm is still finishing ends it once


class Buf:
    def __init__(self):
        self.s = ''

    def write(self, s):
        self.s += s


class AgentHost(Host):
    """What the llm part needs of the agent carrying it: X's root, whether X is stopping, and for the notices
    ("impl/notify" in aos-spec/llm/kernel) X's own agent and X's mailbox."""
    has_agent = True

    def __init__(self, agent):
        super().__init__(agent.proc, stopping=lambda: agent.stopping)
        self.agent = agent

    def say(self, text):
        """In X's own name, from <X>/llm, queued: never joins a round that runs; an idle agent starts one on it."""
        rc, _ = self.agent.say(text, queue=True, frm=self.root + '/llm')
        return rc == 0

    def busy(self):
        """Not idle (a round runs, paused, stopping), or a turn runs in its eca screen (the mark mail_gate reads)."""
        a = self.agent      # the plugs at screen_open (eca); none says no -> still there, as when it cannot be asked
        return a.state != 'idle' or screen_busy(self.root, lambda r: all(agent_plug.call(a, a.PLUGS, 'screen_open', r)))

    def mail(self, to, title, text):
        """From X's mailbox, as mail send -j (attention_host.mail_send). -> True sent, False not now (stopping, or the
        receiver busy: exit 126; kept in outbox.json), None not taken (dropped; logged without the receiver's words).
        Saved after, as a mail send on X/.sock is (agentcalls.handle): the sent letter's record survives a restart. Called
        from the notices' tick only when a letter is sent or retried, with no lock of theirs held."""
        if self.agent.stopping:
            return False
        body = {'title': L.one_line(title, 200) or '-', 'text': text or ''}
        buf = Buf()
        try:
            rc = self.agent.h_mail(['send', '--to', to, '-j'],
                                   io.BytesIO(json.dumps(body, ensure_ascii=False).encode()), buf)
        finally:
            self.agent.save()
        if rc == 0:
            return True
        if rc == 126:
            return False
        self.log(f'notify: a letter to the window was not sent (mail send exit {rc})')
        return None


class LLMExtMixin:
    """The llm part of an agent: a mixin of agent.Agent (self.cv, self.proc, self.src, self.extl, self.stopping)."""

    def llm_on(self):
        with self.cv:
            return NAME in self.extl.get('X', ())

    def llm_part(self):
        """The part that answers "X llm ..." now: up, or taken off and still finishing its calls in flight; else None."""
        p = getattr(self, 'llmk', None)
        return None if p is None or p.end.is_set() else p

    def llm_use_part(self):
        """The part whose lines "X readings kernel.use/v1" gives (agentextkern), or None."""
        return self.llm_part()

    def llm_open(self):
        """Make the part and read its list, once: a start whose list has llm (agentext.ext_load), or ext add llm. A part
        taken off and still finishing is waited for (DRAIN_WAIT s at most). -> '' or why not."""
        if not self.proc:
            return 'a one-shot agent cannot carry llm'
        p = self.llm_part()
        if p is not None and not p.stopping:
            return ''
        if p is not None and not p.end.wait(DRAIN_WAIT):
            return (f'the llm part taken off is still finishing {p.in_flight()} call(s) in flight ("{self.proc} llm queue" '
                    'shows them); add it again once they are done')
        p = LLMPart(AgentHost(self), self.src)
        try:
            why = p.open(strict=True)       # "Model list" in aos-spec/llm/kernel/impl: X/llm/conf.json, then S/llm/conf.json
        except L.HomeUnset as e:      # X/llm/hooks.json holds $AOS_HOME/... and AOS_HOME is not set: the part does not start, the file is left as it is
            why = str(e) if isinstance(e, Unreadable) else f'X/llm/hooks.json: {e}'
        if why:
            return f'its llm part cannot start: {why}'
        self.llmk = p
        return ''

    def llm_serve(self, force=False):
        """X/llm/.sock and the part's "up:" line, once, while carried: at the start (agentext.ext_serve, before started
        is sent) and at ext add."""
        p = self.llm_part()
        if not self.proc or p is None or not (force or self.llm_on()):
            return
        p.serve()
        if p.ticker is None:
            p.up('carried by the agent; ')

    def llm_take_on(self):
        """X ext add llm (on_add, before it is registered): the part made, its list read, served now -> '' or why not."""
        with SWITCH:
            why = self.llm_take_on1()
        if not why:
            with self.cv:
                self.use_sign()
        return why

    def llm_take_on1(self):
        why = self.llm_open()
        if why:
            return why
        try:
            self.llm_serve(force=True)
        except OSError as e:
            p, self.llmk = self.llmk, None
            p.close()
            return f'its llm part could not be served ({e})'
        log('ext add: llm (X answers "llm ..." from now on)')
        return ''

    def llm_take_off(self):
        """X ext rm llm (on_rm; "Remove" in aos-spec/llm/kernel/as-llm): as when the llm kernel stops -- the waiting and
        new calls answer stopping (1), the ones in flight finish, then X/llm/.sock and X/llm/status go; X/llm/ stays.
        The agent goes on as it was. -> ''."""
        with SWITCH:
            p = self.llm_part()
            if p is None or p.stopping:
                return ''
            p.stop()
        with self.cv:
            self.use_sign()      # not carried any more: the kernel above does not ask
        n = p.in_flight()
        p.log(f'stopping (ext rm llm; {n} call(s) in flight finish first)')
        threading.Thread(target=self.llm_finish, args=(p,), daemon=True).start()
        log('ext rm: llm (X/llm/ stays; "llm ..." is not answered once the calls in flight are done)')
        return ''

    def llm_finish(self, p):
        p.wait_done()
        with FINISH:
            if p.end.is_set():      # the other one (ext rm llm's thread, or X stopping) closed it
                return
            p.close()
        p.log('stopped')

    def llm_kill(self):
        """SIGTERM (a kernel's kill): the calls in flight get KILL_GRACE s, then they are cut and answer stopping."""
        p = self.llm_part()
        if p is not None:
            p.stop(kill=True)

    def llm_down(self):
        """X stops (agent.run, after the timer, before the agent's own wrap-up; "Stop and start" in
        aos-spec/llm/kernel/as-llm): waiting calls answer stopping (the tick did it already), the ones in flight finish."""
        p = self.llm_part()
        if p is None:
            return
        p.stop()
        p.log(f'stopping ({p.in_flight()} call(s) in flight finish first)')
        self.llm_finish(p)

    def h_llm(self, argv, stdin, out):
        """X llm ... on X/.sock: the part's, word for word. Not carried (never added, or ext rm llm and its calls in flight
        are done): an unknown call, exit 2 ("Unknown calls" in aos-spec/proc), saying how to take it on."""
        p = self.llm_part()
        if p is None:
            raise L.UsageError(f'unknown call "llm{" " + argv[0] if argv else ""}": {self.proc} does not carry llm ("ext ls" '
                               f'has no llm; "{self.proc} ext add llm" takes it on); nothing done')
        return p.dom(argv, stdin, out)


PLUG = {'name': NAME, 'mixins': (LLMExtMixin,),     # this plug (agent_plug.py)
        'calls': {('llm',): 'h_llm'},
        'calls_unlocked': {('llm',): 'h_llm'},
        'at': {'use_part': 'llm_use_part'},
        'ext': {'names': {'X': ('attention', ('llm',))},
                'switch': {('X', 'llm'): {'add': 'llm_take_on', 'rm': 'llm_take_off', 'load': 'llm_open', 'serve': 'llm_serve'}}},
        'help': {'rows': {(): ('attention', [('llm', 'the llm kernel this object is too: models, call, queue, hold, drop, limit, tokens, hook')])},
                 'here': {('llm',): ('llm_on',)}, 'elsewhere': ('llm',)}}
