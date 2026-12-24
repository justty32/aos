# attention_core: the Attention object, one node's queue for the user's attention, with its lock, sweep thread and call dispatch.
# It needs of the agent only what attention_host.Host offers; AttentionMixin (attention_plug) is what puts it on an agent.
import collections
import os
import threading

import aos_file
import aos_lib as L
import attention_calls as calls
import attention_door as doors
import attention_fwd as fwd
from attention_help import HELP
import attention_limit as limit
import attention_queue as queue
import attention_renum as renum
import attention_std as stdlib
import attention_user as user
import userstate
from agentbase import log
from attention_store import Store, now, ts

NAME = 'attention'
SWEEP = 15      # seconds between two sweeps (expired items, the butler's waits); ours


class Attention:
    """One node's queue for the user's attention: every call under one lock; a thread sweeps what time brings."""

    def __init__(self, host):
        self.host, self.root = host, host.root
        self.folder = os.path.join(self.root, NAME)
        os.makedirs(self.folder, exist_ok=True)
        self.cv = threading.Condition(threading.RLock())
        self.waiting = collections.Counter()      # item id -> the listens waiting on it now
        self.late = {}      # door name -> its expired items still to be told (tell_later)
        self.telling = set()      # ids of the items whose expiry letter is queued or on its way
        self.doors, self.door_said = {}, {}      # the doors served now; when a refusal was last logged (attention_door)
        self.outside_since, self.outside_said = {}, set()      # spoken rounds without an item (attention_fwd)
        self.store, self.closed, self.started, self.swept = Store(self.folder), False, ts(), 0
        renum.forget(self)      # first: no sweep may meet a number the node is about to give out again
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
            return butlerwrap.wrap(text, pair=butlerwrap.confirm(self.root), always=True)
        except Exception as e:      # the confirm text is missing: the answer still goes, and the log says so
            self.log(f'the confirm text was not added to a letter ({type(e).__name__}: {e})')
            return text

    def copy_to_butler(self, it, hold=True):
        fwd.copy_to_butler(self, it, hold)

    def changed(self):
        """After the queue changed: the one line for a prompt (FOLDER/line), and whoever listens looks again."""
        c, std = queue.counts(self.store), self.std_or(None)
        if std is not None:
            aos_file.write_file(os.path.join(self.folder, 'line'),
                               stdlib.word(std, 'line', asks=c['asks'], notes=c['notes'], high=c['high']) + '\n')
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

    def tell_later(self, it):
        """The expiry letter of an item that came through a door: one thread a door, so a hanging asker holds up only itself."""
        name = it['door']
        if not it.get('untold'):
            it['untold'] = True      # kept on the item: a stop before the letter went loses nothing
            self.store.put(it)
        if it['id'] in self.telling:      # queued already, or on its way
            return
        self.telling.add(it['id'])
        first = name not in self.late
        self.late.setdefault(name, []).append(it)
        if first:
            threading.Thread(target=self.tell_door, args=(name,), daemon=True).start()

    def tell_door(self, name):
        while True:
            with self.cv:
                if self.closed or not self.late.get(name):
                    self.late.pop(name, None)
                    return
                it = self.late[name].pop(0)
            try:
                user.tell_expired(self, it)
                with self.cv:
                    if not self.closed:
                        it.pop('untold', None)
                        self.store.put(it)
            except Exception as e:      # one letter must not end the others
                self.log(f'{it["id"]}: the expiry letter was not sent ({type(e).__name__}: {e})')
            finally:
                with self.cv:
                    self.telling.discard(it['id'])

    def user_answers(self):
        """Whether the one who answers on this node is the user ("How an answer travels")."""
        import butlerwrap
        return butlerwrap.answers(self.root) == ''

    def confirm(self, argv, stdin, out):
        """The confirm text a letter of this node's gets: head, "---", tail."""
        if argv:
            raise L.UsageError('usage: attention confirm')
        try:
            import butlerwrap
            out.write('%s\n---\n%s\n' % butlerwrap.confirm(self.root))
        except (ImportError, OSError, ValueError) as e:
            out.write(L.err_text(f'attention confirm: {e}'))
            return 1
        return 0

    def call(self, argv, stdin, out, door=None):
        """door: (R, name, path) when the call came through a door (attention_door, which lets only its verbs in)."""
        rows = HELP if door is None else [r for r in HELP if r[0].split(' ')[0] in doors.VERBS]
        rc = L.help_at(argv, rows, out, NAME)
        if rc is not None:
            return rc
        if not argv:
            raise L.unknown_word('', HELP, NAME)
        w, rest = argv[0], argv[1:]
        with self.cv:
            if door and (self.closed or not doors.still(self, door)):      # taken off while this call waited for the lock
                raise L.UsageError('this door is closed; nothing done')
            if now() - self.swept > 2 and w not in ('sweep', 'help'):
                self.sweep()
            if w in ('ask', 'notify'):
                return calls.take(self, w, rest, stdin, out, door=door)
            if w in ('check', 'record'):
                if rest[:1] not in (['ask'], ['notify']):
                    raise L.UsageError(f'usage: attention {w} ask|notify ...   (the same words and stdin as ask or notify)')
                return calls.take(self, rest[0], rest[1:], stdin, out, w, door=door)
            if w == 'forward' and rest in (['mail'], ['talk']):
                return (fwd.mail if rest[0] == 'mail' else fwd.talk)(self, stdin, out)
            if w == 'sweep' and not rest:
                self.sweep()
                return 0
            f = {'listen': calls.listen, 'rm': calls.rm, 'get': calls.get, 'ls': calls.ls, 'status': calls.status,
                 'limit': calls.limit_call, 'readings': calls.readings, 'next': user.next_call, 'answer': user.answer,
                 'drop': user.drop, 'later': user.later, 'door': doors.call, 'confirm': Attention.confirm}.get(w)
            if f is None:
                raise L.unknown_word(w, HELP, NAME)
            try:
                return f(self, rest, stdin, out, **({'door': door} if door and w in ('listen', 'rm', 'status') else {}))
            except stdlib.Broken as e:
                out.write(L.err_text(str(e)))
                return 1
