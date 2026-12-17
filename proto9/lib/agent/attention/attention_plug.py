# attention_plug.py: the attention extension on a running agent: its plug (the mixin of agent.Agent), the Attention object and the calls it answers.
# "attention" in aos-spec/agent/attention: carried at X's level (X ext add attention), it answers "X attention ..." and
# X/attention/.sock, keeps its things in X/attention/, and while carried has two notify hooks on the agent (mail_to_user
# on new_mail, talk_to_user on parked) that pass letters and spoken rounds on to it. Attention is the queue itself (what
# it needs of the agent is attention_host.Host); AttentionMixin switches it on and off.
import os
import threading

import aoslib as L
import aospath
import attention_calls as calls
import attention_fwd as fwd
from attention_host import Host
import attention_limit as limit
import attention_queue as queue
import attention_std as stdlib
import attention_user as user
import userstate
from agentbase import HOOK_TIMEOUT, log
from attention_store import Store, now, ts

NAME = 'attention'
HOOKS = (('new_mail', 'mail_to_user'), ('parked', 'talk_to_user'))
SWEEP = 15      # seconds between two sweeps (expired items, the butler's waits); ours
HELP = [('ask --from <root> [--kind K] [--level L] [--by T] [--topic W] [-t S]', 'ask the user one thing (the item, JSON, on stdin); 3 = taken'),
        ('notify --from <root> [--level L] [--by T] [--topic W] [--replace KEY]', 'tell the user one thing, no answer wanted'),
        ('check ask|notify ...', 'the same words and stdin, judged only: nothing queued or counted'),
        ('record ask|notify ...', 'shown to the user on screen already: counted, not queued'),
        ('listen [-t S] <id>', 'wait for the answer to an ask'),
        ('rm <id>', 'withdraw an item you sent'),
        ('get [-j] <id>', 'one item'),
        ('ls [--from <root>] [--state S] [-j]', 'the items waiting (or of one state, or all); looking changes nothing'),
        ('status [--from <root>]', 'afk or back, how many wait, how long an answer usually takes'),
        ('limit ls|status [--from <root>]', 'the limit table; how much of each limit is used'),
        ('readings', 'one JSON line: the readings so far'),
        ('next --via <way> [--more] [-j]', "the user's side: take the next batch (marks it shown)"),
        ('answer <id> <words> | --recommended <id>... | --all', "the user's side: answer"),
        ('drop <id> [reason]', "the user's side: do not ask me this"),
        ('later <id> [--until T]', "the user's side: put it back in the queue"),
        ('forward mail|talk', 'what the two hooks call, their event on stdin'),
        ('sweep', 'do now what time brings (expired items, the butler\'s waits)')]


