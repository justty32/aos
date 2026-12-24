# attention_plug.py: the attention extension's plug on a running agent: AttentionMixin (the mixin of agent.Agent) and PLUG.
# "attention" in aos-spec/agent/attention: carried at X's level (X ext add attention), it answers "X attention ..." and
# X/attention/.sock, keeps its things in X/attention/, and while carried has two notify hooks on the agent (mail_to_user
# on new_mail, talk_to_user on parked; conf.json "hooks": "keep" leaves them as set) that pass letters and spoken rounds on to it. Attention (attention_core) is the
# queue itself (what it needs of the agent is attention_host.Host); AttentionMixin switches it on and off.
import os

import aos_lib as L
import aos_path
from attention_core import NAME, Attention
import attention_door as doors
from attention_help import HELP      # moved to attention_help; the agent's help reaches it as attention_plug.HELP
from attention_host import Host
import attention_std as stdlib
from attention_store import read_json
from agentbase import HOOK_TIMEOUT, log

HOOKS = (('new_mail', 'mail_to_user'), ('parked', 'talk_to_user'))


class AttentionMixin:
    """The switch of attention on an agent: a mixin of agent.Agent (self.extl, self.hooks, self.srvs, self.cv)."""

    def attention_on(self):
        with self.cv:
            return NAME in self.extl.get('X', ())

    def attention_keeps_hooks(self):
        """X/attention/conf.json "hooks": "keep" ("Letters are passed on" in aos-spec/agent/attention/as-attention); default "set"."""
        c = read_json(os.path.join(self.attn.folder, 'conf.json'), {})
        v = c.get('hooks', 'set') if isinstance(c, dict) else 'set'
        if v not in ('set', 'keep') and not getattr(self, 'attn_hooks_said', False):
            self.attn_hooks_said = True
            log('attention: conf.json "hooks" is not "set" or "keep": "set" is used')
        return v == 'keep'

    def attention_open(self, first=False):
        """Make the Attention (once) and put its two hooks on; letters already in the box stay as they came. With "hooks":
        "keep" the hooks of those names stay as they are; only ext add (first) puts on one that is not there."""
        if not self.proc:
            return None
        if getattr(self, 'attn', None) is None or self.attn.closed:
            self.attn = Attention(Host(self))
        keep = self.attention_keeps_hooks()
        with self.cv:
            for ev, name in HOOKS:
                if not keep or first and name not in self.hooks.get(ev, {}):
                    self.hooks.setdefault(ev, {})[name] = {'target': aos_path.prog(name), 'blockable': False, 'timeout': HOOK_TIMEOUT}
        if first:
            with self.attn.cv:
                for n in self.attn.host.mail_unread():
                    self.attn.store.state['mail'].setdefault(str(n), 'before')
                self.attn.store.state.pop('talk_in', None)      # the sweep brings in what is parked now
                self.attn.store.save_state()
        return self.attn

    def attention_take_on(self):
        """X ext add attention (on_add, before it is registered) -> '' or why not."""
        if not self.proc:
            return 'a one-shot agent cannot carry attention'
        try:
            self.attention_open(first=True)
            self.attention_serve(force=True)
        except (OSError, stdlib.Broken) as e:
            return f'attention could not be made ({e})'
        log('ext add: attention (letters and spoken rounds are passed on to it from now on)')
        return ''

    def attention_add(self):
        """X ext add attention: a failed add leaves nothing ("Cannot be added" in aos-spec/base/ext/main-detail), so what it
        put on before failing (its two notify hooks, its queue) is taken off again. -> '' or why not."""
        why = self.attention_take_on()
        if why and self.proc:
            self.attention_take_off()
        return why

    def attention_take_off(self):
        """X ext rm attention (on_rm): its two hooks go, its .sock goes, the waiting listens end; X/attention/ stays."""
        with self.cv:
            for ev, name in HOOKS:
                self.hooks.get(ev, {}).pop(name, None)
                if not self.hooks.get(ev, True):
                    self.hooks.pop(ev, None)
        srv, self.attn_srv = getattr(self, 'attn_srv', None), None
        if srv is not None:
            if srv in self.srvs:
                self.srvs.remove(srv)
            L.stop_serving(srv)
        if getattr(self, 'attn', None) is not None:
            doors.close_all(self.attn)
            self.attn.close()
            self.attn = None
        log('ext rm: attention (its queue stays in attention/; nothing is passed on to it from now on)')
        return ''

    def attention_serve(self, force=False):
        """X/attention/.sock (argv after "attention"), once, while carried: at the start (ext_serve) and at ext add."""
        if not self.proc or not (force or self.attention_on()) or getattr(self, 'attn_srv', None) is not None:
            return
        a = self.attention_open()
        self.attn_srv = L.serve(os.path.join(a.folder, '.sock'), self.h_attention_sock, 'agent')
        self.srvs.append(self.attn_srv)
        doors.open_all(a)
        doors.untold(a)

    def h_attention_sock(self, argv, stdin, out):
        try:
            return self.h_attention(argv, stdin, out)
        finally:
            self.save()

    def h_attention(self, argv, stdin, out):
        a = getattr(self, 'attn', None)
        if a is None or a.closed or not self.attention_on():
            raise L.UsageError(f'unknown call "attention{" " + argv[0] if argv else ""}": this node does not carry attention '
                               '("X ext ls" has no attention; "X ext add attention" takes it on); nothing done')
        return a.call(argv, stdin, out)


PLUG = {'name': NAME, 'mixins': (AttentionMixin,),     # this extension's plug (agent_plug.py)
        'calls': {('attention',): 'h_attention'},
        'ext': {'names': {'X': ('wca', ('attention',))},
                'switch': {('X', 'attention'): {'add': 'attention_add', 'rm': 'attention_take_off', 'open': 'attention_open',
                                                'serve': 'attention_serve'}}},
        'help': {'rows': {(): ('wca', [('attention', 'the queue for the user behind this node: ask, notify, listen, status')])},
                 'here': {('attention',): ('attention_on',)}, 'elsewhere': ('attention',)}}