class Attention:
    """One node's queue for the user's attention: every call under one lock; a thread sweeps what time brings."""

    def __init__(self, host):
        self.host, self.root = host, host.root
        self.folder = os.path.join(self.root, NAME)
        os.makedirs(self.folder, exist_ok=True)
        self.cv = threading.Condition(threading.RLock())
        self.store, self.closed, self.started, self.swept = Store(self.folder), False, ts(), 0
        threading.Thread(target=self.tick, daemon=True).start()

    def log(self, msg):
        log(f'attention: {msg}')

    def std(self):
        return stdlib.load(self.folder)

    def std_or(self, default):
        try:
            return self.std()
        except stdlib.Broken:
            return default

    def limits(self):
        return limit.load(self.folder)

    def measure(self, row, w, it):
        keep = self.std_or({}).get('keep_days', {}).get('ledger', 90)
        return queue.measure(self.store, row, w, it, self.started, keep, lambda w, per: fwd.tr_used(self, w, per))

    def count_in(self, it):
        c = it['cost']
        self.store.add_totals(asks=int(it['type'] == 'ask'), notes=int(it['type'] == 'notify'), high=int(it.get('level') == 'high'),
                              do=int(it.get('kind') == 'do'), chars=c['chars'], chars_used=c['chars'], lines=c['lines'],
                              terms=c['terms'], figures=c['figures'], options=c['options'])

    def end(self, it, state, why=None):
        it.update(state=state, ended=ts(), **({'why': why} if why else {}))
        self.store.put(it)
        self.store.ledger(state, id=it['id'], type=it['type'], **{'from': queue.who(it)})

    def wrap(self, text):
        try:
            import butlerwrap
            return butlerwrap.wrap(text)
        except Exception as e:      # the confirm text is missing: the answer still goes, and the log says so
            self.log(f'the confirm text was not added to a letter ({type(e).__name__}: {e})')
            return text

    def copy_to_butler(self, it, hold=True):
        fwd.copy_to_butler(self, it, hold)

    def changed(self):
        """After the queue changed: the one line for a prompt (FOLDER/line), and whoever listens looks again."""
        c, std = queue.counts(self.store), self.std_or(None)
        if std is not None:
            with open(os.path.join(self.folder, '.line.tmp'), 'w', encoding='utf-8') as fh:
                fh.write(stdlib.word(std, 'line', asks=c['asks'], notes=c['notes'], high=c['high']) + '\n')
            os.replace(os.path.join(self.folder, '.line.tmp'), os.path.join(self.folder, 'line'))
        with self.cv:
            self.cv.notify_all()

    def sweep(self):
        with self.cv:
            self.swept = now()
            try:
                std = self.std()
            except stdlib.Broken:
                return
            n = user.expire(self)
            fwd.sweep(self)
            us = userstate.read(self.root)
            if us['since'] != self.store.state.get('us_since'):
                self.store.state['us_since'] = us['since']
                self.store.ledger('state', state=us['state'], by=us['by'])
            if self.store.state.get('pruned') != ts()[:10]:
                self.store.state['pruned'] = ts()[:10]
                self.store.prune(std['keep_days']['items'], std['keep_days']['ledger'])
            self.store.save_state()
            if n:
                self.changed()

    def tick(self):
        k = 0
        while not self.closed:
            if self.host.stopping():
                return self.close()
            k += 1
            if k >= SWEEP:
                k = 0
                try:
                    self.sweep()
                except Exception as e:      # one bad sweep must not end the thread, nor the agent
                    self.log(f'sweep failed: {type(e).__name__}: {e}')
            threading.Event().wait(1)

    def close(self):
        self.closed = True
        with self.cv:
            self.cv.notify_all()

    def call(self, argv, stdin, out):
        rc = L.help_at(argv, HELP, out, NAME)
        if rc is not None:
            return rc
        if not argv:
            raise L.unknown_word('', HELP, NAME)
        w, rest = argv[0], argv[1:]
        with self.cv:
            if now() - self.swept > 2 and w not in ('sweep', 'help'):
                self.sweep()
            if w in ('ask', 'notify'):
                return calls.take(self, w, rest, stdin, out)
            if w in ('check', 'record'):
                if rest[:1] not in (['ask'], ['notify']):
                    raise L.UsageError(f'usage: attention {w} ask|notify ...   (the same words and stdin as ask or notify)')
                return calls.take(self, rest[0], rest[1:], stdin, out, w)
            if w == 'forward' and rest in (['mail'], ['talk']):
                return (fwd.mail if rest[0] == 'mail' else fwd.talk)(self, stdin, out)
            if w == 'sweep' and not rest:
                self.sweep()
                return 0
            f = {'listen': calls.listen, 'rm': calls.rm, 'get': calls.get, 'ls': calls.ls, 'status': calls.status,
                 'limit': calls.limit_call, 'readings': calls.readings, 'next': user.next_call, 'answer': user.answer,
                 'drop': user.drop, 'later': user.later}.get(w)
            if f is None:
                raise L.unknown_word(w, HELP, NAME)
            try:
                return f(self, rest, stdin, out)
            except stdlib.Broken as e:
                out.write(L.err_text(str(e)))
                return 1


class AttentionMixin:
    """The switch of attention on an agent: a mixin of agent.Agent (self.extl, self.hooks, self.srvs, self.cv)."""

    def attention_on(self):
        with self.cv:
            return NAME in self.extl.get('X', ())

    def attention_open(self, first=False):
        """Make the Attention (once) and put its two hooks on; letters already in the box stay as they came."""
        if not self.proc:
            return None
        if getattr(self, 'attn', None) is None or self.attn.closed:
            self.attn = Attention(Host(self))
        with self.cv:
            for ev, name in HOOKS:
                self.hooks.setdefault(ev, {})[name] = {'target': aospath.prog(name), 'blockable': False, 'timeout': HOOK_TIMEOUT}
        if first:
            with self.attn.cv:
                for n in self.attn.host.mail_unread():
                    self.attn.store.state['mail'].setdefault(str(n), 'before')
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


PLUG = {'name': NAME, 'mixins': (AttentionMixin,)}     # this extension's plug (agent_plug.py)
